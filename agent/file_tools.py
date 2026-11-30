import re

def healthcheck_adresi(compose_yolu):
    """docker-compose.yml icindeki healthcheck adresini bulur (salt okunur)."""
    with open(compose_yolu, encoding="utf-8") as f:
        icerik = f.read()
    bulunan = re.search(r"http://localhost:\d+(/[\w\-/]*)", icerik)
    if bulunan:
        return bulunan.group(1)
    return None

def uygulama_adresleri(app_yolu):
    """app.py icinde uygulamanin cevap verdigi adresleri bulur (salt okunur)."""
    with open(app_yolu, encoding="utf-8") as f:
        icerik = f.read()
    return re.findall(r'self\.path == "([^"]+)"', icerik)