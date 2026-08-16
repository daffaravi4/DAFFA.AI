from pathlib import Path
import subprocess


WORKSPACE = Path(__file__).resolve().parent.parent / "workspace"


def safe_path(file_path):
    """Memastikan file tetap berada di dalam workspace."""

    path = (WORKSPACE / file_path).resolve()

    try:
        path.relative_to(WORKSPACE.resolve())
    except ValueError:
        raise ValueError(
            "Path berada di luar workspace."
        )

    return path


def list_files():
    """Menampilkan semua file dan folder di workspace."""

    items = []

    for path in WORKSPACE.rglob("*"):

        if ".git" in path.parts or ".venv" in path.parts:
            continue

        relative = path.relative_to(WORKSPACE)

        if path.is_dir():
            items.append(f"[DIR] {relative}")
        else:
            items.append(f"[FILE] {relative}")

    return items


def read_file(file_path):
    """Membaca isi file dari workspace."""

    try:
        path = safe_path(file_path)
    except ValueError as e:
        return f"ERROR: {e}"

    if not path.exists():
        return f"ERROR: File tidak ditemukan: {file_path}"

    if not path.is_file():
        return f"ERROR: Bukan file: {file_path}"

    try:
        return path.read_text(encoding="utf-8")

    except Exception as e:
        return f"ERROR membaca file: {e}"


def write_file(file_path, content):
    """Membuat atau mengganti isi file."""

    try:
        path = safe_path(file_path)
    except ValueError as e:
        return f"ERROR: {e}"

    try:
        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        path.write_text(
            content,
            encoding="utf-8"
        )

        return f"SUCCESS: File berhasil ditulis: {file_path}"

    except Exception as e:
        return f"ERROR menulis file: {e}"

def run_command(command):
    """Menjalankan command di dalam workspace dengan timeout."""

    try:

        process = subprocess.Popen(
            command,
            shell=True,
            cwd=WORKSPACE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        try:

            stdout, stderr = process.communicate(
                timeout=30
            )

        except subprocess.TimeoutExpired:

            process.kill()

            stdout, stderr = process.communicate()

            output = stdout or ""

            if stderr:
                output += "\n" + stderr

            return {
                "returncode": -1,
                "output": (
                    output.strip()
                    + "\n\n"
                    "ERROR: Command dihentikan "
                    "karena timeout 30 detik."
                )
            }

        output = stdout or ""

        if stderr:
            output += "\n" + stderr

        return {
            "returncode": process.returncode,
            "output": output.strip()
        }

    except Exception as e:

        return {
            "returncode": -1,
            "output": (
                f"ERROR menjalankan command: {e}"
            )
        }