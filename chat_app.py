"""
MongoDB Chat App - Desktop Chat Application
Gereksinimler: pip install pymongo
MongoDB: local or MongoDB Atlas connection
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
from datetime import datetime
from pymongo import MongoClient, DESCENDING
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import re

# ─── Renk Paleti ───────────────────────────────────────────────────────────────
BG_DARK      = "#0f1117"
BG_PANEL     = "#1a1d27"
BG_CARD      = "#22263a"
BG_INPUT     = "#2a2e45"
ACCENT       = "#6c63ff"
ACCENT_LIGHT = "#8b84ff"
ACCENT_GLOW  = "#4f46e5"
TEXT_PRIMARY = "#e8e9f0"
TEXT_MUTED   = "#7b7f9e"
TEXT_HEADER  = "#ffffff"
ONLINE_DOT   = "#22c55e"
MSG_SELF_BG  = "#3d3680"
MSG_OTHER_BG = "#252840"
BORDER       = "#2e3250"
DANGER       = "#ef4444"
WARNING      = "#f59e0b"

# ─── MongoDB Manager ───────────────────────────────────────────────────────────
class MongoManager:
    def __init__(self, uri="mongodb://localhost:27017/", db_name="chatapp"):
        self.uri = uri
        self.db_name = db_name
        self.client = None
        self.db = None
        self.connected = False

    def connect(self):
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=3000)
            self.client.server_info()
            self.db = self.client[self.db_name]
            self._ensure_indexes()
            self.connected = True
            return True, "Connection successful"
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.connected = False
            return False, str(e)

    def _ensure_indexes(self):
        self.db.messages.create_index([("room", 1), ("timestamp", 1)])
        self.db.rooms.create_index([("name", 1)], unique=True)
        self.db.users.create_index([("username", 1)], unique=True)

    def get_or_create_user(self, username):
        users = self.db.users
        user = users.find_one({"username": username})
        if not user:
            users.insert_one({
                "username": username,
                "created_at": datetime.now(),
                "last_seen": datetime.now()
            })
        else:
            users.update_one({"username": username}, {"$set": {"last_seen": datetime.now()}})
        return username

    def get_rooms(self):
        return list(self.db.rooms.find({}, {"_id": 0, "name": 1, "description": 1}))

    def create_room(self, name, description=""):
        try:
            self.db.rooms.insert_one({
                "name": name,
                "description": description,
                "created_at": datetime.now()
            })
            return True
        except Exception:
            return False

    def send_message(self, room, username, text):
        self.db.messages.insert_one({
            "room": room,
            "username": username,
            "text": text,
            "timestamp": datetime.now()
        })

    def get_messages(self, room, limit=100):
        msgs = list(self.db.messages.find(
            {"room": room},
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit))
        return list(reversed(msgs))

    def get_new_messages(self, room, after_time):
        return list(self.db.messages.find(
            {"room": room, "timestamp": {"$gt": after_time}},
            {"_id": 0}
        ).sort("timestamp", 1))

    def delete_message(self, room, username, text, timestamp):
        self.db.messages.delete_one({
            "room": room,
            "username": username,
            "text": text,
            "timestamp": timestamp
        })

    def close(self):
        if self.client:
            self.client.close()


# ─── Connection Screen ──────────────────────────────────────────────────────────
class ConnectDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.result = None
        self.title("MongoDB Connection")
        self.configure(bg=BG_DARK)
        self.resizable(False, False)
        self.grab_set()
        self._build()
        self.center()

    def center(self):
        self.update_idletasks()
        w, h = 440, 380
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=BG_PANEL, pady=20)
        hdr.pack(fill="x")
        tk.Label(hdr, text="⬡", font=("Courier", 28), bg=BG_PANEL, fg=ACCENT).pack()
        tk.Label(hdr, text="Chat App", font=("Helvetica", 18, "bold"),
                 bg=BG_PANEL, fg=TEXT_HEADER).pack()
        tk.Label(hdr, text="Powered by MongoDB", font=("Helvetica", 10),
                 bg=BG_PANEL, fg=TEXT_MUTED).pack()

        form = tk.Frame(self, bg=BG_DARK, padx=30, pady=20)
        form.pack(fill="both", expand=True)

        def field(label, default, show=None):
            tk.Label(form, text=label, font=("Helvetica", 10),
                     bg=BG_DARK, fg=TEXT_MUTED, anchor="w").pack(fill="x", pady=(8,2))
            e = tk.Entry(form, bg=BG_INPUT, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY,
                         relief="flat", font=("Courier", 11), bd=8, show=show)
            e.insert(0, default)
            e.pack(fill="x", ipady=6)
            return e

        self.uri_e  = field("MongoDB URI", "mongodb+srv://nowaljin:ae21215926@cluster0.pmcniom.mongodb.net/?appName=Cluster0")
        self.db_e   = field("Database Name", "chatapp")
        self.user_e = field("Your Username", "")

        btn = tk.Button(form, text="CONNECT  →", font=("Helvetica", 11, "bold"),
                        bg=ACCENT, fg="white", relief="flat", cursor="hand2",
                        activebackground=ACCENT_GLOW, activeforeground="white",
                        command=self._submit)
        btn.pack(fill="x", pady=(18, 0), ipady=8)

        self.status = tk.Label(form, text="", font=("Helvetica", 9),
                               bg=BG_DARK, fg=DANGER)
        self.status.pack(pady=(8, 0))

        self.bind("<Return>", lambda e: self._submit())

    def _submit(self):
        uri  = self.uri_e.get().strip()
        db   = self.db_e.get().strip()
        user = self.user_e.get().strip()

        if not user:
            self.status.config(text="Username cannot be empty.")
            return
        if not re.match(r"^[a-zA-Z0-9_\-]{2,20}$", user):
            self.status.config(text="Invalid username (2-20 chars, letters/digits/_/-).")
            return

        self.status.config(text="Connecting...", fg=WARNING)
        self.update()

        mongo = MongoManager(uri, db)
        ok, msg = mongo.connect()
        if ok:
            mongo.get_or_create_user(user)
            self.result = (mongo, user)
            self.destroy()
        else:
            self.status.config(
                text=f"Connection error: {msg[:60]}",
                fg=DANGER
            )


# ─── Mesaj Balonu ─────────────────────────────────────────────────────────────
class MessageBubble(tk.Frame):
    def __init__(self, parent, msg, current_user):
        is_self = msg["username"] == current_user
        super().__init__(parent, bg=BG_PANEL)
        self.pack(fill="x", padx=12, pady=3)

        side = "e" if is_self else "w"
        bubble_bg = MSG_SELF_BG if is_self else MSG_OTHER_BG

        outer = tk.Frame(self, bg=BG_PANEL)
        outer.pack(anchor=side)

        # Username (for other users)
        if not is_self:
            tk.Label(outer, text=msg["username"],
                     font=("Helvetica", 8, "bold"),
                     bg=BG_PANEL, fg=ACCENT_LIGHT).pack(anchor="w", padx=6)

        bubble = tk.Frame(outer, bg=bubble_bg, padx=12, pady=8)
        bubble.pack(anchor=side)

        tk.Label(bubble, text=msg["text"],
                 font=("Helvetica", 11),
                 bg=bubble_bg, fg=TEXT_PRIMARY,
                 wraplength=340, justify="left" if not is_self else "right",
                 anchor="w").pack(anchor="w")

        ts = msg["timestamp"].strftime("%H:%M") if isinstance(msg["timestamp"], datetime) else ""
        tk.Label(bubble, text=ts,
                 font=("Helvetica", 7),
                 bg=bubble_bg, fg=TEXT_MUTED).pack(anchor="e")


# ─── Ana Uygulama ─────────────────────────────────────────────────────────────
class ChatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw()
        self.title("Chat App — MongoDB")
        self.configure(bg=BG_DARK)
        self.minsize(900, 620)

        # Connection
        dlg = ConnectDialog(self)
        self.wait_window(dlg)
        if not dlg.result:
            self.destroy()
            return

        self.mongo, self.username = dlg.result
        self.current_room = tk.StringVar(value="")
        self.last_ts = datetime.min
        self._polling = False

        self._build_ui()
        self._load_rooms()
        self.deiconify()
        self.center()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def center(self):
        self.update_idletasks()
        w, h = 960, 680
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    # ── UI Setup ────────────────────────────────────────────────────────
    def _build_ui(self):
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_chat()

    def _build_sidebar(self):
        sb = tk.Frame(self, bg=BG_PANEL, width=230)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)

        # Logo / header
        logo = tk.Frame(sb, bg=BG_PANEL, pady=16)
        logo.pack(fill="x")
        tk.Label(logo, text="⬡ CHAT", font=("Courier", 15, "bold"),
                 bg=BG_PANEL, fg=ACCENT).pack()
        tk.Label(logo, text=f"@{self.username}", font=("Helvetica", 9),
                 bg=BG_PANEL, fg=TEXT_MUTED).pack()

        # Online indicator
        dot_row = tk.Frame(logo, bg=BG_PANEL)
        dot_row.pack(pady=4)
        tk.Canvas(dot_row, width=10, height=10, bg=BG_PANEL,
                  highlightthickness=0).pack(side="left", padx=4)
        # draw
        c = tk.Canvas(dot_row, width=10, height=10, bg=BG_PANEL, highlightthickness=0)
        c.pack(side="left")
        c.create_oval(1, 1, 9, 9, fill=ONLINE_DOT, outline="")
        tk.Label(dot_row, text="online", font=("Helvetica", 8),
                 bg=BG_PANEL, fg=ONLINE_DOT).pack(side="left")

        sep = tk.Frame(sb, bg=BORDER, height=1)
        sep.pack(fill="x", padx=12)

        # Rooms header
        rh = tk.Frame(sb, bg=BG_PANEL, pady=10)
        rh.pack(fill="x", padx=12)
        tk.Label(rh, text="ROOMS", font=("Helvetica", 8, "bold"),
                 bg=BG_PANEL, fg=TEXT_MUTED).pack(side="left")
        tk.Button(rh, text="+", font=("Helvetica", 11, "bold"),
                  bg=ACCENT, fg="white", relief="flat",
                  cursor="hand2", activebackground=ACCENT_GLOW,
                  width=2, command=self._new_room).pack(side="right")

        # Room list
        self.room_list = tk.Frame(sb, bg=BG_PANEL)
        self.room_list.pack(fill="both", expand=True, padx=8)

        # Refresh button
        tk.Button(sb, text="⟳ Refresh", font=("Helvetica", 9),
                  bg=BG_INPUT, fg=TEXT_MUTED, relief="flat",
                  cursor="hand2", command=self._load_rooms).pack(
                      fill="x", padx=12, pady=8, ipady=4)

    def _build_chat(self):
        chat = tk.Frame(self, bg=BG_DARK)
        chat.grid(row=0, column=1, sticky="nsew")
        chat.rowconfigure(1, weight=1)
        chat.columnconfigure(0, weight=1)

        # Header
        self.chat_header = tk.Frame(chat, bg=BG_PANEL, pady=14)
        self.chat_header.grid(row=0, column=0, sticky="ew")
        self.room_label = tk.Label(self.chat_header,
                                   text="← Select a room",
                                   font=("Helvetica", 14, "bold"),
                                   bg=BG_PANEL, fg=TEXT_HEADER)
        self.room_label.pack(side="left", padx=20)
        self.room_desc = tk.Label(self.chat_header, text="",
                                  font=("Helvetica", 9),
                                  bg=BG_PANEL, fg=TEXT_MUTED)
        self.room_desc.pack(side="left", padx=4)

        # Message area (canvas + scrollbar)
        msg_frame = tk.Frame(chat, bg=BG_PANEL)
        msg_frame.grid(row=1, column=0, sticky="nsew")
        msg_frame.rowconfigure(0, weight=1)
        msg_frame.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(msg_frame, bg=BG_PANEL, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(msg_frame, orient="vertical", command=self.canvas.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=sb.set)

        self.msg_container = tk.Frame(self.canvas, bg=BG_PANEL)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.msg_container, anchor="nw")

        self.msg_container.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Input area
        input_bar = tk.Frame(chat, bg=BG_PANEL, pady=12)
        input_bar.grid(row=2, column=0, sticky="ew")
        input_bar.columnconfigure(0, weight=1)

        self.msg_entry = tk.Entry(input_bar, bg=BG_INPUT, fg=TEXT_PRIMARY,
                                  insertbackground=TEXT_PRIMARY,
                                  font=("Helvetica", 12), relief="flat", bd=10)
        self.msg_entry.grid(row=0, column=0, sticky="ew", padx=(16, 8), ipady=8)
        self.msg_entry.bind("<Return>", lambda e: self._send())
        self.msg_entry.insert(0, "Type a message...")
        self.msg_entry.config(fg=TEXT_MUTED)
        self.msg_entry.bind("<FocusIn>",  self._clear_placeholder)
        self.msg_entry.bind("<FocusOut>", self._add_placeholder)

        send_btn = tk.Button(input_bar, text="➤", font=("Helvetica", 14),
                             bg=ACCENT, fg="white", relief="flat",
                             cursor="hand2", activebackground=ACCENT_GLOW,
                             width=3, command=self._send)
        send_btn.grid(row=0, column=1, padx=(0, 16), ipady=4)

    # ── Placeholder ─────────────────────────────────────────────────────────
    def _clear_placeholder(self, e):
        if self.msg_entry.get() == "Type a message...":
            self.msg_entry.delete(0, "end")
            self.msg_entry.config(fg=TEXT_PRIMARY)

    def _add_placeholder(self, e):
        if not self.msg_entry.get():
            self.msg_entry.insert(0, "Type a message...")
            self.msg_entry.config(fg=TEXT_MUTED)

    # ── Scroll Helpers ──────────────────────────────────────────────────
    def _on_frame_configure(self, e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, e):
        self.canvas.itemconfig(self.canvas_window, width=e.width)

    def _on_mousewheel(self, e):
        self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def _scroll_bottom(self):
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)

    # ── Room Management ────────────────────────────────────────────────────────
    def _load_rooms(self):
        for w in self.room_list.winfo_children():
            w.destroy()
        rooms = self.mongo.get_rooms()
        if not rooms:
            tk.Label(self.room_list, text="No rooms yet.\nCreate a new room →",
                     font=("Helvetica", 9), bg=BG_PANEL,
                     fg=TEXT_MUTED, justify="center").pack(pady=20)
            return
        for r in rooms:
            self._room_btn(r["name"], r.get("description", ""))

    def _room_btn(self, name, desc):
        is_active = (name == self.current_room.get())
        bg = ACCENT if is_active else BG_INPUT

        btn = tk.Button(self.room_list,
                        text=f"# {name}",
                        font=("Helvetica", 10, "bold" if is_active else "normal"),
                        bg=bg, fg=TEXT_PRIMARY if is_active else TEXT_MUTED,
                        relief="flat", cursor="hand2",
                        anchor="w", padx=10,
                        activebackground=ACCENT_GLOW, activeforeground="white",
                        command=lambda n=name, d=desc: self._join_room(n, d))
        btn.pack(fill="x", pady=2, ipady=6)

    def _new_room(self):
        name = simpledialog.askstring("New Room", "Room name (letters/digits/_ only):",
                                      parent=self)
        if not name:
            return
        name = name.strip()
        if not re.match(r"^[a-zA-Z0-9_\-]{2,30}$", name):
            messagebox.showerror("Error", "Invalid room name.", parent=self)
            return
        desc = simpledialog.askstring("Description", "Room description (optional):", parent=self) or ""
        ok = self.mongo.create_room(name, desc)
        if ok:
            self._load_rooms()
            self._join_room(name, desc)
        else:
            messagebox.showerror("Error", "This room already exists.", parent=self)

    def _join_room(self, name, desc=""):
        self._polling = False
        time.sleep(0.05)
        self.current_room.set(name)
        self.room_label.config(text=f"# {name}")
        self.room_desc.config(text=desc)
        self.last_ts = datetime.min
        self._load_rooms()  # update active color
        self._load_messages()
        self._start_polling()

    # ── Mesajlar ────────────────────────────────────────────────────────────
    def _clear_messages(self):
        for w in self.msg_container.winfo_children():
            w.destroy()

    def _load_messages(self):
        self._clear_messages()
        room = self.current_room.get()
        msgs = self.mongo.get_messages(room, limit=100)
        for m in msgs:
            MessageBubble(self.msg_container, m, self.username)
        if msgs:
            self.last_ts = msgs[-1]["timestamp"]
        self._scroll_bottom()

    def _add_message(self, msg):
        MessageBubble(self.msg_container, msg, self.username)
        self.last_ts = msg["timestamp"]
        self._scroll_bottom()

    def _send(self):
        text = self.msg_entry.get().strip()
        if not text or text == "Type a message...":
            return
        room = self.current_room.get()
        if not room:
            messagebox.showinfo("Select Room", "Please join a room first.", parent=self)
            return
        self.mongo.send_message(room, self.username, text)
        self.msg_entry.delete(0, "end")
        # show instantly
        self._load_messages()

    # ── Polling (yeni mesajlar) ──────────────────────────────────────────────
    def _start_polling(self):
        self._polling = True
        t = threading.Thread(target=self._poll_loop, daemon=True)
        t.start()

    def _poll_loop(self):
        while self._polling:
            time.sleep(2)
            room = self.current_room.get()
            if not room or not self._polling:
                break
            try:
                new_msgs = self.mongo.get_new_messages(room, self.last_ts)
                if new_msgs:
                    self.after(0, lambda msgs=new_msgs: self._on_new_messages(msgs))
            except Exception:
                pass

    def _on_new_messages(self, msgs):
        for m in msgs:
            if m["username"] != self.username:  # own messages already shown
                self._add_message(m)
        if msgs:
            self.last_ts = msgs[-1]["timestamp"]

    # ── Kapat ───────────────────────────────────────────────────────────────
    def _on_close(self):
        self._polling = False
        self.mongo.close()
        self.destroy()


# ─── Stil ─────────────────────────────────────────────────────────────────────
def apply_style():
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Vertical.TScrollbar",
                    gripcount=0,
                    background=BG_INPUT,
                    troughcolor=BG_PANEL,
                    borderwidth=0,
                    arrowsize=0)
    style.map("Vertical.TScrollbar", background=[("active", ACCENT)])


# ─── Entry Point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        app = ChatApp()
        apply_style()
        app.mainloop()
    except Exception as e:
        import traceback
        with open("hata_log.txt", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        try:
            import tkinter.messagebox as mb
            mb.showerror("Error", f"Error:\n{e}\n\nDetay: hata_log.txt")
        except:
            pass
