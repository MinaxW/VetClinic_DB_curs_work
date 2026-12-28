import os
import posixpath
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Чтобы импорты app.* работали при запуске из scripts/ и из Task Scheduler
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

import paramiko

from app.core.db import Session
from app.models.backup import BackupLog


# Настройки из .env
PG_BACKUP_USER = os.environ["PG_BACKUP_USER"]
PG_BACKUP_PASSWORD = os.environ["PG_BACKUP_PASSWORD"]
PG_BACKUP_HOST = os.environ["PG_BACKUP_HOST"]
PG_BACKUP_PORT = os.environ["PG_BACKUP_PORT"]
PG_BACKUP_DB = os.environ["PG_BACKUP_DB"]

BACKUP_LOCAL_DIR = Path(os.environ.get("BACKUP_LOCAL_DIR", "")) \
    if os.environ.get("BACKUP_LOCAL_DIR") \
    else ROOT / "backups"
BACKUP_RETENTION_DAYS = int(os.environ["BACKUP_RETENTION_DAYS"])

SFTP_HOST = os.environ["SFTP_HOST"]
SFTP_PORT = int(os.environ["SFTP_PORT"])
SFTP_USER = os.environ["SFTP_USER"]
SFTP_PASSWORD = os.environ["SFTP_PASSWORD"]
SFTP_REMOTE_DIR = os.environ["SFTP_REMOTE_DIR"]

PG_DUMP_PATH = os.environ["PG_DUMP_PATH"]


# Журнал (BackupLog)
def _log_start(filename: str) -> int:
    with Session() as session, session.begin():
        log = BackupLog(
            filename=filename,
            status="running",
            started_at=datetime.now(),
        )
        session.add(log)
        session.flush()
        return log.id


def _log_finish(log_id: int, status: str,
                error_text: str | None = None,
                size_bytes: int | None = None) -> None:
    with Session() as session, session.begin():
        log = session.get(BackupLog, log_id)
        if log is None:
            return
        log.status = status
        log.finished_at = datetime.now()
        log.error_text = error_text[:4000] if error_text else None
        log.size_bytes = size_bytes


# pg_dump
def _run_pg_dump(local_path: Path) -> None:
    env = {**os.environ, "PGPASSWORD": PG_BACKUP_PASSWORD}
    cmd = [
        PG_DUMP_PATH,
        "-U", PG_BACKUP_USER,
        "-h", PG_BACKUP_HOST,
        "-p", PG_BACKUP_PORT,
        "-Fc",
        "-f", str(local_path),
        PG_BACKUP_DB,
    ]
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"pg_dump завершился с кодом {result.returncode}: "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )


# операции с SFTP
def _sftp_connect():
    transport = paramiko.Transport((SFTP_HOST, SFTP_PORT))
    transport.connect(username=SFTP_USER, password=SFTP_PASSWORD)
    sftp = paramiko.SFTPClient.from_transport(transport)
    return transport, sftp


def _sftp_put(sftp, local_path: Path, remote_path: str) -> None:
    sftp.put(str(local_path), remote_path)

# Удаляет на SFTP-сервере файлы backup_*.dump старше N дней.
def _rotate_remote(sftp) -> int:
    threshold = datetime.now() - timedelta(days=BACKUP_RETENTION_DAYS)
    removed = 0
    try:
        entries = sftp.listdir_attr(SFTP_REMOTE_DIR)
    except FileNotFoundError:
        return 0

    for entry in entries:
        if not entry.filename.startswith("backup_") \
                or not entry.filename.endswith(".dump"):
            continue
        if entry.st_mtime is None:
            continue
        mtime = datetime.fromtimestamp(entry.st_mtime)
        if mtime < threshold:
            try:
                sftp.remove(posixpath.join(SFTP_REMOTE_DIR, entry.filename))
                removed += 1
            except Exception:
                pass
    return removed


def main() -> int:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"backup_{ts}.dump"
    local_path = BACKUP_LOCAL_DIR / filename
    remote_path = posixpath.join(SFTP_REMOTE_DIR, filename)

    BACKUP_LOCAL_DIR.mkdir(parents=True, exist_ok=True)

    log_id = _log_start(filename)
    size_bytes: int | None = None
    transport = None
    sftp = None

    try:
        # Дамп во временный локальный файл
        _run_pg_dump(local_path)
        size_bytes = local_path.stat().st_size

        # Отправка на SFTP
        transport, sftp = _sftp_connect()
        _sftp_put(sftp, local_path, remote_path)

        # Ротация на удалённом сервере
        removed = _rotate_remote(sftp)

        # Удалить локальный
        local_path.unlink()

        _log_finish(log_id, status="success", size_bytes=size_bytes)
        return 0

    except Exception as e:
        _log_finish(log_id, status="failed",
                    error_text=f"{type(e).__name__}: {e}",
                    size_bytes=size_bytes)
        return 1

    finally:
        if sftp is not None:
            try:
                sftp.close()
            except Exception:
                pass
        if transport is not None:
            try:
                transport.close()
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main())