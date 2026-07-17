# Backup Manager

Simple Python backup scheduler. It creates `.tar` backups from configured files or directories.

Files:

- `backup_manager.py`: CLI for schedules and service control
- `backup_service.py`: background backup service
- `audit.sh`: automated project audit

## Schedule Format

```text
path_to_backup;HH:MM;backup_name
```

Example:

```bash
uv run manager create "testing;16:07;backup_test"
```

## Commands

```bash
uv run manager create "path;HH:MM;backup_name"
uv run manager list
uv run manager delete 0
uv run manager start
uv run manager stop
uv run manager backups
```

Backups are saved in `./backups`.

Logs are saved in:

- `./logs/backup_manager.log`
- `./logs/backup_service.log`

## Test

Run the full audit:

```bash
./audit.sh
```

Expected result:

```text
Passed: 21
Failed: 0
```

Manual quick test:

```bash
rm -rf logs backups backup_schedules.txt testing .backup_service.pid
mkdir testing
touch testing/file1 testing/file2
uv run manager create "testing;$(date +%H:%M);backup_test"
uv run manager start
sleep 3
uv run manager backups
tar -tf backups/backup_test.tar
uv run manager stop
```

## Requirements

- Python 3
- Bash for `audit.sh`
- `zip` for one audit check
