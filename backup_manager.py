import os
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
BACKUPS_DIR = ROOT / "backups"
SCHEDULES_FILE = ROOT / "backup_schedules.txt"
SERVICE_FILE = ROOT / "backup_service.py"
PID_FILE = ROOT / ".backup_service.pid"
MANAGER_LOG = LOG_DIR / "backup_manager.log"


def timestamp():
    return datetime.now().strftime("[%d/%m/%Y %H:%M]")


def log(message):
    try:
        LOG_DIR.mkdir(exist_ok=True)
        with MANAGER_LOG.open("a", encoding="utf-8") as log_file:
            log_file.write(f"{timestamp()} {message}\n")
    except Exception:
        pass


def parse_schedule(schedule):
    try:
        parts = schedule.split(";")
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

        return f"{source};{backup_time};{backup_name}"
    except Exception:
        return None


def is_service_running():
    try:
        if not PID_FILE.exists():
            return False

        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        try:
            PID_FILE.unlink()
        except Exception:
            pass
        return False
    except Exception:
        return False


def start_service():
    try:
        if is_service_running():
            log("Error: backup_service already running")
            return

        process = subprocess.Popen(
            [sys.executable, str(SERVICE_FILE)],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        PID_FILE.write_text(str(process.pid), encoding="utf-8")
        log("backup_service started")
    except Exception:
        log("Error: can't start backup_service")


def stop_service():
    try:
        if not is_service_running():
            log("Error: can't stop backup_service")
            return

        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        os.kill(pid, signal.SIGTERM)
        try:
            PID_FILE.unlink()
        except Exception:
            pass
        log("backup_service stopped")
    except Exception:
        log("Error: can't stop backup_service")


def create_schedule(schedule):
    try:
        parsed_schedule = parse_schedule(schedule)
        if parsed_schedule is None:
            log(f"Error: malformed schedule: {schedule}")
            return

        with SCHEDULES_FILE.open("a", encoding="utf-8") as schedules_file:
            schedules_file.write(f"{parsed_schedule}\n")
        log(f"New schedule added: {parsed_schedule}")
    except Exception:
        log(f"Error: malformed schedule: {schedule}")


def list_schedules():
    try:
        with SCHEDULES_FILE.open("r", encoding="utf-8") as schedules_file:
            schedules = [line.rstrip("\n") for line in schedules_file]

        for index, schedule in enumerate(schedules):
            print(f"{index}: {schedule}")
        log("Show schedules list")
    except Exception:
        log("Error: can't find backup_schedules.txt")


def delete_schedule(index_text):
    try:
        index = int(index_text)
        with SCHEDULES_FILE.open("r", encoding="utf-8") as schedules_file:
            schedules = schedules_file.readlines()

        if index < 0 or index >= len(schedules):
            log(f"Error: can't find schedule at index {index_text}")
            return

        del schedules[index]
        with SCHEDULES_FILE.open("w", encoding="utf-8") as schedules_file:
            schedules_file.writelines(schedules)
        log(f"Schedule at index {index_text} deleted")
    except FileNotFoundError:
        log("Error: can't find backup_schedules.txt")
    except Exception:
        log(f"Error: can't find schedule at index {index_text}")


def list_backups():
    try:
        if not BACKUPS_DIR.is_dir():
            log("Error: can't find backups directory")
            return

        for backup_file in sorted(BACKUPS_DIR.iterdir()):
            if backup_file.is_file():
                print(backup_file.name)
        log("Show backups list")
    except Exception:
        log("Error: can't find backups directory")


def main():
    try:
        if len(sys.argv) < 2:
            log("Error: unknown instruction")
            return

        command = sys.argv[1]
        if command == "start" and len(sys.argv) == 2:
            start_service()
        elif command == "stop" and len(sys.argv) == 2:
            stop_service()
        elif command == "create" and len(sys.argv) == 3:
            create_schedule(sys.argv[2])
        elif command == "list" and len(sys.argv) == 2:
            list_schedules()
        elif command == "delete" and len(sys.argv) == 3:
            delete_schedule(sys.argv[2])
        elif command == "backups" and len(sys.argv) == 2:
            list_backups()
        else:
            log("Error: unknown instruction")
    except Exception:
        log("Error: unknown instruction")


if __name__ == "__main__":
    main()
