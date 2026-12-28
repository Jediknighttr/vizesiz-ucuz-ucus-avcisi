# ✈️ 7/24 Vizesiz Uçuş Avcısı (İstanbul IST + SAW · 2–4 Günlük Kaçamak)

Türk pasaportuyla **vizesiz, kimlikle veya kolay kapıda vizeyle** gidilebilen **89 farklı havalimanı** (Balkanlar, Kafkasya, Orta Doğu, Kuzey Afrika, Orta Asya, Uzak Doğu, Güney Amerika ve Afrika) için **2, 3 ve 4 günlük** en ucuz gidiş-dönüş uçak biletlerini **7/24 tamamen ücretsiz** tarayan açık kaynaklı uçuş avcısı.

### Neler Yapar?
- **Hem Gidiş-Dönüş Hem Akıllı Tek Yön Kombo:** Doğrudan 2–4 günlük gidiş-dönüş biletleri tarar; ayrıca en ucuz tek yön gidiş ile 2–4 gün sonraki en ucuz tek yön dönüşü otomatik eşleştirip hangisi daha ucuzsa onu yakalar.
- **Son 15 Günün Ortalamasının En Ucuzu:** Her şehir için son 15 günün fiyat geçmişini (`data/price_history.json`) tutar. Yalnızca **son 15 günün yeni en düşük rekoru** kırıldığında ve ortalamadan belirgin şekilde ucuz olduğunda **🔥 ACİL FIRSAT** bildirimi gönderir.
- **Hafta Sonu Etiketi & Spam Koruması:** Cumartesi/Pazar günlerini kapsayan biletleri `📅 HAFTA SONU!` diye işaretler; aynı tarih ve fiyat için seni tekrar tekrar rahatsız etmez.
- **Sıfır Maliyet, PC Kapalıyken Bile 7/24:** GitHub Actions üzerinde her 2 saatte bir otomatik çalışır; hiçbir dış kütüphane (`pip install`) veya sunucu gerektirmez.

---

## 🚀 Sen de 3 Dakikada Kendi Botunu Çalıştır! (Herkes Ücretsiz Kullanabilir)

Kodun içinde hiçbir kişisel anahtar yoktur. Aşağıdaki 4 adımı uygulayarak kendi hesabında 7/24 çalıştırabilirsin:

### 1. Bu Depoyu Kendi Hesabına Kopyala (Fork)
- Sağ üst köşedeki **`Fork`** butonuna tıklayıp depoyu kendi GitHub hesabına kopyala.

### 2. Ücretsiz Uçuş API Anahtarı Al (1 dk)
1. [Travelpayouts](https://www.travelpayouts.com/) adresinden ücretsiz hesap aç *(kredi kartı istemez)*.
2. Sol menüden **`Tools → API`** sayfasına gir ve **API Token** kodunu kopyala.

### 3. Telefon Bildirimini Ayarla (En Hızlısı: `ntfy` — 10 saniye!)
- **Seçenek A — 🔔 `ntfy` (Önerilen, kayıt/şifre yok!):**
  1. Telefonuna ücretsiz **ntfy** uygulamasını indir (App Store / Google Play).
  2. Uygulamada **`+`** butonuna bas, sadece senin bileceğin boşluksuz bir kanal adı yaz *(ör. `adim-ucus-8392`)* ve **Abone Ol (Subscribe)** de *(Android'de "Uyku modunda anında teslimat" seçeneğini aç)*.
- **Seçenek B — 📱 Telegram Botu:** `@BotFather` üzerinden ücretsiz bot oluşturup `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID` bilgilerini al.
- **Seçenek C — 📧 Gmail:** Google hesabından 1 adet *Uygulama Şifresi (App Password)* oluştur.
- **Seçenek D — 💬 WhatsApp (CallMeBot):** CallMeBot üzerinden `WHATSAPP_PHONE` ve `WHATSAPP_APIKEY` al.

### 4. GitHub Secrets Ekle ve Başlat!
Kendi fork'ladığın depoda **Settings → Secrets and variables → Actions → New repository secret** yoluna girip anahtarlarını ekle:

| Secret Adı | Zorunlu mu? | Açıklama |
| :--- | :---: | :--- |
| `TRAVELPAYOUTS_TOKEN` | ✅ Evet | Travelpayouts'tan aldığın ücretsiz API Token |
| `NTFY_TOPIC` | 🔔 ntfy için | Telefonundaki `ntfy` kanal adın (ör. `adim-ucus-8392`) |
| `TELEGRAM_BOT_TOKEN` | 📱 Telegram için | Telegram bot token'ı |
| `TELEGRAM_CHAT_ID` | 📱 Telegram için | Telegram sohbet ID'n |
| `GMAIL_USER` | 📧 Gmail için | Gmail adresin |
| `GMAIL_APP_PASSWORD` | 📧 Gmail için | Google Uygulama Şifren |
| `NOTIFY_EMAIL` | 📧 Gmail için | Bildirimlerin gideceği e-posta (boşsa `GMAIL_USER`) |
| `WHATSAPP_PHONE` | 💬 WhatsApp için | Ülke kodlu numaran (ör. `+905xxxxxxxxx`) |
| `WHATSAPP_APIKEY` | 💬 WhatsApp için | CallMeBot API anahtarın |
| `MIN_DISCOUNT_PCT` | Opsiyonel | 15 günlük ortalamadan minimum indirim % (varsayılan: `20`) |

> **Son dokunuş:** Kendi deponda üstteki **`Actions`** sekmesine gir → *"I understand my workflows, go ahead and enable them"* butonuna bas → **`7/24 Vizesiz Ucus Avcisi → Run workflow`** diyerek ilk taramayı başlat! Artık bilgisayarın kapalıyken bile her 2 saatte bir otomatik çalışacak.

---

## ⚙️ Kendi Şehrini veya Gün Sayısını Değiştirmek İstersen
`visa_free_destinations.py` dosyasının en üstündeki şu 3 satırı değiştirmen yeterli:
```python
ORIGINS = ["IST", "SAW"]  # Ankara için "ESB", İzmir için "ADB", Antalya için "AYT" ekleyebilirsin
MIN_TRIP_DAYS = 2         # Minimum kalış günü
MAX_TRIP_DAYS = 4         # Maksimum kalış günü
```

## 🧪 Bilgisayarında Test Etmek İçin
```bash
# API anahtarı olmadan demo çalıştır:
python flight_scanner.py --demo
```
