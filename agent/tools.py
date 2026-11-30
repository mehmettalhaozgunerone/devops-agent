import json
import subprocess

def list_containers():
    """Tum container'lari ve durumlarini getirir (salt okunur)."""
    sonuc = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{json .}}"],
        capture_output=True, text=True
    )
    containerlar = []
    for satir in sonuc.stdout.strip().splitlines():
        c = json.loads(satir)
        containerlar.append({"isim": c["Names"], "durum": c["Status"]})
    return containerlar

def get_health(isim):
    """Bir container'in health-check gecmisini getirir (salt okunur)."""
    sonuc = subprocess.run(
        ["docker", "inspect", "--format", "{{json .State.Health}}", isim],
        capture_output=True, text=True
    )
    return json.loads(sonuc.stdout)

def get_logs(isim, satir_sayisi=20):
    """Bir container'in son loglarini getirir (salt okunur)."""
    sonuc = subprocess.run(
        ["docker", "logs", "--tail", str(satir_sayisi), isim],
        capture_output=True, text=True
    )
    return sonuc.stdout + sonuc.stderr

if __name__ == "__main__":
    for c in list_containers():
        print(c)