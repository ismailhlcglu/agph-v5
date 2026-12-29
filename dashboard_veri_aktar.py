#!/usr/bin/env python3
"""Dashboard için verileri JSON olarak dışa aktar"""
import sqlite3, json, os

# Portable paths — çalıştırıldığı dizine göre hesaplanır
BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("AGPH_DB", os.path.join(BASE, "adana.sqlite"))
OUT = os.path.join(BASE, "dashboard")
os.makedirs(OUT, exist_ok=True)

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row

# 1. Offices with people count
offices = []
for r in con.execute("""
    SELECT o.id, o.name, o.brand, o.office_type, o.address, o.district, o.neighborhood,
           o.latitude, o.longitude, o.business_phone, o.email, o.website,
           o.establishment_year, o.active_status, o.license_no,
           (SELECT COUNT(*) FROM office_people op WHERE op.office_id = o.id) as kisi_sayisi
    FROM offices o ORDER BY o.district, o.name
"""):
    offices.append(dict(r))

# 2. People with office info
people = []
for r in con.execute("""
    SELECT p.id, p.full_name, p.role, p.published_work_phone as phone,
           p.published_work_email as email,
           GROUP_CONCAT(DISTINCT o.name) as offices,
           GROUP_CONCAT(DISTINCT o.district) as districts,
           GROUP_CONCAT(DISTINCT o.id) as office_ids
    FROM people p
    LEFT JOIN office_people op ON op.person_id = p.id
    LEFT JOIN offices o ON o.id = op.office_id
    GROUP BY p.id ORDER BY p.full_name
"""):
    people.append(dict(r))

# 3. Stats
stats = {}
stats['offices'] = con.execute("SELECT COUNT(*) FROM offices").fetchone()[0]
stats['people'] = con.execute("SELECT COUNT(*) FROM people").fetchone()[0]
stats['evidence'] = con.execute("SELECT COUNT(*) FROM kanit").fetchone()[0]
stats['platforms'] = con.execute("SELECT COUNT(*) FROM office_platforms").fetchone()[0]
stats['offices_phone'] = con.execute("SELECT COUNT(*) FROM offices WHERE business_phone IS NOT NULL AND business_phone!=''").fetchone()[0]
stats['people_phone'] = con.execute("SELECT COUNT(*) FROM people WHERE published_work_phone IS NOT NULL AND published_work_phone!=''").fetchone()[0]
stats['people_email'] = con.execute("SELECT COUNT(*) FROM people WHERE published_work_email IS NOT NULL AND published_work_email!=''").fetchone()[0]
stats['offices_website'] = con.execute("SELECT COUNT(*) FROM offices WHERE website IS NOT NULL AND website!=''").fetchone()[0]
stats['offices_location'] = con.execute("SELECT COUNT(*) FROM offices WHERE latitude IS NOT NULL").fetchone()[0]
stats['offices_active'] = con.execute("SELECT COUNT(*) FROM offices WHERE active_status='active'").fetchone()[0]
stats['offices_branded'] = con.execute("SELECT COUNT(*) FROM offices WHERE brand IS NOT NULL AND brand!=''").fetchone()[0]

# 4. District stats
district_stats = []
for r in con.execute("""
    SELECT o.district, COUNT(DISTINCT o.id) as office_count,
           SUM(CASE WHEN o.business_phone IS NOT NULL AND o.business_phone!='' THEN 1 ELSE 0 END) as offices_with_phone,
           COUNT(DISTINCT p.id) as people_count,
           SUM(CASE WHEN p.published_work_phone IS NOT NULL AND p.published_work_phone!='' THEN 1 ELSE 0 END) as people_with_phone
    FROM offices o LEFT JOIN office_people op ON op.office_id=o.id
    LEFT JOIN people p ON p.id=op.person_id
    GROUP BY o.district ORDER BY office_count DESC
"""):
    district_stats.append(dict(r))

# 5. Role distribution
roles = []
for r in con.execute("SELECT role, COUNT(*) as cnt FROM people GROUP BY role ORDER BY cnt DESC"):
    roles.append(dict(r))

# 6. Brand distribution
brands = []
for r in con.execute("""
    SELECT brand, COUNT(*) as cnt FROM offices
    WHERE brand IS NOT NULL AND brand!='' GROUP BY brand ORDER BY cnt DESC LIMIT 30
"""):
    brands.append(dict(r))

# 7. Platform stats
platform_stats = []
for r in con.execute("""
    SELECT plt.name, COUNT(*) as cnt FROM office_platforms op
    JOIN platforms plt ON plt.id=op.platform_id GROUP BY plt.name ORDER BY cnt DESC LIMIT 20
"""):
    platform_stats.append(dict(r))

data = {
    'stats': stats,
    'district_stats': district_stats,
    'roles': roles,
    'brands': brands,
    'platform_stats': platform_stats,
    'offices': offices,
    'people': people,
}

with open(os.path.join(OUT, "data.js"), "w", encoding="utf-8") as f:
    f.write("const AGPH_DATA = ")
    json.dump(data, f, ensure_ascii=False, indent=None)
    f.write(";")

print(f"Offices: {len(offices)}")
print(f"People: {len(people)}")
print(f"Stats: {json.dumps(stats, indent=2)}")
print(f"Districts: {len(district_stats)}")
print(f"File: {os.path.join(OUT, 'data.js')}")
sz = os.path.getsize(os.path.join(OUT, 'data.js'))
print(f"Size: {sz/1024:.0f} KB")
con.close()
