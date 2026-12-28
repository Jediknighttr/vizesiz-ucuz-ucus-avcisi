"""
Türk Pasaportu ile Vizesiz / Kimlikle / Kolay Kapıda Vize Gidilebilen Ülkeler ve Başlıca Havalimanları (IATA).
Her destinasyon: (ülke, şehir, bayrak, giriş_tipi, bölge, soğuk_başlangıç_tavan_TRY)
Soğuk başlangıç tavan fiyatı yalnızca ilk 3 gün (15 günlük ortalama henüz birikmeden) devreye girer;
sonrasında %100 gerçek 15 günlük hareketli ortalama ve 15 günün en düşüğü kuralı çalışır.
"""

from __future__ import annotations

ORIGINS = ["IST", "SAW"]

# Süre kısıtı: sadece 2, 3 ve 4 gün arası gidiş-dönüş kaçamaklar
MIN_TRIP_DAYS = 2
MAX_TRIP_DAYS = 4

# Bölge bazlı başlangıç tavan fiyatları (2-4 gün gidiş-dönüş TRY, yalnızca ilk 3 gün için)
REGION_COLD_START_CEILING = {
    "yakin": 4200,   # Balkanlar, Kafkasya, KKTC
    "orta": 8500,    # Orta Doğu, Kuzey Afrika, Orta Asya
    "uzak": 19500,   # Uzak Doğu, Güney Amerika, Afrika, Ada ülkeleri
}

# IATA -> (ulke, sehir, bayrak, giris_tipi, bolge)
VISA_FREE_AIRPORTS: dict[str, tuple[str, str, str, str, str]] = {
    # === YAKIN — KİMLİKLE & VİZESİZ (Balkanlar, Kafkasya, KKTC) ===
    "ECN": ("KKTC", "Lefkoşa (Ercan)", "🇨🇾", "Kimlikle", "yakin"),
    "TBS": ("Gürcistan", "Tiflis", "🇬🇪", "Kimlikle", "yakin"),
    "BUS": ("Gürcistan", "Batum", "🇬🇪", "Kimlikle", "yakin"),
    "KUT": ("Gürcistan", "Kutaisi", "🇬🇪", "Kimlikle", "yakin"),
    "GYD": ("Azerbaycan", "Bakü", "🇦🇿", "Kimlikle", "yakin"),
    "GNJ": ("Azerbaycan", "Gence", "🇦🇿", "Kimlikle", "yakin"),
    "BEG": ("Sırbistan", "Belgrad", "🇷🇸", "Kimlikle", "yakin"),
    "INI": ("Sırbistan", "Niş", "🇷🇸", "Kimlikle", "yakin"),
    "SJJ": ("Bosna-Hersek", "Saraybosna", "🇧🇦", "Kimlikle", "yakin"),
    "TZL": ("Bosna-Hersek", "Tuzla", "🇧🇦", "Kimlikle", "yakin"),
    "BNX": ("Bosna-Hersek", "Banja Luka", "🇧🇦", "Kimlikle", "yakin"),
    "TGD": ("Karadağ", "Podgorica", "🇲🇪", "Vizesiz", "yakin"),
    "TIV": ("Karadağ", "Tivat", "🇲🇪", "Vizesiz", "yakin"),
    "TIA": ("Arnavutluk", "Tiran", "🇦🇱", "Vizesiz", "yakin"),
    "SKP": ("Kuzey Makedonya", "Üsküp", "🇲🇰", "Vizesiz", "yakin"),
    "OHD": ("Kuzey Makedonya", "Ohri", "🇲🇰", "Vizesiz", "yakin"),
    "PRN": ("Kosova", "Priştine", "🇽🇰", "Vizesiz", "yakin"),
    "RMO": ("Moldova", "Kişinev", "🇲🇩", "Kimlikle", "yakin"),
    "KIV": ("Moldova", "Kişinev", "🇲🇩", "Kimlikle", "yakin"),
    "MSQ": ("Belarus", "Minsk", "🇧🇾", "Vizesiz", "yakin"),

    # === ORTA MESAFE (Kuzey Afrika, Orta Doğu, Orta Asya) ===
    "CMN": ("Fas", "Kazablanka", "🇲🇦", "Vizesiz", "orta"),
    "RAK": ("Fas", "Marakeş", "🇲🇦", "Vizesiz", "orta"),
    "TNG": ("Fas", "Tanca", "🇲🇦", "Vizesiz", "orta"),
    "AGA": ("Fas", "Agadir", "🇲🇦", "Vizesiz", "orta"),
    "TUN": ("Tunus", "Tunus", "🇹🇳", "Vizesiz", "orta"),
    "AMM": ("Ürdün", "Amman", "🇯🇴", "Vizesiz", "orta"),
    "AQJ": ("Ürdün", "Akabe", "🇯🇴", "Vizesiz", "orta"),
    "BEY": ("Lübnan", "Beyrut", "🇱🇧", "Vizesiz", "orta"),
    "DOH": ("Katar", "Doha", "🇶🇦", "Vizesiz", "orta"),
    "MCT": ("Umman", "Maskat", "🇴🇲", "Vizesiz (14 gün)", "orta"),
    "BAH": ("Bahreyn", "Manama", "🇧🇭", "Kapıda Vize", "orta"),
    "KWI": ("Kuveyt", "Kuveyt", "🇰🇼", "Kapıda Vize", "orta"),
    "IKA": ("İran", "Tahran", "🇮🇷", "Vizesiz", "orta"),
    "TBZ": ("İran", "Tebriz", "🇮🇷", "Vizesiz", "orta"),
    "SYZ": ("İran", "Şiraz", "🇮🇷", "Vizesiz", "orta"),
    "ALA": ("Kazakistan", "Almatı", "🇰🇿", "Vizesiz", "orta"),
    "NQZ": ("Kazakistan", "Astana", "🇰🇿", "Vizesiz", "orta"),
    "CIT": ("Kazakistan", "Çimkent", "🇰🇿", "Vizesiz", "orta"),
    "TAS": ("Özbekistan", "Taşkent", "🇺🇿", "Vizesiz", "orta"),
    "SKD": ("Özbekistan", "Semerkant", "🇺🇿", "Vizesiz", "orta"),
    "BHK": ("Özbekistan", "Buhara", "🇺🇿", "Vizesiz", "orta"),
    "FRU": ("Kırgızistan", "Bişkek", "🇰🇬", "Vizesiz", "orta"),
    "OSS": ("Kırgızistan", "Oş", "🇰🇬", "Vizesiz", "orta"),
    "SSH": ("Mısır", "Şarm El-Şeyh", "🇪🇬", "Kapıda Vize / Sina", "orta"),
    "HRG": ("Mısır", "Hurgada", "🇪🇬", "Kapıda Vize", "orta"),
    "CAI": ("Mısır", "Kahire", "🇪🇬", "Kapıda Vize", "orta"),

    # === UZAK & EGZOTİK (Asya, Amerika, Afrika, Hint Okyanusu) ===
    "NRT": ("Japonya", "Tokyo (Narita)", "🇯🇵", "Vizesiz", "uzak"),
    "HND": ("Japonya", "Tokyo (Haneda)", "🇯🇵", "Vizesiz", "uzak"),
    "KIX": ("Japonya", "Osaka", "🇯🇵", "Vizesiz", "uzak"),
    "ICN": ("Güney Kore", "Seul", "🇰🇷", "Vizesiz (K-ETA)", "uzak"),
    "PUS": ("Güney Kore", "Busan", "🇰🇷", "Vizesiz (K-ETA)", "uzak"),
    "BKK": ("Tayland", "Bangkok", "🇹🇭", "Vizesiz", "uzak"),
    "DMK": ("Tayland", "Bangkok (DMK)", "🇹🇭", "Vizesiz", "uzak"),
    "HKT": ("Tayland", "Phuket", "🇹🇭", "Vizesiz", "uzak"),
    "KUL": ("Malezya", "Kuala Lumpur", "🇲🇾", "Vizesiz", "uzak"),
    "SIN": ("Singapur", "Singapur", "🇸🇬", "Vizesiz", "uzak"),
    "HKG": ("Hong Kong", "Hong Kong", "🇭🇰", "Vizesiz", "uzak"),
    "MFM": ("Makao", "Makao", "🇲🇴", "Vizesiz", "uzak"),
    "CGK": ("Endonezya", "Cakarta", "🇮🇩", "Kapıda Vize", "uzak"),
    "DPS": ("Endonezya", "Bali", "🇮🇩", "Kapıda Vize", "uzak"),
    "MNL": ("Filipinler", "Manila", "🇵🇭", "Vizesiz", "uzak"),
    "CEB": ("Filipinler", "Cebu", "🇵🇭", "Vizesiz", "uzak"),
    "MLE": ("Maldivler", "Male", "🇲🇻", "Vizesiz", "uzak"),
    "SEZ": ("Seyşeller", "Mahe", "🇸🇨", "Vizesiz", "uzak"),
    "MRU": ("Mauritius", "Port Louis", "🇲🇺", "Vizesiz", "uzak"),
    "CMB": ("Sri Lanka", "Kolombo", "🇱🇰", "e-Vize / Kapıda", "uzak"),
    "KTM": ("Nepal", "Katmandu", "🇳🇵", "Kapıda Vize", "uzak"),
    "ULN": ("Moğolistan", "Ulan Batur", "🇲🇳", "Vizesiz", "uzak"),
    "GRU": ("Brezilya", "Sao Paulo", "🇧🇷", "Vizesiz", "uzak"),
    "GIG": ("Brezilya", "Rio de Janeiro", "🇧🇷", "Vizesiz", "uzak"),
    "EZE": ("Arjantin", "Buenos Aires", "🇦🇷", "Vizesiz", "uzak"),
    "SCL": ("Şili", "Santiago", "🇨🇱", "Vizesiz", "uzak"),
    "BOG": ("Kolombiya", "Bogota", "🇨🇴", "Vizesiz", "uzak"),
    "MDE": ("Kolombiya", "Medellin", "🇨🇴", "Vizesiz", "uzak"),
    "LIM": ("Peru", "Lima", "🇵🇪", "Vizesiz", "uzak"),
    "UIO": ("Ekvador", "Quito", "🇪🇨", "Vizesiz", "uzak"),
    "MVD": ("Uruguay", "Montevideo", "🇺🇾", "Vizesiz", "uzak"),
    "ASU": ("Paraguay", "Asuncion", "🇵🇾", "Vizesiz", "uzak"),
    "PTY": ("Panama", "Panama City", "🇵🇦", "Vizesiz", "uzak"),
    "SJO": ("Kosta Rika", "San Jose", "🇨🇷", "Vizesiz", "uzak"),
    "PUJ": ("Dominik Cum.", "Punta Cana", "🇩🇴", "Vizesiz", "uzak"),
    "SDQ": ("Dominik Cum.", "Santo Domingo", "🇩🇴", "Vizesiz", "uzak"),
    "NAS": ("Bahamalar", "Nassau", "🇧🇸", "Vizesiz", "uzak"),
    "BGI": ("Barbados", "Bridgetown", "🇧🇧", "Vizesiz", "uzak"),
    "KIN": ("Jamaika", "Kingston", "🇯🇲", "Vizesiz", "uzak"),
    "CPT": ("Güney Afrika", "Cape Town", "🇿🇦", "Vizesiz", "uzak"),
    "JNB": ("Güney Afrika", "Johannesburg", "🇿🇦", "Vizesiz", "uzak"),
    "ZNZ": ("Tanzanya", "Zanzibar", "🇹🇿", "Kapıda Vize", "uzak"),
    "NBO": ("Kenya", "Nairobi", "🇰🇪", "eTA", "uzak"),
}
