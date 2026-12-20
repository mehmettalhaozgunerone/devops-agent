import os
import subprocess
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COMPOSE = os.path.join(ROOT, "scenarios", "03-oom", "docker-compose.yml")
CONTAINER = "03-oom-web-1"
OLD = "memory: 50M"
NEW = "memory: 256M"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=ROOT)
    return (r.stdout + r.stderr).strip()


with open(COMPOSE, encoding="utf-8") as f:
    text = f.read()

if OLD not in text:
    print("Beklenen bellek limiti bulunamadi, tamir yapilmadi.")
    raise SystemExit(1)

print(f"Oneri: {COMPOSE} icinde '{OLD}' -> '{NEW}'")
cevap = input("Uygulansin mi? (e/h): ").strip().lower()
if cevap != "e":
    print("Iptal edildi, hicbir sey degismedi.")
    raise SystemExit(0)

with open(COMPOSE, "w", encoding="utf-8") as f:
    f.write(text.replace(OLD, NEW))

print("\n--- git diff ---")
print(run(["git", "diff", "--", COMPOSE]))

print("\nKonteyner yeniden olusturuluyor...")
print(run(["docker", "compose", "-f", COMPOSE, "up", "-d", "--force-recreate"]))

time.sleep(5)
durum = run(["docker", "inspect", "--format",
             "durum={{.State.Status}} oom={{.State.OOMKilled}} yeniden_baslama={{.RestartCount}}",
             CONTAINER])
print("\nSon durum:", durum)
if "durum=running" in durum and "oom=false" in durum:
    print("TAMIR BASARILI")
else:
    print("TAMIR BASARISIZ")