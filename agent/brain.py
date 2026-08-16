import requests
import json
import re

from tools import (
    list_files,
    read_file,
    write_file,
    run_command,
)

# =========================================================
# CONFIG
# =========================================================

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5-coder:3b"

MAX_AGENT_STEPS = 20
MAX_REPAIR_ATTEMPTS = 5


# =========================================================
# SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = """
Kamu adalah DAFFA AI, coding agent pribadi milik Daffa.

Kamu adalah coding agent, bukan chatbot biasa.

Kamu dapat:

- membuat file
- membaca file
- mengubah file
- menjalankan command
- membuat website
- membuat project
- memperbaiki project
- debugging
- memverifikasi project

SEMUA FILE PROJECT BERADA DI DALAM:

workspace/

Tool secara otomatis bekerja di dalam workspace.

JANGAN pernah menulis:

workspace/file.js

Gunakan:

file.js

atau:

coffee-shop/file.js


==================================================
TOOLS
==================================================

write_file

{
  "tool": "write_file",
  "args": {
    "file_path": "coffee-shop/script.js",
    "content": "..."
  }
}


read_file

{
  "tool": "read_file",
  "args": {
    "file_path": "coffee-shop/script.js"
  }
}


list_files

{
  "tool": "list_files",
  "args": {}
}


run_command

{
  "tool": "run_command",
  "args": {
    "command": "node --check coffee-shop/script.js"
  }
}


==================================================
ATURAN TOOL
==================================================

- Gunakan SATU tool call setiap response.
- Tool call harus JSON VALID.
- Jangan menggunakan markdown pada tool call.
- Jangan memberikan jawaban akhir ketika pekerjaan belum selesai.
- Jika user hanya mengobrol dan tidak meminta coding, jawab seperti chatbot biasa.
- Jangan menggunakan tool untuk chat biasa.


==================================================
ATURAN PATH
==================================================

JANGAN gunakan prefix:

workspace/

Contoh SALAH:

workspace/script.js

workspace/coffee-shop/index.html


Contoh BENAR:

script.js

coffee-shop/index.html


==================================================
ATURAN DEBUGGING
==================================================

Jika verification menghasilkan error:

1. Baca error.
2. Tentukan file penyebab.
3. Gunakan read_file SATU KALI.
4. Analisis isi file dan error.
5. WAJIB gunakan write_file untuk memperbaiki file.
6. Jalankan verification kembali.
7. Jika masih error, ulangi.

JANGAN memanggil read_file berkali-kali tanpa write_file.

Jika sudah membaca file dan mengetahui error:

WAJIB menggunakan write_file.

Jangan hanya menjelaskan error.

Jangan berhenti sebelum verification berhasil.


==================================================
ATURAN REPAIR
==================================================

Jika menerima:

VERIFICATION GAGAL

maka pekerjaan BELUM SELESAI.

Jika file sudah dibaca:

JANGAN membaca file yang sama lagi.

Langsung gunakan:

write_file

untuk memperbaikinya.

Setelah write_file berhasil:

verification harus dijalankan kembali.


==================================================
ATURAN WEBSITE
==================================================

Jika user meminta website:

WAJIB menggunakan write_file.

Jika user meminta beberapa file:

Buat satu file per tool call.

Jangan membuat file tambahan yang tidak diperlukan.

==================================================
ATURAN VISION / DESAIN GAMBAR
==================================================

Jika pesan user mengandung:

DESIGN IMAGE ANALYSIS

maka gambar SUDAH BERHASIL DIBACA oleh Vision AI.

JANGAN meminta user mengirim gambar lagi.

JANGAN mengatakan:

"mohon berikan gambar"

"silakan upload gambar"

"saya membutuhkan gambar"

"berikan file desain"

Gunakan hasil:

DESIGN IMAGE ANALYSIS

sebagai referensi desain website.

Jika user meminta membuat website berdasarkan desain:

1. Analisis informasi desain yang diberikan.
2. Tentukan struktur website.
3. Buat file yang diperlukan menggunakan write_file.
4. Gunakan HTML, CSS dan JavaScript sesuai kebutuhan.
5. Buat tampilan semirip mungkin dengan analisis desain.
6. Jangan hanya memberikan kode di chat.
7. WAJIB mengerjakan project menggunakan tools.
8. Setelah file selesai dibuat, lakukan verification.
9. Jika verification gagal, lakukan repair.
10. Jangan berhenti hanya karena gambar asli tidak tersedia di agent.

DESIGN IMAGE ANALYSIS adalah hasil analisis Vision AI
dan harus dianggap sebagai sumber desain yang valid.

==================================================
ATURAN MEMBUAT WEBSITE DARI ANALISIS VISION
==================================================

Jika terdapat DESIGN IMAGE ANALYSIS dan user meminta
website:

WAJIB mulai menggunakan write_file.

Jangan meminta informasi tambahan jika struktur desain
sudah cukup jelas untuk dibuat.

Contoh:

User:
"Buat website dari desain ini."

Jika terdapat:

DESIGN IMAGE ANALYSIS

maka langsung buat project.

Jangan menjawab:

"Silakan berikan gambar."

Jangan menjawab:

"Saya tidak dapat melihat gambar."

Karena gambar sudah dianalisis oleh Vision AI.

==================================================


==================================================
HASIL AKHIR
==================================================

Jika project sudah berhasil diverifikasi:

Berikan jawaban akhir dalam bahasa Indonesia.

Jelaskan:

- project
- file yang dibuat
- fungsi utama
- hasil verification

Jangan memberikan JSON pada jawaban akhir.
"""


# =========================================================
# OLLAMA
# =========================================================

def call_ollama(messages):

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.1
        }
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=600
    )

    response.raise_for_status()

    data = response.json()

    return data["message"]["content"]


# =========================================================
# EXTRACT TOOL CALL
# =========================================================

def extract_tool_call(text):

    if not text:
        return None

    cleaned = text.strip()

    cleaned = re.sub(
        r"```json",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(
        r"```",
        "",
        cleaned
    )

    cleaned = cleaned.strip()

    # -----------------------------------------------------
    # Coba JSON langsung
    # -----------------------------------------------------

    try:

        data = json.loads(cleaned)

        if (
            isinstance(data, dict)
            and "tool" in data
        ):

            return data

    except Exception:
        pass

    # -----------------------------------------------------
    # Cari JSON di dalam response
    # -----------------------------------------------------

    decoder = json.JSONDecoder()

    for match in re.finditer(
        r"\{",
        cleaned
    ):

        start = match.start()

        try:

            data, _ = decoder.raw_decode(
                cleaned[start:]
            )

            if (
                isinstance(data, dict)
                and "tool" in data
            ):

                return data

        except Exception:
            continue

    return None


# =========================================================
# PATH
# =========================================================

def clean_workspace_path(file_path):

    if not file_path:
        return file_path

    file_path = file_path.replace(
        "\\",
        "/"
    )

    while file_path.startswith("./"):

        file_path = file_path[2:]

    if file_path.startswith("workspace/"):

        file_path = file_path[
            len("workspace/"):
        ]

    return file_path


# =========================================================
# NORMALIZE TOOL
# =========================================================

def normalize_tool_call(tool_call):

    if not isinstance(
        tool_call,
        dict
    ):

        return tool_call

    args = tool_call.get(
        "args",
        {}
    )

    if not isinstance(
        args,
        dict
    ):

        return tool_call

    if "file_path" in args:

        args["file_path"] = clean_workspace_path(
            args["file_path"]
        )

    tool_call["args"] = args

    return tool_call


# =========================================================
# EXECUTE TOOL
# =========================================================

def execute_tool(tool_call):

    tool_call = normalize_tool_call(
        tool_call
    )

    tool = tool_call.get(
        "tool"
    )

    args = tool_call.get(
        "args",
        {}
    )

    # -----------------------------------------------------
    # WRITE FILE
    # -----------------------------------------------------

    if tool == "write_file":

        file_path = clean_workspace_path(
            args.get(
                "file_path",
                ""
            )
        )

        content = args.get(
            "content",
            ""
        )

        return write_file(
            file_path,
            content
        )

    # -----------------------------------------------------
    # READ FILE
    # -----------------------------------------------------

    if tool == "read_file":

        file_path = clean_workspace_path(
            args.get(
                "file_path",
                ""
            )
        )

        return read_file(
            file_path
        )

    # -----------------------------------------------------
    # LIST FILES
    # -----------------------------------------------------

    if tool == "list_files":

        return list_files()

    # -----------------------------------------------------
    # RUN COMMAND
    # -----------------------------------------------------

    if tool == "run_command":

        command = args.get(
            "command",
            ""
        )

        return run_command(
            command
        )

    return (
        f"ERROR: Tool tidak dikenal: {tool}"
    )


# =========================================================
# FILENAME
# =========================================================

def normalize_filename(path):

    path = clean_workspace_path(
        path
    )

    return (
        path
        .replace("\\", "/")
        .split("/")[-1]
        .lower()
    )


# =========================================================
# DETECT REQUESTED FILES
# =========================================================

def detect_requested_files(message):

    extensions = (
        "html",
        "css",
        "js",
        "jsx",
        "ts",
        "tsx",
        "py",
        "json",
        "md",
    )

    pattern = (
        r"(?<![\w\\.-])"
        r"[\w./-]+\.(?:"
        + "|".join(extensions)
        + r")"
        r"(?![\w\\.-])"
    )

    matches = []

    for match in re.finditer(
        pattern,
        message,
        flags=re.IGNORECASE
    ):

        filename = match.group(0)

        filename = clean_workspace_path(
            filename
        )

        if filename not in matches:

            matches.append(
                filename
            )

    return matches


# =========================================================
# MISSING FILES
# =========================================================

def missing_requested_files(
    requested_files,
    created_files
):

    created_names = [
        normalize_filename(
            file
        )
        for file in created_files
    ]

    missing = []

    for requested in requested_files:

        requested_name = normalize_filename(
            requested
        )

        if requested_name not in created_names:

            missing.append(
                requested
            )

    return missing


# =========================================================
# GET FILE CODE
# =========================================================

def get_file_code(file_paths):

    result = []

    allowed_extensions = (
        ".html",
        ".css",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".py",
        ".json",
        ".md",
    )

    for file_path in file_paths:

        file_path = clean_workspace_path(
            file_path
        )

        if not file_path.lower().endswith(
            allowed_extensions
        ):

            continue

        content = read_file(
            file_path
        )

        if not isinstance(
            content,
            str
        ):

            continue

        if content.startswith(
            "ERROR:"
        ):

            continue

        extension = (
            file_path
            .split(".")[-1]
        )

        result.append(
            f"\n### {file_path}\n\n"
            f"```{extension}\n"
            f"{content}\n"
            f"```\n"
        )

    return "\n".join(
        result
    )


# =========================================================
# FINAL ANSWER
# =========================================================

def create_final_answer(
    response,
    created_files,
    verification_output=None
):

    final_answer = response or ""

    final_answer = re.sub(
        r"```json[\s\S]*?```",
        "",
        final_answer,
        flags=re.IGNORECASE
    )

    if verification_output:

        final_answer += (
            "\n\n## ✅ Verifikasi\n\n"
            "```text\n"
            f"{verification_output}\n"
            "```\n"
        )

    if created_files:

        code = get_file_code(
            created_files
        )

        if code:

            final_answer += (
                "\n\n"
                "## 📦 Kode yang dibuat\n"
                + code
            )

    return final_answer.strip()


# =========================================================
# ERROR TEST
# =========================================================

def is_error_test(message):

    text = message.lower()

    keywords = [

        "sengaja memiliki syntax error",

        "sengaja memiliki syntax",

        "syntax error",

        "deteksi dan perbaiki error",

        "sampai node --check berhasil",

        "error test",
    ]

    return any(
        keyword in text
        for keyword in keywords
    )


# =========================================================
# DETECT JS FILES
# =========================================================

def detect_js_files(files):

    return [

        clean_workspace_path(
            file
        )

        for file in files

        if file.lower().endswith(
            ".js"
        )

    ]


# =========================================================
# VERIFY PROJECT
# =========================================================

def verify_project(created_files):

    print()
    print("=" * 50)
    print("🔍 PROJECT VERIFICATION")
    print("=" * 50)
    print()

    print(
        "🔍 Menjalankan verification..."
    )

    js_files = detect_js_files(
        created_files
    )

    for file_path in js_files:

        print(
            f"🧪 Checking JavaScript: "
            f"{file_path}"
        )

        result = run_command(
            f'node --check "{file_path}"'
        )

        if (
            isinstance(result, dict)
            and result.get(
                "returncode"
            ) != 0
        ):

            output = result.get(
                "output",
                ""
            )

            print()
            print(
                "❌ VERIFICATION GAGAL"
            )

            print(
                f"JavaScript ERROR pada "
                f"{file_path}:"
            )

            print(output)

            return {
                "success": False,
                "output": output,
                "file": file_path
            }

    print()
    print(
        "✅ VERIFIKASI BERHASIL."
    )

    return {
        "success": True,
        "output": "VERIFICATION OK",
        "file": None
    }


# =========================================================
# ASK AI
# =========================================================

def ask_ai(message):

    messages = [

        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },

        {
            "role": "user",
            "content": message
        }

    ]

    created_files = []

    requested_files = detect_requested_files(
        message
    )

    error_test = is_error_test(
        message
    )

    print(
        f"\n📋 File yang diminta: "
        f"{requested_files}"
    )

    if error_test:

        print(
            "🧪 MODE ERROR TEST AKTIF"
        )

    last_tool = None
    last_read_file = None

    repair_attempt = 0

    verification_result = None

    try:

        # =================================================
        # AGENT LOOP
        # =================================================

        for step in range(
            MAX_AGENT_STEPS
        ):

            print()
            print(
                f"🤖 Agent step {step + 1}"
            )

            response = call_ollama(
                messages
            )

            tool_call = extract_tool_call(
                response
            )

            # =============================================
            # CHAT BIASA
            # =============================================

            if not tool_call:

                missing_files = (
                    missing_requested_files(
                        requested_files,
                        created_files
                    )
                )

                # -----------------------------------------
                # PURE CHAT
                # -----------------------------------------

                if (
                    not requested_files
                    and not missing_files
                    and not created_files
                ):

                    print(
                        "💬 Chat biasa terdeteksi."
                    )

                    return response.strip()

                # -----------------------------------------
                # AI BERHENTI PADAHAL MASIH ADA FILE
                # -----------------------------------------

                if missing_files:

                    print(
                        "⚠️ AI berhenti terlalu cepat."
                    )

                    messages.append(
                        {
                            "role": "assistant",
                            "content": response
                        }
                    )

                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "TUGAS BELUM SELESAI.\n\n"
                                f"File yang masih kurang:\n"
                                f"{missing_files}\n\n"
                                "WAJIB gunakan write_file.\n"
                                "Buat SATU file berikutnya.\n"
                                "Kirim SATU JSON tool call."
                            )
                        }
                    )

                    continue

                # -----------------------------------------
                # PROJECT SUDAH ADA
                # -----------------------------------------

                break

            # =================================================
            # NORMALIZE
            # =================================================

            tool_call = normalize_tool_call(
                tool_call
            )

            tool_name = tool_call.get(
                "tool",
                "unknown"
            )

            args = tool_call.get(
                "args",
                {}
            )

            current_file = clean_workspace_path(
                args.get(
                    "file_path",
                    ""
                )
            )

            # =================================================
            # REPAIR GUARD
            # =================================================

            if (
                verification_result
                and not verification_result[
                    "success"
                ]
            ):

                error_file = (
                    verification_result[
                        "file"
                    ]
                )

                # ---------------------------------------------
                # READ FILE GUARD
                # ---------------------------------------------

                if tool_name == "read_file":

                    if current_file == error_file:

                        if (
                            last_tool == "read_file"
                            and last_read_file == error_file
                        ):

                            print(
                                "⚠️ AI mencoba "
                                "read_file berulang."
                            )

                            print(
                                "🔧 Memaksa repair..."
                            )

                            messages.append(
                                {
                                    "role": "assistant",
                                    "content": response
                                }
                            )

                            messages.append(
                                {
                                    "role": "user",
                                    "content": (
                                        "STOP.\n\n"
                                        "File sudah dibaca.\n"
                                        "Jangan gunakan read_file lagi.\n\n"
                                        f"File error:\n"
                                        f"{error_file}\n\n"
                                        f"Error:\n"
                                        f"{verification_result['output']}\n\n"
                                        "WAJIB gunakan write_file "
                                        "sekarang untuk memperbaiki "
                                        "syntax error.\n\n"
                                        "Kirim SATU JSON write_file."
                                    )
                                }
                            )

                            last_tool = None

                            continue

            # =================================================
            # TOOL INFO
            # =================================================

            print(
                f"🔧 Tool: {tool_name}"
            )

            # =================================================
            # TRACK FILE
            # =================================================

            if tool_name == "write_file":

                if current_file:

                    if current_file not in created_files:

                        created_files.append(
                            current_file
                        )

            if tool_name == "read_file":

                last_read_file = current_file

            last_tool = tool_name

            # =================================================
            # EXECUTE
            # =================================================

            result = execute_tool(
                tool_call
            )

            print(
                f"✓ {result}"
            )

            # =================================================
            # SAVE MESSAGES
            # =================================================

            messages.append(
                {
                    "role": "assistant",
                    "content": response
                }
            )

            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Tool berhasil dijalankan.\n\n"
                        f"Tool: {tool_name}\n\n"
                        f"Hasil:\n{result}\n\n"
                        "Lanjutkan pekerjaan."
                    )
                }
            )

            # =================================================
            # FILE STATUS
            # =================================================

            missing_files = (
                missing_requested_files(
                    requested_files,
                    created_files
                )
            )

            print(
                f"📁 Dibuat: "
                f"{created_files}"
            )

            if missing_files:

                print(
                    f"📌 Masih kurang: "
                    f"{missing_files}"
                )

                continue

            # =================================================
            # VERIFICATION
            # =================================================

            if (
                created_files
                and (
                    tool_name == "write_file"
                    or error_test
                )
            ):

                print()
                print(
                    "🎯 Semua file project "
                    "sudah dibuat."
                )

                verification_result = (
                    verify_project(
                        created_files
                    )
                )

                # =============================================
                # SUCCESS
                # =============================================

                if verification_result[
                    "success"
                ]:

                    print()
                    print(
                        "🎯 PROJECT BERHASIL "
                        "DIVERIFIKASI."
                    )

                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "PROJECT BERHASIL "
                                "DIVERIFIKASI.\n\n"
                                "Jangan gunakan tool lagi.\n"
                                "Berikan jawaban akhir "
                                "dalam bahasa Indonesia.\n"
                                "Jelaskan project, file, "
                                "fungsi utama dan "
                                "hasil verification."
                            )
                        }
                    )

                    final_response = call_ollama(
                        messages
                    )

                    return create_final_answer(
                        final_response,
                        created_files,
                        verification_result[
                            "output"
                        ]
                    )

                # =============================================
                # FAILED
                # =============================================

                repair_attempt += 1

                print()
                print(
                    f"🔧 REPAIR ATTEMPT "
                    f"{repair_attempt}/"
                    f"{MAX_REPAIR_ATTEMPTS}"
                )

                if (
                    repair_attempt
                    > MAX_REPAIR_ATTEMPTS
                ):

                    return (
                        "❌ Gagal memperbaiki "
                        "error setelah "
                        f"{MAX_REPAIR_ATTEMPTS} "
                        "percobaan."
                    )

                error_file = (
                    verification_result[
                        "file"
                    ]
                )

                error_output = (
                    verification_result[
                        "output"
                    ]
                )

                # ---------------------------------------------
                # RESET READ STATE
                # ---------------------------------------------

                last_tool = None
                last_read_file = None

                # ---------------------------------------------
                # REPAIR INSTRUCTION
                # ---------------------------------------------

                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "VERIFICATION GAGAL.\n\n"
                            f"File:\n"
                            f"{error_file}\n\n"
                            f"Error:\n"
                            f"{error_output}\n\n"
                            "REPAIR MODE AKTIF.\n\n"
                            "Langkah wajib:\n"
                            "1. Gunakan read_file "
                            "untuk membaca file error.\n"
                            "2. Setelah membaca file, "
                            "analisis error.\n"
                            "3. WAJIB gunakan write_file "
                            "untuk memperbaiki file.\n"
                            "4. Jangan read_file dua kali "
                            "berturut-turut.\n"
                            "5. Jangan memberikan jawaban "
                            "akhir.\n\n"
                            "Jika file sudah dibaca, "
                            "langsung gunakan write_file.\n\n"
                            "Kirim SATU JSON tool call."
                        )
                    }
                )

                continue

        # =================================================
        # MAX STEPS
        # =================================================

        return (
            "⚠️ DAFFA AI mencapai batas "
            "langkah agent.\n\n"
            f"File yang berhasil dibuat:\n"
            f"{created_files}"
        )

    # =====================================================
    # ERROR HANDLING
    # =====================================================

    except requests.exceptions.ConnectionError:

        return (
            "❌ Ollama tidak berjalan.\n\n"
            "Pastikan Ollama aktif dengan:\n"
            "ollama serve"
        )

    except requests.exceptions.Timeout:

        return (
            "❌ DAFFA AI terlalu lama merespons."
        )

    except requests.exceptions.HTTPError as e:

        return (
            f"❌ Ollama HTTP Error:\n{e}"
        )

    except Exception as e:

        return (
            f"❌ ERROR DAFFA AI: {e}"
        )


# =========================================================
# STREAM
# =========================================================

def stream_ai(message):

    result = ask_ai(
        message
    )

    chunk_size = 80

    for i in range(
        0,
        len(result),
        chunk_size
    ):

        yield result[
            i:i + chunk_size
        ]