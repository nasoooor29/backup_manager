import argparse
import os
import signal
import subprocess
import sys

from src.utils import BACKUPS_DIR, PID_FILE, ROOT, SCHEDULES_FILE, SERVICE_FILE, get_logger, parse_schedule

log = get_logger("backup_manager.log")


class ManagerArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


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
        source, backup_time, backup_name = parsed_schedule
        schedule_line = f"{source};{backup_time};{backup_name}"

        with SCHEDULES_FILE.open("a", encoding="utf-8") as schedules_file:
            schedules_file.write(f"{schedule_line}\n")
        log(f"New schedule added: {schedule_line}")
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
        parser = ManagerArgumentParser(prog="manager", add_help=False)
        subcommands = parser.add_subparsers(dest="command")

        subcommands.add_parser("start", add_help=False)
        subcommands.add_parser("stop", add_help=False)
        subcommands.add_parser("list", add_help=False)
        subcommands.add_parser("backups", add_help=False)

        create = subcommands.add_parser("create", add_help=False)
        create.add_argument("schedule")

        delete = subcommands.add_parser("delete", add_help=False)
        delete.add_argument("index")

        args = parser.parse_args()
        if args.command is None:
            log("Error: unknown instruction")
            return

        match args.command:
            case "start":
                start_service()
            case "stop":
                stop_service()
            case "create":
                create_schedule(args.schedule)
            case "list":
                list_schedules()
            case "delete":
                delete_schedule(args.index)
            case "backups":
                list_backups()
            case _:
                log("Error: unknown instruction")
    except Exception:
        log("Error: unknown instruction")


if __name__ == "__main__":
    main()
