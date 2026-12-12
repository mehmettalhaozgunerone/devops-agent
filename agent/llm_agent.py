import json
import os
import subprocess
import sys
import urllib.request

OLLAMA_URL = "http://172.16.7.97:11434/api/chat"
MODEL = "AtaZeka:5b"
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))


# ---------- Araçlar ----------
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


def list_containers():
    return run(["docker", "ps", "-a", "--format",
                "{{.Names}} | {{.Status}}"])


def get_logs(name):
    return run(["docker", "logs", "--tail", "50", name])


REPAIRS = {
    "healthcheck": "repair.py",      # 01-healthcheck: yanlis health-check adresi
    "missing_env": "repair_env.py",  # 02-missing-env: eksik ortam degiskeni
}


def run_repair(kind):
    if kind not in REPAIRS:
        return "Boyle bir tamir yok. Secenekler: " + ", ".join(REPAIRS)
    print(f"\n>>> Tamir baslatiliyor: {REPAIRS[kind]}")
    # Tamir kodu kullanicidan kendisi onay ister (e/h)
    subprocess.run([sys.executable, REPAIRS[kind]], cwd=AGENT_DIR)
    return "Tamir kodu calisti. Sonucu kontrol etmek icin konteynerleri tekrar listele."


TOOL_FUNCS = {"list_containers": list_containers,
              "get_logs": get_logs,
              "run_repair": run_repair}

TOOLS = [
    {"type": "function", "function": {
        "name": "list_containers",
        "description": "Tüm Docker konteynerlerini ve durumlarını listeler.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "get_logs",
        "description": "Bir konteynerin son 50 satır logunu getirir.",
        "parameters": {"type": "object",
                       "properties": {"name": {"type": "string",
                                               "description": "Konteyner adı"}},
                       "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "run_repair",
        "description": ("Bilinen bir sorun için onaylı tamir başlatır. "
                        "'healthcheck': konteyner unhealthy, health-check adresi yanlış. "
                        "'missing_env': konteyner çöküyor, loglarda KeyError ile "
                        "eksik ortam değişkeni var. Kullanıcı onay vermeden "
                        "hiçbir şey değişmez."),
        "parameters": {"type": "object",
                       "properties": {"kind": {"type": "string",
                                               "enum": ["healthcheck", "missing_env"]}},
                       "required": ["kind"]}}},
]


# ---------- LLM ile konuşma ----------
def chat(messages):
    data = {"model": MODEL, "messages": messages,
            "tools": TOOLS, "stream": False}
    req = urllib.request.Request(
        OLLAMA_URL, data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode("utf-8"))["message"]


if __name__ == "__main__":
    messages = [
        {"role": "system", "content":
            "Sen bir DevOps ajanısın. Araçları kullanarak sorunlu "
            "konteynerleri bul ve loglarına bak. Sorun bilinen bir türse "
            "run_repair ile tamiri başlat. Tamirden sonra konteynerleri "
            "tekrar kontrol et. Sonunda kısa Türkçe bir rapor yaz: "
            "ne buldun, ne yaptın, son durum ne."},
        {"role": "user", "content": "Sistemimde bir sorun var mı? Varsa düzelt."},
    ]

    for step in range(12):
        print(f"\n[Adım {step + 1}] LLM düşünüyor...")
        msg = chat(messages)
        messages.append(msg)

        calls = msg.get("tool_calls")
        if not calls:
            print("\n=== RAPOR ===")
            print(msg.get("content", ""))
            break

        for call in calls:
            name = call["function"]["name"]
            args = call["function"].get("arguments", {})
            print(f"  -> Araç çağrıldı: {name} {args}")
            result = TOOL_FUNCS[name](**args)
            messages.append({"role": "tool", "tool_name": name,
                             "content": result})