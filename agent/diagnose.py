from tools import list_containers, get_health
from file_tools import healthcheck_adresi, uygulama_adresleri

SENARYO = "../scenarios/01-healthcheck"

for c in list_containers():
    if "unhealthy" in c["durum"]:
        print("Sorunlu container:", c["isim"])
        saglik = get_health(c["isim"])
        son_kontrol = saglik["Log"][-1]
        hata = son_kontrol["Output"].strip().splitlines()[-1]
        print("Hata:", hata)

        if "404" in hata:
            kontrol = healthcheck_adresi(SENARYO + "/docker-compose.yml")
            gercek = uygulama_adresleri(SENARYO + "/app.py")
            print("Health-check'in baktigi adres:", kontrol)
            print("Uygulamanin bildigi adresler:", gercek)
            if kontrol not in gercek:
                print("KOK NEDEN: Health-check", kontrol, "adresine bakiyor ama uygulamada bu adres yok.")
                print("ONERI: docker-compose.yml icinde", kontrol, "yerine", gercek[0], "yazilmali.")