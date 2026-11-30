import re
from tools import list_containers, get_health, get_logs
from file_tools import healthcheck_adresi, uygulama_adresleri

for c in list_containers():
    isim = c["isim"]
    durum = c["durum"]

    # Senaryo 1: health-check hatasi
    if "unhealthy" in durum:
        print("\nSorunlu container:", isim, "(unhealthy)")
        senaryo = "../scenarios/01-healthcheck"
        hata = get_health(isim)["Log"][-1]["Output"].strip().splitlines()[-1]
        print("Hata:", hata)
        if "404" in hata:
            kontrol = healthcheck_adresi(senaryo + "/docker-compose.yml")
            gercek = uygulama_adresleri(senaryo + "/app.py")
            if kontrol not in gercek:
                print("KOK NEDEN: Health-check", kontrol, "adresine bakiyor ama uygulamada bu adres yok.")
                print("ONERI: docker-compose.yml icinde", kontrol, "yerine", gercek[0], "yazilmali.")

    # Senaryo 2: surekli cokup yeniden baslama
    elif "Restarting" in durum:
        print("\nSorunlu container:", isim, "(crash loop)")
        loglar = get_logs(isim)
        son_satir = loglar.strip().splitlines()[-1]
        print("Son log satiri:", son_satir)
        eksik = re.search(r"KeyError: '(\w+)'", loglar)
        if eksik:
            degisken = eksik.group(1)
            print("KOK NEDEN: Uygulama", degisken, "ortam degiskenini bekliyor ama verilmemis.")
            print("ONERI: docker-compose.yml icine 'environment:' altinda", degisken, "eklenmeli.")