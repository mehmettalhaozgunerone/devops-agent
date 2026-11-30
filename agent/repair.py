import subprocess
import time
from file_tools import healthcheck_adresi, uygulama_adresleri

SENARYO = "../scenarios/01-healthcheck"
COMPOSE = SENARYO + "/docker-compose.yml"
CONTAINER = "01-healthcheck-web-1"

# 1) Teshis
yanlis = healthcheck_adresi(COMPOSE)
dogru = uygulama_adresleri(SENARYO + "/app.py")[0]
if yanlis == dogru:
    print("Sorun yok, health-check adresi zaten dogru.")
    exit()
print("Plan: docker-compose.yml icinde", yanlis, "->", dogru)

# 2) Onay
cevap = input("Bu degisikligi yapayim mi? (e/h): ")
if cevap.lower() != "e":
    print("Iptal edildi, hicbir sey degismedi.")
    exit()

# 3) Duzeltme
with open(COMPOSE, encoding="utf-8") as f:
    icerik = f.read()
icerik = icerik.replace("localhost:8000" + yanlis + "'", "localhost:8000" + dogru + "'")
with open(COMPOSE, "w", encoding="utf-8") as f:
    f.write(icerik)

# 4) Git diff raporu
print("\n--- DEGISIKLIK RAPORU (git diff) ---")
subprocess.run(["git", "diff", "--", "docker-compose.yml"], cwd=SENARYO)

# 5) Servisi yeniden baslat
print("\nServis yeniden baslatiliyor...")
subprocess.run(["docker", "compose", "up", "-d"], cwd=SENARYO)

# 6) Dogrulama
for i in range(12):
    time.sleep(5)
    durum = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Health.Status}}", CONTAINER],
        capture_output=True, text=True
    ).stdout.strip()
    print("Kontrol", i + 1, ":", durum)
    if durum == "healthy":
        print("BASARILI: Servis tekrar saglikli!")
        break
else:
    print("UYARI: Servis hala saglikli degil.")