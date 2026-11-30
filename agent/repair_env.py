import re
import subprocess
import time
from tools import get_logs

SENARYO = "../scenarios/02-missing-env"
COMPOSE = SENARYO + "/docker-compose.yml"
CONTAINER = "02-missing-env-web-1"

# 1) Teshis
loglar = get_logs(CONTAINER)
eksik = re.search(r"KeyError: '(\w+)'", loglar)
if not eksik:
    print("Eksik ortam degiskeni bulunamadi.")
    exit()
degisken = eksik.group(1)
deger = "postgres://db:5432/demo"
print("Plan: docker-compose.yml icine", degisken, "=", deger, "eklenecek.")

# 2) Onay
cevap = input("Bu degisikligi yapayim mi? (e/h): ")
if cevap.lower() != "e":
    print("Iptal edildi, hicbir sey degismedi.")
    exit()

# 3) Duzeltme
with open(COMPOSE, encoding="utf-8") as f:
    icerik = f.read()
icerik = icerik.rstrip() + "\n    environment:\n      " + degisken + ": " + deger + "\n"
with open(COMPOSE, "w", encoding="utf-8") as f:
    f.write(icerik)

# 4) Git diff raporu
print("\n--- DEGISIKLIK RAPORU (git diff) ---")
subprocess.run(["git", "diff", "--", "docker-compose.yml"], cwd=SENARYO)

# 5) Servisi yeniden baslat
print("\nServis yeniden baslatiliyor...")
subprocess.run(["docker", "compose", "up", "-d"], cwd=SENARYO)

# 6) Dogrulama
time.sleep(10)
durum = subprocess.run(
    ["docker", "inspect", "--format", "{{.State.Status}}", CONTAINER],
    capture_output=True, text=True
).stdout.strip()
print("Container durumu:", durum)
if durum == "running" and "Servis 8000 portunda basladi" in get_logs(CONTAINER, 5):
    print("BASARILI: Servis artik cokmuyor!")
else:
    print("UYARI: Servis hala sorunlu.")