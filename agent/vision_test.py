import requests
import base64


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5vl:3b"

IMAGE = "workspace/uploads/test_real.png"


print("================================")
print("       DAFFA AI VISION")
print("================================")
print()
print("👁️ Menganalisis gambar...")


try:

    with open(IMAGE, "rb") as image_file:
        image_base64 = base64.b64encode(
            image_file.read()
        ).decode("utf-8")

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": (
                    "Jelaskan secara singkat apa yang terlihat pada gambar ini."
                ),
                "images": [image_base64],
            }
        ],
        "stream": False,
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=600,
    )

    if response.status_code != 200:
        print()
        print("❌ Ollama Error:")
        print(response.text)
        print()
        exit()

    data = response.json()

    answer = data["message"]["content"]

    print()
    print("DAFFA AI VISION >")
    print(answer)
    print()


except requests.exceptions.ConnectionError:

    print()
    print("❌ Ollama tidak berjalan.")


except requests.exceptions.Timeout:

    print()
    print("❌ Vision AI terlalu lama merespons.")


except FileNotFoundError:

    print()
    print(f"❌ Gambar tidak ditemukan: {IMAGE}")


except Exception as e:

    print()
    print(f"❌ Error: {e}")