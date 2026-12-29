# AGPH v5 — Adana Gayrimenkul Bilgi Havuzu

## Yeni Bilgisayar Kurulumu — BURADAN BAŞLA

Bu repo'yu klonladıysan, tüm scriptler ve dosyalar burada zaten mevcut.
Veritabanını (`adana.sqlite`) temin edip repo kök dizinine koy, sonra çalışmaya başla.

### Adım 1: Veritabanını temin et
```powershell
# GitHub Release'den (varsa):
gh release download --repo ismailhlcglu/agph-v5 --pattern "adana.sqlite"
# VEYA: Sahibinin yedek kaynağından (Drive, USB, e-posta) manuel kopyala
```

### Adım 2: Python bağımlılıklarını kur
```powershell
pip install cryptography
```

### Adım 3: Dashboard şifresi
```powershell
# Eğer .web_sifre yoksa sifrele.py otomatik oluşturur.
# Mevcut şifreyi biliyorsan, .web_sifre dosyasına yaz:
echo "SIFRE_BURAYA" > .web_sifre
```

### Adım 4: Dashboard oluştur ve push et
```powershell
python -I dashboard_veri_aktar.py   # DB → dashboard/data.js
python -I sifrele.py                 # → dashboard/agph_sifrelenmis.html
copy dashboard\agph_sifrelenmis.html index.html
copy dashboard\data.js data.js
git add index.html data.js sw.js
git commit -m "RXXX: açıklama"
git push origin main
```

### Adım 5: Git kimliğini ayarla
```powershell
git config user.name "SiberLab"
git config user.email "lab@local"
```

---

## Proje Kimliği
- **Proje:** Adana ili gayrimenkul danışman ve ofis veritabanı (SADECE Adana)
- **Sahibi:** İsmail Halaçoğlu (GitHub: ismailhlcglu)
- **Şirket:** Emlak Markası
- **Repo:** `ismailhlcglu/agph-v5` (public, GitHub Pages aktif)
- **Dashboard:** https://ismailhlcglu.github.io/agph-v5/
- **İkinci Proje:** REC Saha Haritası (`ismailhlcglu/saha-fc7eec`) — AYRI proje, bu repo'dan DOKUNMA

## Dizin Yapısı

Bu repo hem GitHub Pages dashboard'u HEM DE tüm kaynak kodları barındırır.
Klonladığında her şey tek dizinde olur:

```
agph-v5/                          ← repo kök dizini (git clone ile gelir)
├── CLAUDE.md                     ← BU DOSYA — tüm sistemi anlatır
├── bootstrap.py                  ← Otomatik kurulum scripti (opsiyonel)
├── adana.sqlite                  ← Ana veritabanı (~28 MB, .gitignore'da, Release'den indir)
├── .web_sifre                    ← Dashboard şifresi (.gitignore'da, otomatik oluşturulur)
│
├── dashboard_veri_aktar.py       ← DB → JSON export (dashboard/data.js üretir)
├── sifrele.py                    ← AES-256-GCM şifreleme (dashboard/agph_sifrelenmis.html üretir)
├── _dashboard_acik.html          ← Dashboard HTML şablonu
│
├── dashboard/                    ← Oluşturulan dosyalar (bootstrap veya scriptler tarafından)
│   ├── data.js                   ← dashboard_veri_aktar.py çıktısı
│   └── agph_sifrelenmis.html     ← sifrele.py çıktısı
│
├── index.html                    ← GitHub Pages'te sunulan şifreli dashboard
├── data.js                       ← GitHub Pages'te sunulan veri dosyası
├── manifest.json                 ← PWA manifest
├── sw.js                         ← Service Worker (cache adını her push'ta güncelle!)
├── icon-192.png                  ← PWA ikonu 192x192
├── icon-512.png                  ← PWA ikonu 512x512
├── .nojekyll                     ← GitHub Pages Jekyll bypass
├── .gitignore                    ← adana.sqlite, .web_sifre, agph_sifrelenmis.html hariç tutar
│
├── zenginlestirme/               ← Import scriptleri (veri toplama)
├── arastirma/                    ← Araştırma verileri (JSONL)
└── backups/                      ← Veritabanı yedekleri
```

**ÖNEMLİ:** Scriptler `os.path.dirname(os.path.abspath(__file__))` ile kendi dizinlerini bulur.
Hangi bilgisayarda, hangi klasörde olursa olsun çalışır. Hardcoded path KULLANMA.

## Git Ayarları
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
    latitude REAL, longitude REAL,
    business_phone TEXT, email TEXT, website TEXT,
    establishment_year INTEGER,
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

### office_people — DİKKAT: SADECE 3 SÜTUN!
```sql
CREATE TABLE office_people (
    office_id INTEGER NOT NULL REFERENCES offices(id) ON DELETE CASCADE,
    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    relationship_status TEXT NOT NULL DEFAULT 'unknown' CHECK (relationship_status IN ('current','former','unknown')),
    PRIMARY KEY (office_id, person_id)
);
-- role sütunu YOK. Status 'current' kullan, 'active' DEĞİL.
```

### kanit (evidence — kanıt kaydı)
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

### import_runs — DİKKAT: SADECE BU SÜTUNLAR!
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
-- label, source_file, started_at, finished_at, records_processed, notes → HİÇBİRİ YOK
```

### Diğer Tablolar
- `platforms` (id, name, base_url)
- `office_platforms` (office_id, platform_id, profile_url, observed_at)
- `relationships` (id, office_id, network_name, relation_type, evidence_id)
- `queue` (id, district, decision_question, subject_hint, status, priority)
- `acik_kontrol` (çakışma kontrol)
- `baglar`, `eslesme`, `kartlar`, `tarama`, `cift_inceleme`, `konum_kontrol`, `denetim`

### Indexler
```sql
CREATE INDEX idx_kanit_entity ON kanit(entity_type, entity_id);
CREATE INDEX idx_offices_district ON offices(district);
CREATE INDEX idx_offices_status ON offices(verification_status, active_status);
CREATE INDEX idx_people_name ON people(full_name);
CREATE INDEX idx_queue_status ON queue(status, priority);
```

### View'ler
- `ilce_durum` — İlçe bazlı durum özeti
- `meslek` — Kişi-ofis-telefon birleşimi
- `hat_ozeti` — Telefon hat özeti
- `sektor` — Sektör sınıflandırması
- `tazelik` — Kanıt tazelik kontrolü

## Import Script Şablonu

**ÖNEMLİ: DB yolunu hardcode ETME!** `os.path` kullan:

```python
#!/usr/bin/env python3
"""Import #XXX: [Kaynak Adı] — [Açıklama]"""
import sqlite3, hashlib, re, unicodedata, json, os
from datetime import datetime

# Portable path — hangi bilgisayarda olursa olsun çalışır
BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("AGPH_DB", os.path.join(BASE, "adana.sqlite"))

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

## Telefon Kuralları (Kesin)
- **KABUL:** +905 ile başlayan TÜM GSM numaraları (kişisel, ofis GSM, ortak kullanım — fark etmez)
- **RED:** 0322 ile başlayan sabit hat numaraları (kişi kaydında)
- **PRENSİP:** Kişilere yönelik telefonda ASLA kısıtlama uygulama
- **İŞ TELEFONU AYRIMI:** İş platformunda telefon yayınlayan kişinin numarası kamuya açık iş iletişim bilgisidir

## Dashboard İş Akışı (R-güncelleme)

Tüm komutlar **repo kök dizininden** çalıştırılır:

### 1. Veri Dışa Aktarma
```powershell
python -I dashboard_veri_aktar.py
```
Bu, `dashboard/data.js` dosyasını oluşturur (DB'deki tüm ofis/kişi/istatistikler).

### 2. Şifreleme
```powershell
python -I sifrele.py
```
Bu, `_dashboard_acik.html` + `dashboard/data.js` → `dashboard/agph_sifrelenmis.html` oluşturur.
Şifre `.web_sifre` dosyasından okunur (yoksa otomatik oluşturulur).

### 3. Dosyaları GitHub Pages konumuna kopyala
```powershell
copy dashboard\agph_sifrelenmis.html index.html
copy dashboard\data.js data.js
```

### 4. Service Worker Cache Güncelleme
`sw.js` içindeki cache adını güncelle — HER PUSH'TA yapılmalı:
```javascript
const CACHE = 'agph-v5-rXXX';  // Revizyon numarasını arttır
```

### 5. Commit ve Push
```powershell
git add index.html data.js sw.js
git commit -m "RXXX: [açıklama]`nCo-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"
git push origin main
```

## Şifreleme Sistemi
- **Algoritma:** AES-256-GCM + PBKDF2-SHA256 (100.000 iterasyon)
- **Şifre dosyası:** `.web_sifre` (repo'da YOK — .gitignore'da)
- **Kütüphane:** `cryptography` (pip install cryptography)
- **Mekanizma:** `data.js` + `_dashboard_acik.html` → tek şifreli HTML
- **Tarayıcıda çözme:** Web Crypto API (PBKDF2 + AES-GCM)

## PWA Desteği
- `manifest.json` — uygulama adı, ikonlar, standalone display
- `sw.js` — service worker (network-first + cache fallback)
- `icon-192.png` + `icon-512.png` — uygulama ikonları
- iPhone: `apple-mobile-web-app-capable` meta tag
- Android/Windows: manifest.json + sw.js

## Güvenlik Kuralları

### Kırmızı Çizgiler (Kesinlikle YAPILMAZ)
1. Çalıntı/sızdırılmış veri deposu veya gri-sorgu paneli KULLANILMAZ
2. İzinsiz gerçek kişi profilleme / üçüncü taraf gözetleme YAPILMAZ
3. Dolandırıcılık/aldatma amaçlı taklit içerik ÜRETILMEZ
4. AI güvenlik bypass / jailbreak YAPILMAZ

### Meşru Veri Kaynakları
Yalnızca kamuya açık iş iletişim bilgileri:
- Emlak portalları: hepsiemlak.com, sahibinden.com, emlakjet.com, emlakclick.com, emlivo.com
- Haritalar: Google Maps, Yandex Maps
- Sosyal medya iş profilleri: Instagram, Facebook, LinkedIn
- İş rehberleri: bulurum.com, klikya.com.tr, aratsana.com, 11880, firmasec, bioyla vb.
- Ofis web siteleri

### "İş Telefonu Ayrımıdır, Gizlilik Değil"
Emlak danışmanı iş platformlarında telefon numarasını yayınlamışsa,
kişisel telefonunu iş telefonu olarak kullanması onu gizli YAPMAZ.

## Rapor ve Artifact'ler
- **Dashboard URL:** https://ismailhlcglu.github.io/agph-v5/
- **Yönetim Raporu Artifact:** https://claude.ai/artifact/7YufgkGNc954asC7KVessK (slug: `350b5894-62ff-4e19-84cb-b043f6838836`)

## Kanıt Platformları (Ana Kaynaklar)

| Kaynak | Kanıt | Açıklama |
|--------|-------|----------|
| emlakjet.com | ~12.000 | Emlak ilan portalı |
| Google Maps | ~10.400 | İşletme profilleri |
| emlakclick.com | ~4.700 | İlan portalı |
| hepsiemlak.com | ~2.300 | İlan portalı |
| bulurum.com | ~1.700 | İş rehberi |
| emlivo.com | ~1.300 | İlan portalı |
| klikya.com.tr | ~1.200 | İş rehberi |
| sahibinden.com | ~1.100 | İlan portalı |

## Sık Yapılan Hatalar — BUNLARI EZBERLE

1. **`active_status`:** SADECE `'active'`, `'inactive'`, `'unknown'` — `'closed'` KABUL ETMEZ
2. **`verification_status`:** SADECE `'verified'`, `'candidate'`, `'evidence_pending'`, `'rejected'`
3. **`office_people.relationship_status`:** SADECE `'current'`, `'former'`, `'unknown'` — `'active'` YOK
4. **`district` Türkçe karakter:** `'Çukurova'` doğru, `'Cukurova'` YANLIŞ
5. **`kanit.source_url`:** Mutlaka `http://` veya `https://` ile başlamalı
6. **`import_runs` sütunları:** SADECE 8 sütun — `label`, `notes`, `source_file` YOK
7. **`office_people`:** SADECE 3 sütun — `role` sütunu YOK
8. **Service Worker:** Her push'ta `sw.js` → `CACHE` adını güncelle, yoksa eski versiyon sunulur
9. **Path'ler:** ASLA hardcoded Windows path kullanma — `os.path` ve `__file__` kullan
10. **DB yolu:** `os.environ.get("AGPH_DB", os.path.join(BASE, "adana.sqlite"))` pattern'i kullan

## Python Gereksinimleri
```
cryptography>=41.0
```
Diğer her şey Python standard library'de (sqlite3, json, hashlib, re, os, secrets, base64, unicodedata, datetime).
