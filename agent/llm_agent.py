import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

from audit import log_event

OLLAMA_URL = "http://172.16.7.97:11434/api/chat"
MODEL = "AtaZeka:5b"
PROMETHEUS_URL = "http://localhost:9090/api/v1/query"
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


def get_health(name):
    fmt = ("durum={{.State.Status}} "
           "saglik={{if .State.Health}}{{.State.Health.Status}}{{else}}yok{{end}} "
           "yeniden_baslama={{.RestartCount}} "
           "cikis_kodu={{.State.ExitCode}} "
           "oom={{.State.OOMKilled}}")  # YENI
    return run(["docker", "inspect", "--format", fmt, name])


def get_restart_trend(name):
    sorgu = (f'max_over_time(devops_restart_count{{name="{name}"}}[5m]) - '
             f'min_over_time(devops_restart_count{{name="{name}"}}[5m])')
    url = PROMETHEUS_URL + "?" + urllib.parse.urlencode({"query": sorgu})
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return f"Prometheus'a ulasilamadi: {e}"
    sonuc = data.get("data", {}).get("result", [])
    if not sonuc:
        return f"{name} icin Prometheus'ta veri yok."
    sayi = int(float(sonuc[0]["value"][1]))
    return f"{name} son 5 dakikada {sayi} kez yeniden basladi (Prometheus)."


REPAIRS = {
    "healthcheck": "repair.py",      # 01-healthcheck: yanlis health-check adresi
    "missing_env": "repair_env.py",  # 02-missing-env: eksik ortam degiskeni
    "oom": "repair_oom.py",          # 03-oom: bellek limiti cok dusuk  # YENI
}


def run_repair(kind):
    if kind not in REPAIRS:
        return "Boyle bir tamir yok. Secenekler: " + ", ".join(REPAIRS)
    print(f"\n>>> Tamir baslatiliyor: {REPAIRS[kind]}")
    subprocess.run([sys.executable, REPAIRS[kind]], cwd=AGENT_DIR)
    return "Tamir kodu calisti. Sonucu get_health ile kontrol et."


TOOL_FUNCS = {"list_containers": list_containers,
              "get_logs": get_logs,
              "get_health": get_health,
              "get_restart_trend": get_restart_trend,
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
                       "properties": {"name": {"type": "string"}},
                       "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "get_health",
        "description": ("Bir konteynerin durumunu (running/exited/restarting), "
                        "sağlık durumunu (healthy/unhealthy), yeniden başlama "
                        "sayısını, çıkış kodunu ve bellek yüzünden öldürülüp "
                        "öldürülmediğini (oom=true/false) verir."),
        "parameters": {"type": "object",
                       "properties": {"name": {"type": "string"}},
                       "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "get_restart_trend",
        "description": ("Prometheus'tan bir konteynerin son 5 dakikada kaç kez "
                        "yeniden başladığını getirir. Crash loop kanıtı için kullan."),
        "parameters": {"type": "object",
                       "properties": {"name": {"type": "string"}},
                       "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "run_repair",
        "description": ("Bilinen bir sorun için onaylı tamir başlatır. "
                        "'healthcheck': SADECE konteyner çalışıyor ama saglik=unhealthy ise. "
                        "'missing_env': SADECE konteyner sürekli yeniden başlıyor ve "
                        "loglarda KeyError ile eksik ortam değişkeni varsa. "
                        "'oom': SADECE get_health oom=true ve cikis_kodu=137 gösteriyorsa. "
                        "Kullanıcı onay vermeden hiçbir şey değişmez."),
        "parameters": {"type": "object",
                       "properties": {"kind": {"type": "string",
                                               "enum": ["healthcheck", "missing_env", "oom"]}},
                       "required": ["kind"]}}},
]


# ---------- LLM ile konuşma ----------
def chat(messages):
    data = {"model": MODEL, "messages": messages,
            "tools": TOOLS, "stream": False}
    req = urllib.request.Request(
        OLLAMA_URL, data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    start = time.time()
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    log_event("llm_call",
              model=MODEL,
              latency_ms=int((time.time() - start) * 1000),
              prompt_tokens=body.get("prompt_eval_count"),
              output_tokens=body.get("eval_count"))
    return body["message"]


if __name__ == "__main__":
    messages = [
        {"role": "system", "content":
            "Sen bir DevOps ajanısın. Önce konteynerleri listele. Her şüpheli "
            "konteyner için get_health ile durumuna bak. Yeniden başlayan "
            "konteynerler için get_restart_trend ile Prometheus'tan kanıt al. "
            "Gerekirse loglarını oku. Sadece kanıt run_repair açıklamasındaki "
            "koşula uyuyorsa tamir başlat. Konteyner sadece durmuşsa (exited) "
            "ve oom=false ise tamir yapma, raporda belirt. Tamirden sonra "
            "get_health ile tekrar kontrol et. Sonunda kısa Türkçe rapor yaz: "
            "ne buldun, kanıtın ne (sayılarla), ne yaptın, son durum ne."},
        {"role": "user", "content": "Sistemimde bir sorun var mı? Varsa düzelt."},
    ]

    log_event("session_start")

    for step in range(15):
        print(f"\n[Adım {step + 1}] LLM düşünüyor...")
        msg = chat(messages)
        messages.append(msg)

        calls = msg.get("tool_calls")
        if not calls:
            print("\n=== RAPOR ===")
            print(msg.get("content", ""))
            log_event("report", step=step + 1, text=msg.get("content", ""))
            break

        for call in calls:
            name = call["function"]["name"]
            args = call["function"].get("arguments", {})
            print(f"  -> Araç çağrıldı: {name} {args}")
            if name not in TOOL_FUNCS:
                result = f"Bilinmeyen arac: {name}"
                log_event("tool_rejected", tool=name, args=json.dumps(args))
            else:
                start = time.time()
                result = TOOL_FUNCS[name](**args)
                log_event("tool_call", tool=name,
                          args=json.dumps(args, ensure_ascii=False),
                          latency_ms=int((time.time() - start) * 1000),
                          result=result[:300])
            messages.append({"role": "tool", "tool_name": name,
                             "content": result})

    log_event("session_end")