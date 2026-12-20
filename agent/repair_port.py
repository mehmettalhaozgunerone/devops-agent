import os
import subprocess
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COMPOSE = os.path.join(ROOT, "scenarios", "04-port-conflict", "docker-compose.yml")
CONTAINERS = ["04-port-conflict-web-1", "04-port-conflict-admin-1"]
OLD = '"8090:80"   # HATA: web ile ayni port'
NEW = '"8091:80"'


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=ROOT)
    return (r.stdout + r.stderr).strip()


with open(COMPOSE, encoding="utf-8") as f:
    text = f.read()

if OLD not in text:
    print("Beklenen cakisan port satiri bulunamadi, tamir yapilmadi.")
    raise SystemExit(1)

print("Oneri: admin servisinin portu 8090 -> 8091")
cevap = input("Uygulansin mi? (e/h): ").strip().lower()
if cevap != "e":
    print("Iptal edildi, hicbir sey degismedi.")
    raise SystemExit(0)

with open(COMPOSE, "w", encoding="utf-8") as f:
    f.write(text.replace(OLD, NEW))

print("\n--- git diff ---")
print(run(["git", "diff", "--", COMPOSE]))

print("\nKonteynerler yeniden olusturuluyor...")
print(run(["docker", "compose", "-f", COMPOSE, "up", "-d", "--force-recreate"]))

time.sleep(3)
basarili = True
for c in CONTAINERS:
    durum = run(["docker", "inspect", "--format", "{{.State.Status}}", c])
    print(f"{c}: {durum}")
    if durum != "running":
        basarili = False

print("TAMIR BASARILI" if basarili else "TAMIR BASARISIZ")