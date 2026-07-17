from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "logs"
BACKUPS_DIR = ROOT / "backups"
SCHEDULES_FILE = ROOT / "backup_schedules.txt"
PID_FILE = ROOT / ".backup_service.pid"
SERVICE_FILE = Path(__file__).resolve().parent / "service.py"


def timestamp():
    return datetime.now().strftime("[%d/%m/%Y %H:%M]")


def get_logger(log_file_name: str):
    log_file = LOG_DIR / log_file_name
    log_file.parent.mkdir(parents=True, exist_ok=True)

    def log(message):
        try:
            with log_file.open("a", encoding="utf-8") as f:
                f.write(f"{timestamp()} {message}\n")
        except Exception:
            pass

    return log


def parse_schedule(schedule):
    try:
        parts = schedule.strip().split(";")
        if len(parts) != 3:
            return None

        source, backup_time, backup_name = [part.strip() for part in parts]
        if not source or not backup_time or not backup_name:
            return None

        hour_text, minute_text = backup_time.split(":")
        if len(hour_text) != 2 or len(minute_text) != 2:
            return None

        hour = int(hour_text)
        minute = int(minute_text)
        if hour < 0 or hour > 23 or minute < 0 or minute > 59:
            return None

        return source, backup_time, backup_name
    except Exception:
        return None
