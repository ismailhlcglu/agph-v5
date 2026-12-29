# AGPH v5 — Adana Gayrimenkul Bilgi Havuzu

## Proje Kimliği
- **Proje:** Adana ili gayrimenkul danışman ve ofis veritabanı
- **Sahibi:** İsmail Halaçoğlu (GitHub: ismailhlcglu)
- **Şirket:** Emlak Markası
- **Repo:** `ismailhlcglu/agph-v5` (public, GitHub Pages aktif)
- **İkinci Proje:** REC Saha Haritası (`ismailhlcglu/saha-fc7eec`) — ayrı proje, DOKUNMA

## Hızlı Başlangıç (Yeni Bilgisayar Kurulumu)

```powershell
python bootstrap.py
```

Bu komut:
1. Çalışma dizinini oluşturur
2. GitHub'dan repo'yu klonlar
3. Release'den veritabanını indirir
4. Tüm scriptleri yerine koyar
5. Dashboard'u dışa aktarır, şifreler ve push eder

## Mimari

### Dosya Yapısı (Çalışma Dizini)
```
agph-work/
├── adana.sqlite              # Ana veritabanı (28 MB)
├── .web_sifre                # Dashboard şifresi (gitignore'da)
├── sifrele.py                # AES-256-GCM şifreleme
├── dashboard_veri_aktar.py   # DB → JSON export
├── dashboard/
│   ├── _dashboard_acik.html  # Dashboard şablonu
│   ├── data.js               # Dışa aktarılan veri
│   ├── agph_sifrelenmis.html # Şifreli dashboard
│   ├── manifest.json         # PWA manifest
│   ├── sw.js                 # Service Worker
│   ├── icon-192.png          # PWA ikonu
│   └── icon-512.png          # PWA ikonu
├── agph-v5-push/             # GitHub push için temiz klon
│   ├── index.html            # = agph_sifrelenmis.html
│   ├── manifest.json
│   ├── sw.js
│   ├── icon-192.png
│   ├── icon-512.png
│   └── data.js
├── zenginlestirme/           # Import scriptleri
├── arastirma/                # JSONL araştırma verileri
└── backups/                  # Veritabanı yedekleri
```

### GitHub Pages Yapısı (`agph-v5-push/`)
```
index.html          # Şifreli dashboard (agph_sifrelenmis.html)
data.js             # JSON veri dosyası
manifest.json       # PWA manifest
sw.js               # Service Worker (cache: agph-v5-rXXX)
icon-192.png        # PWA ikonu 192x192
icon-512.png        # PWA ikonu 512x512
.nojekyll           # GitHub Pages Jekyll bypass
.gitignore          # _dashboard_acik.html, agph_sifrelenmis.html hariç
CLAUDE.md           # Bu dosya
bootstrap.py        # Kurulum scripti
```

### Git Ayarları
```
branch: main
remote: https://github.com/ismailhlcglu/agph-v5.git
user.name: SiberLab
user.email: lab@local
commit trailer: Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
```

## Veritabanı Şeması (SQLite)

### offices
```sql
CREATE TABLE offices (
    id INTEGER PRIMARY KEY,
    stable_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    brand TEXT,
    office_type TEXT CHECK (office_type IN ('independent','franchise','developer','sales_office')),
    address TEXT,
    district TEXT CHECK (district IS NULL OR district IN (
        'Seyhan','Yüreğir','Çukurova','Sarıçam','Ceyhan','Kozan','Karataş',
        'Karaisalı','Pozantı','İmamoğlu','Aladağ','Feke','Saimbeyli',
        'Tufanbeyli','Yumurtalık')),
    neighborhood TEXT,
    latitude REAL CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),
    longitude REAL CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180),
    business_phone TEXT,
    email TEXT,
    website TEXT,
    establishment_year INTEGER CHECK (establishment_year IS NULL OR establishment_year BETWEEN 1800 AND 2100),
    active_status TEXT NOT NULL DEFAULT 'unknown' CHECK (active_status IN ('active','inactive','unknown')),
    verification_status TEXT NOT NULL DEFAULT 'candidate' CHECK (verification_status IN ('verified','candidate','evidence_pending','rejected')),
    source_summary TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    license_no TEXT
);
```

### people
```sql
CREATE TABLE people (
    id INTEGER PRIMARY KEY,
    stable_key TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('broker','broker_owner','consultant','manager','assistant','sales','developer','valuer','chair','representative','board','architect','engineer','media','audit','advisory')),
    published_work_phone TEXT,
    published_work_email TEXT,
    verification_status TEXT NOT NULL DEFAULT 'candidate' CHECK (verification_status IN ('verified','candidate','evidence_pending','rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### office_people
```sql
CREATE TABLE office_people (
    office_id INTEGER NOT NULL REFERENCES offices(id) ON DELETE CASCADE,
    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    relationship_status TEXT NOT NULL DEFAULT 'unknown' CHECK (relationship_status IN ('current','former','unknown')),
    PRIMARY KEY (office_id, person_id)
);
-- SADECE 3 sütun var! role sütunu YOK. Status 'current' kullan, 'active' DEĞİL.
```

### kanit (evidence)
```sql
CREATE TABLE kanit (
    id INTEGER PRIMARY KEY,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('office','person','relationship','platform')),
    entity_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    value TEXT NOT NULL,
    source_url TEXT NOT NULL CHECK (source_url LIKE 'http://%' OR source_url LIKE 'https://%'),
    observed_at TEXT NOT NULL,
    match_reason TEXT NOT NULL,
    source_layer INTEGER NOT NULL CHECK (source_layer IN (1,2)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    confidence INTEGER CHECK(confidence BETWEEN 0 AND 100),
    UNIQUE(entity_type, entity_id, field_name, value, source_url, observed_at)
);
```

### import_runs
```sql
CREATE TABLE import_runs (
    id INTEGER PRIMARY KEY,
    content_hash TEXT NOT NULL UNIQUE,
    source_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('success','failed')),
    inserted_count INTEGER NOT NULL DEFAULT 0,
    updated_count INTEGER NOT NULL DEFAULT 0,
    conflict_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
-- YOK olan sütunlar: label, source_file, started_at, finished_at, records_processed, records_imported, records_skipped, records_error, notes
```

### Diğer Tablolar
- `platforms` — Platform listesi (id, name, base_url)
- `office_platforms` — Ofis-platform bağlantıları
- `relationships` — Franchise/network ilişkileri
- `baglar` — Ofis bağlantıları
- `eslesme` — Eşleşme puanları
- `queue` — İş kuyruğu
- `tarama` — Tarama durumu
- `kartlar` — Ofis anlık görüntüleri
- `acik_kontrol` — Çakışma kontrol
- `cift_inceleme` — Çift inceleme
- `konum_kontrol` — Konum kontrol
- `denetim` — Denetim

### Önemli Indexler
```sql
CREATE INDEX idx_kanit_entity ON kanit(entity_type, entity_id);
CREATE INDEX idx_offices_district ON offices(district);
CREATE INDEX idx_offices_status ON offices(verification_status, active_status);
CREATE INDEX idx_people_name ON people(full_name);
CREATE INDEX idx_queue_status ON queue(status, priority);
```

### Önemli View'ler
- `ilce_durum` — İlçe bazlı durum özeti
- `meslek` — Kişi-ofis-telefon birleşimi
- `hat_ozeti` — Telefon hat özeti
- `sektor` — Sektör sınıflandırması
- `tazelik` — Kanıt tazelik kontrolü

## Mevcut Durum (R102 — 29 Aralık 2026)

| Metrik | Değer |
|--------|-------|
| Toplam Ofis | 4.028 |
| Toplam Kişi | 2.834 |
| Telefonlu Kişi | 2.117 (%74,7) |
| Telefonsuz Kişi | 717 |
| Kanıt Kaydı | 56.542 |
| Import Run | 330 |
| Platform Profili | ~170 |
| Aktif Ofis | 3.458 |

### İlçe Dağılımı
| İlçe | Ofis | Kişi (yaklaşık) |
|------|------|-----------------|
| Seyhan | 1.502 | ~1.247 |
| Çukurova | 1.026 | ~985 |
| Sarıçam | 644 | ~470 |
| Yüreğir | 380 | ~181 |
| Kozan | 141 | - |
| Ceyhan | 110 | - |

## Import Script Şablonu

Her yeni veri kaynağından import yaparken bu pattern'i kullan:

```python
#!/usr/bin/env python3
"""Import #XXX: [Kaynak Adı] — [Açıklama]"""
import sqlite3, hashlib, re, unicodedata, json
from datetime import datetime

DB = r"C:\Users\EM-ISMAIL\AppData\Local\Temp\agph-work2\adana.sqlite"

# Yardımcı fonksiyonlar
TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
def slugify(t):
    return unicodedata.normalize("NFKD", t.translate(TR)).encode("ascii","ignore").decode().upper().strip()

def norm_phone(p):
    d = re.sub(r"\D", "", p)
    if d.startswith("90") and len(d) == 12: return "+" + d
    if d.startswith("0") and len(d) == 11: return "+9" + d
    if len(d) == 10 and d.startswith("5"): return "+90" + d
    if len(d) == 10 and d.startswith("3"): return "+90" + d
    if d.startswith("444"): return "+90" + d
    return "+" + d if d else None

def content_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]

NOW = datetime.now().strftime("%Y-%m-%d")
SOURCE = "import_xxx_source"
HASH = content_hash(SOURCE + NOW)

con = sqlite3.connect(DB)
c = con.cursor()

# Duplikasyon kontrolü
c.execute("SELECT id FROM import_runs WHERE content_hash=?", (HASH,))
if c.fetchone():
    print("Bu import zaten çalışmış!")
    con.close()
    exit()

inserted = updated = conflict = 0

try:
    # === VERİ İŞLEME ===
    # ... veri toplama ve işleme kodları ...

    # === IMPORT KAYDI ===
    c.execute("""INSERT INTO import_runs (content_hash, source_name, status,
                 inserted_count, updated_count, conflict_count)
                 VALUES (?,?,?,?,?,?)""",
              (HASH, SOURCE, 'success', inserted, updated, conflict))
    con.commit()
    run_id = c.lastrowid
    print(f"Import #{run_id}: +{inserted} yeni, {updated} güncelleme, {conflict} çakışma")

except Exception as e:
    con.rollback()
    print(f"HATA: {e}")
finally:
    con.close()
```

### Telefon Kuralları
- **KABUL:** +905 ile başlayan GSM numaraları (kişisel, ofis GSM hepsi)
- **RED:** 0322 sabit hat numaraları (kişi kaydında)
- **PRENSİP:** Kişilere yönelik telefonda ASLA kısıtlama uygulama
- **İŞ TELEFONU AYRIMI:** İş telefonunu kişisel telefon olarak kullanan kişilerin numaraları da herkese açık iş iletişim bilgisidir

## Dashboard İş Akışı (R-güncelleme)

Her güncelleme için bu adımları takip et:

### 1. Veri Dışa Aktarma
```powershell
cd C:\Users\EM-ISMAIL\AppData\Local\Temp\agph-work2
python -I dashboard_veri_aktar.py
```

### 2. Şifreleme
```powershell
python -I sifrele.py
```
Şifre `.web_sifre` dosyasından okunur. AES-256-GCM + PBKDF2-SHA256 (100k iterasyon).

### 3. Push Repo'ya Kopyalama
```powershell
copy dashboard\agph_sifrelenmis.html agph-v5-push\index.html
copy dashboard\data.js agph-v5-push\data.js
```

### 4. Service Worker Cache Güncelleme
`agph-v5-push/sw.js` içindeki cache adını güncelle:
```javascript
const CACHE = 'agph-v5-rXXX';  // Her push'ta arttır
```

### 5. Commit ve Push
```powershell
cd agph-v5-push
git add index.html data.js sw.js
git commit -m "RXXX: [açıklama]`nCo-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"
git push origin main
```

## Şifreleme Sistemi

- **Algoritma:** AES-256-GCM + PBKDF2-SHA256 (100.000 iterasyon)
- **Şifre dosyası:** `.web_sifre` (repo'da YOK, .gitignore'da)
- **Kütüphane:** `cryptography` (pip install cryptography)
- **Mekanizma:** `data.js` + `_dashboard_acik.html` → tek şifreli HTML (`agph_sifrelenmis.html`)
- **Tarayıcıda çözme:** Web Crypto API (PBKDF2 + AES-GCM)

## PWA Desteği

Dashboard tamamen PWA uyumlu:
- `manifest.json` — uygulama adı, ikonlar, standalone display
- `sw.js` — service worker (network-first + cache fallback)
- `icon-192.png` + `icon-512.png` — uygulama ikonları
- `apple-touch-icon` — iPhone desteği
- `apple-mobile-web-app-capable` — iOS tam ekran

## Güvenlik Kuralları

### Kırmızı Çizgiler (Kesinlikle YAPILMAZ)
1. Çalıntı/sızdırılmış veri deposu veya gri-sorgu paneli KULLANILMAZ
2. İzinsiz gerçek kişi profilleme / üçüncü taraf gözetleme YAPILMAZ
3. Dolandırıcılık/aldatma amaçlı taklit içerik ÜRETILMEZ
4. AI güvenlik bypass / jailbreak YAPILMAZ

### Meşru Veri Kaynakları
Yalnızca kamuya açık iş iletişim bilgileri kullanılır:
- hepsiemlak.com, sahibinden.com, emlakjet.com, emlakclick.com
- Google Maps, Instagram/Facebook/LinkedIn iş profilleri
- Ofis web siteleri, iş rehberleri (bulurum.com, klikya.com.tr, aratsana.com vb.)

### "İş Telefonu Ayrımıdır, Gizlilik Değil"
Emlak danışmanı iş platformlarında telefon numarasını yayınlamışsa,
kişisel telefonunu iş telefonu olarak kullanması onu gizli YAPMAZ.

## Rapor ve Artifact'ler

- **Yönetim Raporu (Artifact):** `https://claude.ai/artifact/7YufgkGNc954asC7KVessK`
  - Slug: `350b5894-62ff-4e19-84cb-b043f6838836`
- **Dashboard URL:** `https://ismailhlcglu.github.io/agph-v5/`
- **Bağımsız Rapor:** `AGPH_v5_Final_Rapor.html` / `.pdf`

## Kanıt Platformları (Kullanılan Kaynaklar)

| Kaynak | Kanıt Sayısı | Açıklama |
|--------|-------------|----------|
| emlakjet.com | 11.992 | Emlak ilan portalı |
| Google Maps | 10.444 | İşletme profilleri |
| emlakclick.com | 4.731 | İlan portalı |
| hepsiemlak.com | 2.345 | İlan portalı |
| bulurum.com | 1.731 | İş rehberi |
| emlivo.com | 1.329 | İlan portalı |
| klikya.com.tr | 1.187 | İş rehberi |
| sahibinden.com | 1.138 | İlan portalı |
| aratsana.com | 806 | İş rehberi |
| Instagram | 368 | Sosyal medya |
| Facebook | 203 | Sosyal medya |
| LinkedIn | 185 | Profesyonel ağ |
| Diğer | 19.605 | Ofis siteleri, rehberler vb. |

## Sık Yapılan Hatalar ve Çözümleri

1. **`active_status` yanlış değer:** `'active'`, `'inactive'`, `'unknown'` — `'closed'` KABUL ETMEZ
2. **`verification_status` yanlış değer:** `'verified'`, `'candidate'`, `'evidence_pending'`, `'rejected'` — `'unverified'` KABUL ETMEZ
3. **`office_people.relationship_status`:** `'current'`, `'former'`, `'unknown'` — `'active'` KABUL ETMEZ
4. **`district` Türkçe karakter:** `'Çukurova'` doğru, `'Cukurova'` YANLIŞ
5. **`kanit.source_url` CHECK:** Mutlaka `http://` veya `https://` ile başlamalı
6. **`import_runs` sütunları:** SADECE id, content_hash, source_name, status, inserted_count, updated_count, conflict_count, created_at — başka sütun YOK
7. **`office_people`:** SADECE 3 sütun: office_id, person_id, relationship_status — `role` sütunu YOK
8. **Service Worker cache:** Her push'ta `sw.js` içindeki `CACHE` adını güncelle, yoksa eski versiyon cache'ten sunulur

## Python Gereksinimleri

```
cryptography>=41.0
```

Diğer tüm kütüphaneler Python standard library'de mevcut (sqlite3, json, hashlib, re, os, secrets, base64, unicodedata, datetime).
