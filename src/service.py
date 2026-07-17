import signal
import sys
import tarfile
import time
from datetime import datetime

from src.utils import BACKUPS_DIR, ROOT, SCHEDULES_FILE, get_logger, parse_schedule

log = get_logger("backup_service.log")
SLEEP_SECONDS = 45

running = True


def stop_service(signum, frame):
    global running
    running = False


def load_schedules():
    try:
        with SCHEDULES_FILE.open("r", encoding="utf-8") as schedules_file:
            return [line.strip() for line in schedules_file if line.strip()]
    except Exception:
        log("Error: cannot open backup_schedules")
        return []


def create_backup(source, backup_name):
    try:
        source_path = (ROOT / source).resolve()
        if not source_path.exists():
            log(f"Error: can't find {source}")
            return False

        BACKUPS_DIR.mkdir(exist_ok=True)
        backup_path = BACKUPS_DIR / f"{backup_name}.tar"
        with tarfile.open(backup_path, "w") as tar_file:
            tar_file.add(source_path, arcname=source_path.name)
        log(f"Backup done for {source} in backups/{backup_name}.tar")
        return True
    except Exception:
        log(f"Error: can't backup {source}")
        return False


def check_schedules(done_this_minute):
    try:
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        current_day = now.strftime("%Y-%m-%d")

        for schedule in load_schedules():
            parsed_schedule = parse_schedule(schedule)
            if parsed_schedule is None:
                log(f"Error: malformed schedule: {schedule}")
                continue

            source, backup_time, backup_name = parsed_schedule
            schedule_key = (current_day, schedule)
            if backup_time == current_time and schedule_key not in done_this_minute:
                if create_backup(source, backup_name):
                    done_this_minute.add(schedule_key)
    except Exception:
        log("Error: cannot check schedules")


def main():
    try:
        signal.signal(signal.SIGTERM, stop_service)
        signal.signal(signal.SIGINT, stop_service)

        done_this_minute = set()
        while running:
            check_schedules(done_this_minute)
            time.sleep(SLEEP_SECONDS)
    except Exception:
        log("Error: backup_service stopped unexpectedly")
        sys.exit(1)


if __name__ == "__main__":
    main()
