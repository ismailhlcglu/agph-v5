#!/usr/bin/env python3
"""
AGPH v5 — Tek Komutla Kurulum Scripti
======================================

Yeni bilgisayarda ilk kurulum:

    git clone https://github.com/ismailhlcglu/agph-v5.git
    cd agph-v5
    python bootstrap.py

Bu script repo'nun kök dizininden çalıştırılır.
Tüm path'ler __file__ konumuna göre hesaplanır — hangi bilgisayar,
hangi kullanıcı olursa olsun çalışır.

Yaptıkları:
    1. Git kimliğini ayarlar (SiberLab)
    2. Release'den veritabanını indirir (yoksa)
    3. Dashboard şifresi oluşturur/yükler
    4. cryptography kütüphanesini kurar
    5. Veri dışa aktarır (data.js)
    6. Dashboard'u şifreler
    7. Çalışma alt dizinlerini oluşturur
    8. Durum raporu verir
"""

import os
import sys
import subprocess
import secrets
import json
from pathlib import Path

# ============================================================
# TÜM PATH'LER BURADAN HESAPLANIR — HARDCODE YOK
# ============================================================
BASE = os.path.dirname(os.path.abspath(__file__))

# Yapılandırma sabitleri
REPO_URL = "https://github.com/ismailhlcglu/agph-v5.git"
REPO_OWNER = "ismailhlcglu"
REPO_NAME = "agph-v5"
GIT_USER = "SiberLab"
GIT_EMAIL = "lab@local"

# ============================================================
# YARDIMCI FONKSİYONLAR
# ============================================================
def run(cmd, cwd=None, check=True, capture=False):
    """Shell komutu çalıştır."""
    print(f"  → {cmd}")
    r = subprocess.run(cmd, shell=True, cwd=cwd or BASE,
                       capture_output=capture, text=True)
    if check and r.returncode != 0:
        if capture:
            print(f"  HATA: {r.stderr}")
        return None
    return r.stdout.strip() if capture else r.returncode

def header(msg):
    print(f"\n{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}")

def ok(msg):
    print(f"  ✅ {msg}")

def warn(msg):
    print(f"  ⚠️  {msg}")

def fail(msg):
    print(f"  ❌ {msg}")
    sys.exit(1)

# ============================================================
# ADIM 1: GIT KİMLİĞİ
# ============================================================
def setup_git():
    header("ADIM 1: Git kimliği ayarlanıyor")

    # .git dizini var mı kontrol et
    if not os.path.isdir(os.path.join(BASE, ".git")):
        warn("Bu dizin bir git reposu değil.")
        warn("Önce klonlayın: git clone https://github.com/ismailhlcglu/agph-v5.git")
        warn("Sonra: cd agph-v5 && python bootstrap.py")
        return False

    run(f'git config user.name "{GIT_USER}"')
    run(f'git config user.email "{GIT_EMAIL}"')
    ok(f"Git: {GIT_USER} <{GIT_EMAIL}>")

    # Uzak repo doğrula
    remote = run("git remote get-url origin", capture=True, check=False)
    if remote:
        ok(f"Remote: {remote}")
    else:
        warn("origin remote bulunamadı")

    return True

# ============================================================
# ADIM 2: VERİTABANI İNDİR
# ============================================================
def download_database():
    header("ADIM 2: Veritabanı kontrol ediliyor")
    db_path = os.path.join(BASE, "adana.sqlite")

    if os.path.isfile(db_path):
        size_mb = os.path.getsize(db_path) / 1024 / 1024
        ok(f"Veritabanı mevcut: {size_mb:.1f} MB")
        return db_path

    # GitHub Release'den indir (gh CLI)
    print("  Veritabanı bulunamadı. GitHub Release'den indiriliyor...")
    gh_check = run("gh --version", capture=True, check=False)
    if gh_check:
        result = run(
            f'gh release download db-latest --repo {REPO_OWNER}/{REPO_NAME} '
            f'--pattern "adana.sqlite" --dir "{BASE}"',
            capture=True, check=False
        )
        if result is not None and os.path.isfile(db_path):
            size_mb = os.path.getsize(db_path) / 1024 / 1024
            ok(f"Veritabanı indirildi: {size_mb:.1f} MB")
            return db_path

        # latest tag ile de dene
        result = run(
            f'gh release download latest --repo {REPO_OWNER}/{REPO_NAME} '
            f'--pattern "adana.sqlite" --dir "{BASE}"',
            capture=True, check=False
        )
        if result is not None and os.path.isfile(db_path):
            size_mb = os.path.getsize(db_path) / 1024 / 1024
            ok(f"Veritabanı indirildi: {size_mb:.1f} MB")
            return db_path

    # curl ile dene
    print("  gh ile indirilemedi. curl deneniyor...")
    api_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/releases"
    result = run(f'curl -sL "{api_url}"', capture=True, check=False)
    if result:
        try:
            releases = json.loads(result)
            if isinstance(releases, list):
                for release in releases:
                    for asset in release.get("assets", []):
                        if asset["name"] == "adana.sqlite":
                            dl_url = asset["browser_download_url"]
                            run(f'curl -L -o "{db_path}" "{dl_url}"')
                            if os.path.isfile(db_path):
                                size_mb = os.path.getsize(db_path) / 1024 / 1024
                                ok(f"Veritabanı indirildi: {size_mb:.1f} MB")
                                return db_path
        except (json.JSONDecodeError, KeyError, TypeError):
            pass

    warn("Veritabanı indirilemedi!")
    warn("Manuel yöntemler:")
    warn(f"  1. 'gh release download --repo ismailhlcglu/agph-v5 --pattern adana.sqlite'")
    warn(f"  2. USB/Drive yedeğinden kopyala → {db_path}")
    warn(f"  3. E-posta ile sahibinden iste")
    return None

# ============================================================
# ADIM 3: ŞİFRE YÖNETİMİ
# ============================================================
def setup_password():
    header("ADIM 3: Dashboard şifresi")
    sifre_file = os.path.join(BASE, ".web_sifre")

    if os.path.isfile(sifre_file):
        with open(sifre_file, "r") as f:
            pwd = f.read().strip()
        ok(f"Mevcut şifre yüklendi ({len(pwd)} karakter)")
        warn("⚠️ Mevcut dashboard farklı şifreyle şifrelenmişse, eski şifreyi kullanın")
        return pwd

    # Yeni şifre oluştur
    pwd = secrets.token_urlsafe(16)
    with open(sifre_file, "w") as f:
        f.write(pwd)
    ok(f"Yeni şifre oluşturuldu ({len(pwd)} karakter)")
    warn("ÖNEMLİ: Bu şifreyi güvenli bir yere kaydedin!")
    warn(f"Dosya: {sifre_file}")
    return pwd

# ============================================================
# ADIM 4: PYTHON GEREKSİNİMLERİ
# ============================================================
def install_requirements():
    header("ADIM 4: Python gereksinimleri")

    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        ok("cryptography kütüphanesi mevcut")
        return True
    except ImportError:
        print("  cryptography yükleniyor...")
        run(f'"{sys.executable}" -m pip install cryptography', check=False)
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            ok("cryptography kuruldu")
            return True
        except ImportError:
            warn("cryptography kurulamadı!")
            warn("Manuel: pip install cryptography")
            return False

# ============================================================
# ADIM 5: VERİ DIŞA AKTARMA
# ============================================================
def export_data():
    header("ADIM 5: Veri dışa aktarma")

    db_path = os.path.join(BASE, "adana.sqlite")
    export_script = os.path.join(BASE, "dashboard_veri_aktar.py")

    if not os.path.isfile(db_path):
        warn("Veritabanı mevcut değil — dışa aktarma atlanıyor")
        return False

    if not os.path.isfile(export_script):
        warn("dashboard_veri_aktar.py bulunamadı")
        return False

    print("  Veri dışa aktarılıyor...")
    run(f'"{sys.executable}" -I "{export_script}"', check=False)

    data_js = os.path.join(BASE, "dashboard", "data.js")
    if os.path.isfile(data_js):
        size_kb = os.path.getsize(data_js) / 1024
        ok(f"data.js oluşturuldu: {size_kb:.0f} KB")
        return True
    else:
        warn("data.js oluşturulamadı")
        return False

# ============================================================
# ADIM 6: ŞİFRELEME
# ============================================================
def encrypt_dashboard():
    header("ADIM 6: Dashboard şifreleme")

    encrypt_script = os.path.join(BASE, "sifrele.py")
    template = os.path.join(BASE, "_dashboard_acik.html")
    data_js = os.path.join(BASE, "dashboard", "data.js")

    if not os.path.isfile(encrypt_script):
        warn("sifrele.py bulunamadı")
        return False

    if not os.path.isfile(template):
        warn("_dashboard_acik.html bulunamadı")
        warn("Bu dosya şifreli dashboard'un açık şablonudur")
        return False

    if not os.path.isfile(data_js):
        warn("dashboard/data.js mevcut değil — önce veri dışa aktarın")
        return False

    print("  Dashboard şifreleniyor...")
    run(f'"{sys.executable}" -I "{encrypt_script}"', check=False)

    encrypted = os.path.join(BASE, "dashboard", "agph_sifrelenmis.html")
    if os.path.isfile(encrypted):
        size_kb = os.path.getsize(encrypted) / 1024
        ok(f"Şifreli dashboard oluşturuldu: {size_kb:.0f} KB")
        return True
    else:
        warn("Şifreleme başarısız oldu")
        return False

# ============================================================
# ADIM 7: ALT DİZİNLER
# ============================================================
def create_subdirs():
    header("ADIM 7: Çalışma alt dizinleri")
    for sub in ["dashboard", "zenginlestirme", "arastirma", "backups"]:
        path = os.path.join(BASE, sub)
        os.makedirs(path, exist_ok=True)
    ok("Alt dizinler hazır: dashboard, zenginlestirme, arastirma, backups")

# ============================================================
# ADIM 8: DURUM RAPORU
# ============================================================
def status_report():
    header("DURUM RAPORU")

    db_path = os.path.join(BASE, "adana.sqlite")
    print(f"  📁 Proje dizini: {BASE}")

    if os.path.isfile(db_path):
        import sqlite3
        con = sqlite3.connect(db_path)
        c = con.cursor()

        offices = c.execute("SELECT COUNT(*) FROM offices").fetchone()[0]
        people = c.execute("SELECT COUNT(*) FROM people").fetchone()[0]
        phones = c.execute("SELECT COUNT(*) FROM people WHERE published_work_phone IS NOT NULL AND published_work_phone!=''").fetchone()[0]
        evidence = c.execute("SELECT COUNT(*) FROM kanit").fetchone()[0]
        imports = c.execute("SELECT COUNT(*) FROM import_runs").fetchone()[0]

        ratio = phones / people * 100 if people > 0 else 0

        print(f"\n  📊 Veritabanı İstatistikleri:")
        print(f"     Ofisler:      {offices:,}")
        print(f"     Kişiler:      {people:,}")
        print(f"     Telefonlu:    {phones:,} (%{ratio:.1f})")
        print(f"     Kanıt:        {evidence:,}")
        print(f"     Import Run:   {imports}")
        con.close()
    else:
        print("  ⚠️  Veritabanı mevcut değil — yukarıdaki talimatları takip edin")

    # Dashboard durumu
    encrypted = os.path.join(BASE, "dashboard", "agph_sifrelenmis.html")
    if os.path.isfile(encrypted):
        size_kb = os.path.getsize(encrypted) / 1024
        print(f"\n  🔒 Dashboard: şifreli ({size_kb:.0f} KB)")

    index_html = os.path.join(BASE, "index.html")
    if os.path.isfile(index_html):
        print(f"  📄 index.html: mevcut (GitHub Pages'te sunulur)")
    else:
        print(f"  ⚠️  index.html: yok — şifreli dashboard'u kopyalayın")

    sifre = os.path.join(BASE, ".web_sifre")
    if os.path.isfile(sifre):
        print(f"  🔑 Şifre: .web_sifre mevcut")

    print(f"\n  🌐 Dashboard: https://ismailhlcglu.github.io/agph-v5/")
    print(f"  📖 CLAUDE.md: Tüm sistem dokümantasyonu bu dosyada")

    print(f"\n  SONRAKİ ADIMLAR:")
    if not os.path.isfile(db_path):
        print(f"  1. adana.sqlite dosyasını bu dizine koyun")
        print(f"  2. python bootstrap.py tekrar çalıştırın")
    elif not os.path.isfile(encrypted):
        print(f"  1. python -I dashboard_veri_aktar.py")
        print(f"  2. python -I sifrele.py")
        print(f"  3. copy dashboard\\agph_sifrelenmis.html index.html")
    else:
        print(f"  ✅ Sistem hazır! Veri toplamaya başlayabilirsiniz.")

    print(f"\n{'='*60}")
    print("  ✅ BOOTSTRAP TAMAMLANDI")
    print(f"{'='*60}\n")

# ============================================================
# ANA PROGRAM
# ============================================================
def main():
    print("""
╔══════════════════════════════════════════════════════╗
║  AGPH v5 — Adana Gayrimenkul Bilgi Havuzu           ║
║  Tek Komutla Kurulum Scripti                         ║
║  github.com/ismailhlcglu/agph-v5                     ║
╚══════════════════════════════════════════════════════╝
    """)

    # Ortam kontrolleri
    print(f"  Python: {sys.version.split()[0]}")
    print(f"  Dizin:  {BASE}")

    git_check = run("git --version", capture=True, check=False)
    if not git_check:
        fail("Git bulunamadı! https://git-scm.com adresinden yükleyin")

    if sys.version_info < (3, 10):
        warn(f"Python {sys.version} — 3.10+ önerilir")

    # Adımlar
    setup_git()
    download_database()
    setup_password()
    install_requirements()
    create_subdirs()
    export_data()
    encrypt_dashboard()
    status_report()

if __name__ == "__main__":
    main()
