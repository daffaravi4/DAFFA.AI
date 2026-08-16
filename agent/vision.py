import requests
import base64


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5vl:3b"


def analyze_image(image_path):
    """
    Menganalisis gambar menggunakan Qwen2.5-VL.
    """

    try:
        with open(image_path, "rb") as image_file:
            image_base64 = base64.b64encode(
                image_file.read()
            ).decode("utf-8")

        payload = {
            "model": MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Analisis gambar ini sebagai referensi "
                        "untuk membuat website.\n\n"

                        "Jelaskan:\n"
                        "- layout\n"
                        "- navbar\n"
                        "- hero section\n"
                        "- warna\n"
                        "- typography\n"
                        "- tombol\n"
                        "- card\n"
                        "- spacing\n"
                        "- komponen UI\n"
                        "- struktur halaman\n\n"

                        "Berikan hasil analisis yang jelas dan "
                        "berguna bagi developer untuk membuat "
                        "website berdasarkan referensi ini."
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
            return (
                "ERROR Vision AI: "
                + response.text
            )

        data = response.json()

        return data["message"]["content"]

    except FileNotFoundError:
        return (
            f"ERROR: Gambar tidak ditemukan: "
            f"{image_path}"
        )

    except requests.exceptions.ConnectionError:
        return "ERROR: Ollama tidak berjalan."

    except requests.exceptions.Timeout:
        return "ERROR: Vision AI terlalu lama merespons."

    except Exception as e:
        return f"ERROR Vision AI: {e}"