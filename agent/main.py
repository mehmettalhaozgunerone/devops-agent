import subprocess
import sys
from tools import list_containers

print("=== DevOpsAgent calisiyor ===")
sorun_var = False

for c in list_containers():
    isim = c["isim"]
    durum = c["durum"]

    if "unhealthy" in durum:
        sorun_var = True
        print("\n[!]", isim, "-> health-check hatasi bulundu")
        subprocess.run([sys.executable, "repair.py"])

    elif "Restarting" in durum:
        sorun_var = True
        print("\n[!]", isim, "-> surekli cokuyor (crash loop)")
        subprocess.run([sys.executable, "repair_env.py"])

if not sorun_var:
    print("Tum servisler saglikli, yapilacak bir sey yok.")