import subprocess
from llm import ask_llm

CONTAINER = "02-missing-env-web-1"


def get_logs(name):
    result = subprocess.run(
        ["docker", "logs", "--tail", "50", name],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return result.stdout + result.stderr


if __name__ == "__main__":
    logs = get_logs(CONTAINER)
    print("--- Loglar ---")
    print(logs)

    question = (
        "Sen bir DevOps uzmanısın. Aşağıda bir Docker konteynerinin logları var. "
        "Konteyner sürekli yeniden başlıyor.\n"
        "1) Sorunun sebebi ne?\n"
        "2) Nasıl düzeltilir?\n"
        "Kısa ve Türkçe cevap ver.\n\n"
        "LOGLAR:\n" + logs
    )

    print("--- LLM teşhisi (biraz bekle) ---")
    print(ask_llm(question))