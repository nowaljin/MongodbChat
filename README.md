# ⬡ MongoDB Chat App

MongoDB Atlas ile çalışan masaüstü sohbet uygulaması. Python + Tkinter + PyMongo ile geliştirilmiştir.

## Özellikler

- Çoklu oda desteği
- Gerçek zamanlı mesajlaşma
- MongoDB Atlas (bulut) desteği
- Kalıcı mesaj geçmişi
- Koyu tema arayüz

## Kurulum

### Gereksinimler

- Python 3.8+
- MongoDB Atlas hesabı (ücretsiz)

### Adımlar

```bash
# 1. Repoyu klonla
git clone https://github.com/KULLANICI_ADIN/chatapp.git
cd chatapp

# 2. Bağımlılıkları yükle
pip install -r requirements.txt

# 3. .env dosyasını oluştur
cp .env.example .env
# .env dosyasını aç ve MongoDB URI ile kullanıcı adını gir

# 4. Çalıştır
python chat_app.py
```

## Exe Olarak Derleme (Windows)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --hidden-import=pymongo --hidden-import=dns --hidden-import=dns.resolver --name "ChatApp" chat_app.py
```

`dist\ChatApp.exe` dosyası oluşur.

## Ekran Görüntüsü

Uygulama açılınca MongoDB URI ve kullanıcı adı girerek bağlanabilirsiniz.

## Lisans

MIT
