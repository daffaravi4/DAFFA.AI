from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import base64
import os
import sys


# ==========================================
# PATH PROJECT
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

AGENT_DIR = os.path.join(
    BASE_DIR,
    "agent"
)

if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)


# ==========================================
# IMPORT DAFFA AI
# ==========================================

from brain import ask_ai


# ==========================================
# CONFIG
# ==========================================

OLLAMA_URL = "http://localhost:11434/api/chat"
VISION_MODEL = "qwen2.5vl:3b"


# ==========================================
# FASTAPI
# ==========================================

app = FastAPI(
    title="DAFFA AI",
    description="Personal AI Coding Agent",
    version="1.0.0"
)


# ==========================================
# CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# REQUEST MODEL
# ==========================================

class ChatRequest(BaseModel):
    message: str
    image: str | None = None
    image_type: str | None = None


# ==========================================
# ROOT
# ==========================================

@app.get("/")
def root():
    return {
        "status": "online",
        "message": "DAFFA AI API is running"
    }


# ==========================================
# HEALTH
# ==========================================

@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


# ==========================================
# VISION
# ==========================================

def analyze_image(image_base64):

    print()
    print("👁️ Vision AI aktif...")
    print(f"🧠 Model: {VISION_MODEL}")

    try:

        # ======================================
        # REMOVE DATA URL PREFIX
        # ======================================

        if "," in image_base64:
            image_base64 = image_base64.split(",", 1)[1]

        # ======================================
        # CLEAN BASE64
        # ======================================

        image_base64 = image_base64.strip()

        # ======================================
        # DECODE
        # ======================================

        image_bytes = base64.b64decode(
            image_base64,
            validate=True
        )

        print(
            f"🖼️ Image size: "
            f"{len(image_bytes) / 1024:.1f} KB"
        )

        if not image_bytes:
            raise Exception("Image kosong.")

        # ======================================
        # VALIDATE IMAGE
        # ======================================

        if not (
            image_bytes.startswith(b"\x89PNG")
            or image_bytes.startswith(b"\xff\xd8\xff")
            or image_bytes.startswith(b"RIFF")
        ):
            raise Exception(
                "Data bukan PNG/JPG/WebP yang valid."
            )

        print("✅ Base64 image valid.")

        # ======================================
        # OLLAMA
        # ======================================

        payload = {
            "model": VISION_MODEL,

            "messages": [
                {
                    "role": "user",

                    "content": """
Analisis gambar desain website ini secara detail.

Jelaskan:

- layout
- navbar
- hero
- section
- card
- button
- typography
- warna
- background
- spacing
- alignment
- border
- radius
- shadow
- gambar
- efek visual
- responsive layout

Fokus pada informasi yang diperlukan
untuk membuat ulang website.

Jangan menulis kode.

Berikan analisis desain secara jelas dan teknis.
""",

                    "images": [
                        image_base64
                    ]
                }
            ],

            "stream": False,

            "options": {
                "temperature": 0.1
            }
        }

        print("📡 Mengirim gambar ke Ollama...")

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=600
        )

        print(
            f"📡 Ollama status: "
            f"{response.status_code}"
        )

        if response.status_code != 200:

            print("❌ OLLAMA ERROR:")
            print(response.text)

            raise Exception(
                f"Ollama Vision Error "
                f"{response.status_code}: "
                f"{response.text}"
            )

        # ======================================
        # RESPONSE
        # ======================================

        data = response.json()

        result = data["message"]["content"]

        print("✅ Vision analysis berhasil.")

        return result

    except Exception as e:

        print(
            f"❌ Vision error: {e}"
        )

        raise


# ==========================================
# CHAT
# ==========================================

@app.post("/chat")
def chat(request: ChatRequest):

    try:

        print()
        print("=" * 50)
        print("💬 CHAT REQUEST")
        print("=" * 50)

        if not request.message.strip():

            return {
                "success": False,
                "error": "Message tidak boleh kosong."
            }

        final_message = request.message

        # ======================================
        # IMAGE
        # ======================================

        if request.image:

            print(
                "🖼️ Image diterima."
            )

            image_analysis = analyze_image(
                request.image
            )

            final_message = f"""
USER REQUEST:

{request.message}


==================================================
DESIGN IMAGE ANALYSIS
==================================================

{image_analysis}


==================================================
INSTRUCTION
==================================================

Gunakan analisis desain di atas.

Jika user meminta membuat website,
kerjakan project menggunakan coding agent.

Jangan hanya menjelaskan kode.

KERJAKAN PROJECT-NYA.
"""

        # ======================================
        # CODING AGENT
        # ======================================

        print(
            "🤖 Mengirim ke DAFFA AI Agent..."
        )

        result = ask_ai(
            final_message
        )

        return {
            "success": True,
            "message": result
        }

    except Exception as e:

        print(
            f"❌ Backend error: {e}"
        )

        return {
            "success": False,
            "error": str(e)
        }