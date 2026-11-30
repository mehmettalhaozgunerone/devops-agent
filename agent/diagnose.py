from tools import list_containers, get_health

for c in list_containers():
    if "unhealthy" in c["durum"]:
        print("Sorunlu container:", c["isim"])
        saglik = get_health(c["isim"])
        son_kontrol = saglik["Log"][-1]
        hata = son_kontrol["Output"].strip().splitlines()[-1]
        print("Hata:", hata)
        if "404" in hata:
            print("TESHIS: Health-check yanlis adrese bakiyor (404). docker-compose.yml icindeki healthcheck adresini kontrol et.")