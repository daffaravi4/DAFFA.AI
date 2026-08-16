from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import sys
from pathlib import Path
from flask import Flask, request, jsonify, Response


# Lokasi project utama
BASE_DIR = Path(__file__).resolve().parent.parent

# Lokasi folder agent
AGENT_DIR = BASE_DIR / "agent"

UPLOAD_FOLDER = BASE_DIR / "workspace" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

sys.path.append(str(AGENT_DIR))


from brain import ask_ai, stream_ai


app = Flask(__name__)
CORS(app)


@app.route("/api/chat", methods=["POST"])
def chat():

    data = request.get_json()

    if not data:
        return jsonify({
            "error": "Data tidak ditemukan"
        }), 400

    message = data.get("message", "").strip()

    if not message:
        return jsonify({
            "error": "Pesan kosong"
        }), 400

    # Sapaan sederhana
    if message.lower() in ["halo", "hai", "hello"]:
        return jsonify({
            "response": "Hello Daffa"
        })

    print(f"\nUSER > {message}")

    result = ask_ai(message)

    return jsonify({
        "response": result
    })


@app.route("/api/chat/stream", methods=["POST"])
def chat_stream():

    data = request.get_json()

    if not data:
        return "Data tidak ditemukan", 400

    message = data.get("message", "").strip()

    if not message:
        return "Pesan kosong", 400

    # Sapaan sederhana
    if message.lower() in ["halo", "hai", "hello"]:
        return Response(
            "Hello Daffa",
            mimetype="text/plain"
        )

    print(f"\nSTREAM USER > {message}")

    def generate():

        for chunk in stream_ai(message):
            yield chunk

    return Response(
        generate(),
        mimetype="text/plain"
    )


@app.route("/api/upload", methods=["POST"])
def upload_file():

    if "file" not in request.files:
        return jsonify({
            "error": "File tidak ditemukan"
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "error": "Nama file kosong"
        }), 400

    filename = Path(file.filename).name
    file_path = UPLOAD_FOLDER / filename

    try:
        file.save(file_path)

        print(f"\nUPLOAD > {filename}")

        return jsonify({
            "success": True,
            "filename": filename,
            "path": str(file_path)
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    return "DAFFA AI Backend berjalan."


if __name__ == "__main__":

    print("================================")
    print("       DAFFA AI BACKEND")
    print("================================")
    print()
    print("Server berjalan di:")
    print("http://127.0.0.1:5000")
    print()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )