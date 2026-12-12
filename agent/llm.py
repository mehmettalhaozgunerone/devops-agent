import json
import urllib.request

OLLAMA_URL = "http://172.16.7.97:11434/api/chat"
MODEL = "AtaZeka:5b"


def ask_llm(question):
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": question}],
        "stream": False,
    }
    body = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        answer = json.loads(resp.read().decode("utf-8"))
    return answer["message"]["content"]


if __name__ == "__main__":
    print("LLM'e soruluyor, biraz bekle...")
    print(ask_llm("Merhaba! Kendini bir cümleyle tanıtır mısın?"))