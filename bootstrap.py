#!/usr/bin/env python3
"""
AGPH v5 — Tek Komutla Kurulum Scripti
======================================

Bu script yeni bir bilgisayarda AGPH v5 sistemini sıfırdan kurar.

Kullanım:
    python bootstrap.py

Gereksinimler:
    - Python 3.11+
    - Git (PATH'te)
    - GitHub CLI (gh) — veritabanı indirmek için (opsiyonel)
    - pip install cryptography

Yaptıkları:
    1. Çalışma dizini oluşturur
    2. GitHub'dan repo'yu klonlar (push için)
    3. Release'den veritabanını indirir
    4. Dashboard şifresi oluşturur/yükler
    5. Temel scriptleri yerine koyar
    6. İlk veri dışa aktarımını yapar
    7. Dashboard'u şifreler
    8. Durumu raporlar
"""

import os
import sys
import shutil
import subprocess
import secrets
import json
import tempfile
from pathlib import Path
from datetime import datetime

# ============================================================
# YAPILANDIRMA
# ============================================================
REPO_URL = "https://github.com/ismailhlcglu/agph-v5.git"
REPO_OWNER = "ismailhlcglu"
REPO_NAME = "agph-v5"
GIT_USER = "SiberLab"
GIT_EMAIL = "lab@local"
BRANCH = "main"

# Çalışma dizini — kullanıcı isteğe bağlı değiştirebilir
WORK_DIR = os.environ.get("AGPH_WORK_DIR",
    os.path.join(tempfile.gettempdir(), "agph-work2"))

# ============================================================
# YARDIMCI FONKSİYONLAR
# ============================================================
def run(cmd, cwd=None, check=True, capture=False):
    """Shell komutu çalıştır."""
    print(f"  → {cmd}")
    r = subprocess.run(cmd, shell=True, cwd=cwd,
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
# ADIM 1: ÇALIŞMA DİZİNİ
# ============================================================
def setup_work_dir():
    header("ADIM 1: Çalışma dizini oluşturuluyor")
    os.makedirs(WORK_DIR, exist_ok=True)
    for sub in ["dashboard", "zenginlestirme", "arastirma", "backups", "data"]:
        os.makedirs(os.path.join(WORK_DIR, sub), exist_ok=True)
    ok(f"Çalışma dizini: {WORK_DIR}")
    return WORK_DIR

# ============================================================
# ADIM 2: PUSH REPO KLONLA
# ============================================================
def clone_push_repo(work):
    header("ADIM 2: Push repo klonlanıyor")
    push_dir = os.path.join(work, "agph-v5-push")

    if os.path.isdir(os.path.join(push_dir, ".git")):
        ok(f"Push repo zaten mevcut: {push_dir}")
        run("git pull origin main", cwd=push_dir, check=False)
        return push_dir

    run(f'git clone {REPO_URL} "{push_dir}"')
    run(f'git config user.name "{GIT_USER}"', cwd=push_dir)
    run(f'git config user.email "{GIT_EMAIL}"', cwd=push_dir)
    ok(f"Push repo klonlandı: {push_dir}")
    return push_dir

# ============================================================
# ADIM 3: VERİTABANI İNDİR
# ============================================================
def download_database(work):
    header("ADIM 3: Veritabanı kontrol ediliyor")
    db_path = os.path.join(work, "adana.sqlite")

    if os.path.isfile(db_path):
        size_mb = os.path.getsize(db_path) / 1024 / 1024
        ok(f"Veritabanı mevcut: {size_mb:.1f} MB")
        return db_path

    # GitHub Release'den indir
    print("  Veritabanı bulunamadı. GitHub Release'den indiriliyor...")

    # gh CLI ile dene
    gh_check = run("gh --version", capture=True, check=False)
    if gh_check:
        result = run(
            f'gh release download latest --repo {REPO_OWNER}/{REPO_NAME} '
            f'--pattern "adana.sqlite" --dir "{work}"',
            capture=True, check=False
        )
        if result is not None and os.path.isfile(db_path):
            size_mb = os.path.getsize(db_path) / 1024 / 1024
            ok(f"Veritabanı indirildi: {size_mb:.1f} MB")
            return db_path

    # curl ile dene
    print("  gh ile indirilemedi. curl deneniyor...")
    api_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/releases/latest"
    result = run(f'curl -sL "{api_url}"', capture=True, check=False)
    if result:
        try:
            release = json.loads(result)
            for asset in release.get("assets", []):
                if asset["name"] == "adana.sqlite":
                    dl_url = asset["browser_download_url"]
                    run(f'curl -L -o "{db_path}" "{dl_url}"')
                    if os.path.isfile(db_path):
                        size_mb = os.path.getsize(db_path) / 1024 / 1024
                        ok(f"Veritabanı indirildi: {size_mb:.1f} MB")
                        return db_path
        except (json.JSONDecodeError, KeyError):
            pass

    warn("Veritabanı indirilemedi!")
    warn("Lütfen adana.sqlite dosyasını şu yollardan biriyle temin edin:")
    warn(f"  1. Mevcut yedeğinizden '{work}' dizinine kopyalayın")
    warn(f"  2. gh release download latest --repo ismailhlcglu/agph-v5 --pattern 'adana.sqlite'")
    warn(f"  3. Google Drive / OneDrive yedeğinizden indirin")
    warn(f"Hedef: {db_path}")
    return None

# ============================================================
# ADIM 4: DASHBOARD DOSYALARI
# ============================================================
def setup_dashboard(work, push_dir):
    header("ADIM 4: Dashboard dosyaları ayarlanıyor")
    dash_dir = os.path.join(work, "dashboard")

    # Push repo'dan kopyala
    for f in ["manifest.json", "sw.js", "icon-192.png", "icon-512.png"]:
        src = os.path.join(push_dir, f)
        dst = os.path.join(dash_dir, f)
        if os.path.isfile(src) and not os.path.isfile(dst):
            shutil.copy2(src, dst)
            ok(f"Kopyalandı: {f}")

    # _dashboard_acik.html kontrolü
    template = os.path.join(dash_dir, "_dashboard_acik.html")
    if not os.path.isfile(template):
        # Push repo'daki index.html şifreli — template'i repo'dan alamayız
        # Kullanıcıya uyarı ver
        warn("_dashboard_acik.html bulunamadı.")
        warn("Bu dosya şifreli dashboard'un açık şablonudur.")
        warn("Önceki bir yedekten veya orijinal kaynaktan temin edilmelidir.")
    else:
        ok(f"Dashboard şablonu mevcut")

    return dash_dir

# ============================================================
# ADIM 5: ŞİFRE YÖNETİMİ
# ============================================================
def setup_password(work):
    header("ADIM 5: Dashboard şifresi")
    sifre_file = os.path.join(work, ".web_sifre")

    if os.path.isfile(sifre_file):
        with open(sifre_file, "r") as f:
            pwd = f.read().strip()
        ok(f"Mevcut şifre yüklendi ({len(pwd)} karakter)")
        return pwd

    # Yeni şifre oluştur
    pwd = secrets.token_urlsafe(16)
    with open(sifre_file, "w") as f:
        f.write(pwd)
    ok(f"Yeni şifre oluşturuldu ({len(pwd)} karakter)")
    ok(f"Şifre dosyası: {sifre_file}")
    return pwd

# ============================================================
# ADIM 6: PYTHON GEREKSİNİMLERİ
# ============================================================
def install_requirements():
    header("ADIM 6: Python gereksinimleri")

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
            warn("cryptography kurulamadı. pip install cryptography komutunu çalıştırın.")
            return False

# ============================================================
# ADIM 7: SCRIPTLERİ KOPYALA
# ============================================================
def setup_scripts(work, push_dir):
    header("ADIM 7: Kritik scriptler")

    # sifrele.py ve dashboard_veri_aktar.py push repo'da ise kopyala
    for script in ["sifrele.py", "dashboard_veri_aktar.py"]:
        src = os.path.join(push_dir, script)
        dst = os.path.join(work, script)
        if os.path.isfile(src) and not os.path.isfile(dst):
            shutil.copy2(src, dst)
            ok(f"Kopyalandı: {script}")
        elif os.path.isfile(dst):
            ok(f"Mevcut: {script}")
        else:
            warn(f"{script} bulunamadı — CLAUDE.md'deki talimatlara göre oluşturulabilir")

# ============================================================
# ADIM 8: VERİ DIŞA AKTARMA VE ŞİFRELEME
# ============================================================
def export_and_encrypt(work):
    header("ADIM 8: Veri dışa aktarma ve şifreleme")

    db_path = os.path.join(work, "adana.sqlite")
    export_script = os.path.join(work, "dashboard_veri_aktar.py")
    encrypt_script = os.path.join(work, "sifrele.py")

    if not os.path.isfile(db_path):
        warn("Veritabanı mevcut değil — dışa aktarma atlanıyor")
        return False

    if os.path.isfile(export_script):
        print("  Veri dışa aktarılıyor...")
        run(f'"{sys.executable}" -I "{export_script}"', cwd=work, check=False)
        data_js = os.path.join(work, "dashboard", "data.js")
        if os.path.isfile(data_js):
            size_kb = os.path.getsize(data_js) / 1024
            ok(f"data.js oluşturuldu: {size_kb:.0f} KB")
        else:
            warn("data.js oluşturulamadı")
            return False
    else:
        warn("dashboard_veri_aktar.py mevcut değil — dışa aktarma atlanıyor")
        return False

    if os.path.isfile(encrypt_script):
        print("  Dashboard şifreleniyor...")
        template = os.path.join(work, "dashboard", "_dashboard_acik.html")
        if os.path.isfile(template):
            run(f'"{sys.executable}" -I "{encrypt_script}"', cwd=work, check=False)
            encrypted = os.path.join(work, "dashboard", "agph_sifrelenmis.html")
            if os.path.isfile(encrypted):
                size_kb = os.path.getsize(encrypted) / 1024
                ok(f"Şifreli dashboard oluşturuldu: {size_kb:.0f} KB")
                return True
            else:
                warn("Şifreleme başarısız")
        else:
            warn("Dashboard şablonu (_dashboard_acik.html) bulunamadı")
    else:
        warn("sifrele.py mevcut değil — şifreleme atlanıyor")

    return False

# ============================================================
# ADIM 9: DURUM RAPORU
# ============================================================
def status_report(work):
    header("DURUM RAPORU")

    db_path = os.path.join(work, "adana.sqlite")
    push_dir = os.path.join(work, "agph-v5-push")

    print(f"  📁 Çalışma dizini: {work}")
    print(f"  📁 Push repo: {push_dir}")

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
        print("  ⚠️  Veritabanı mevcut değil")

    # Dashboard durumu
    encrypted = os.path.join(work, "dashboard", "agph_sifrelenmis.html")
    if os.path.isfile(encrypted):
        size_kb = os.path.getsize(encrypted) / 1024
        print(f"\n  🔒 Dashboard: şifreli ({size_kb:.0f} KB)")
    else:
        print(f"\n  ⚠️  Dashboard henüz şifrelenmemiş")

    sifre_file = os.path.join(work, ".web_sifre")
    if os.path.isfile(sifre_file):
        print(f"  🔑 Şifre dosyası: {sifre_file}")

    print(f"\n  🌐 Dashboard URL: https://ismailhlcglu.github.io/agph-v5/")
    print(f"\n{'='*60}")
    print("  ✅ KURULUM TAMAMLANDI")
    print(f"{'='*60}\n")

# ============================================================
# ANA PROGRAM
# ============================================================
def main():
    print("""
╔══════════════════════════════════════════════════════╗
║  AGPH v5 — Adana Gayrimenkul Bilgi Havuzu           ║
║  Tek Komutla Kurulum Scripti                         ║
║  Versiyon: R102 (29 Aralık 2026)                     ║
╚══════════════════════════════════════════════════════╝
    """)

    # Git kontrolü
    git_check = run("git --version", capture=True, check=False)
    if not git_check:
        fail("Git bulunamadı! Lütfen Git yükleyin: https://git-scm.com")

    # Python sürüm kontrolü
    if sys.version_info < (3, 11):
        warn(f"Python {sys.version} — 3.11+ önerilir")

    # Adımları çalıştır
    work = setup_work_dir()
    push_dir = clone_push_repo(work)
    download_database(work)
    setup_dashboard(work, push_dir)
    setup_password(work)
    install_requirements()
    setup_scripts(work, push_dir)
    export_and_encrypt(work)
    status_report(work)

if __name__ == "__main__":
    main()
