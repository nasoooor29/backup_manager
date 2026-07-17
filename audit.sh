#!/usr/bin/env bash
set -u

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR" || exit 1

pass_count=0
fail_count=0

print_step() {
    printf '\n==> %s\n' "$1"
}

pass() {
    pass_count=$((pass_count + 1))
    printf '[PASS] %s\n' "$1"
}

fail() {
    fail_count=$((fail_count + 1))
    printf '[FAIL] %s\n' "$1"
}

assert_file_exists() {
    if [ -f "$1" ]; then
        pass "$2"
    else
        fail "$2"
    fi
}

assert_dir_exists() {
    if [ -d "$1" ]; then
        pass "$2"
    else
        fail "$2"
    fi
}

assert_contains() {
    if [ -f "$1" ] && grep -q "$2" "$1"; then
        pass "$3"
    else
        fail "$3"
    fi
}

cleanup() {
    python3 ./backup_manager.py stop >/dev/null 2>&1 || true
    rm -rf logs backups backup_schedules.txt testing testing2 zip_source zip_source.zip .backup_service.pid
}

print_step "Fresh environment"
cleanup

print_step "Required scripts exist"
assert_file_exists "backup_manager.py" "backup_manager.py is present"
assert_file_exists "backup_service.py" "backup_service.py is present"

print_step "Create first schedule"
python3 ./backup_manager.py create "test2;18:15;backup_test2"
assert_file_exists "backup_schedules.txt" "backup_schedules.txt was created"
if [ "$(cat backup_schedules.txt 2>/dev/null)" = "test2;18:15;backup_test2" ]; then
    pass "schedule format is correct"
else
    fail "schedule format is correct"
fi

print_step "Stop while service is not running"
python3 ./backup_manager.py stop
assert_dir_exists "logs" "logs directory was created"
assert_file_exists "logs/backup_manager.log" "backup_manager.log was created"
assert_contains "logs/backup_manager.log" "Error: can't stop backup_service" "stop error was logged"

print_step "Create, list, and delete schedules"
python3 ./backup_manager.py create "test3;18:16;backup_test3"
python3 ./backup_manager.py create "test4;18:17;backup_test4"
list_output="$(python3 ./backup_manager.py list)"
printf '%s\n' "$list_output"
if printf '%s\n' "$list_output" | grep -q "0: test2;18:15;backup_test2" && printf '%s\n' "$list_output" | grep -q "2: test4;18:17;backup_test4"; then
    pass "list shows schedules with indexes"
else
    fail "list shows schedules with indexes"
fi
python3 ./backup_manager.py delete 1
list_output="$(python3 ./backup_manager.py list)"
printf '%s\n' "$list_output"
if printf '%s\n' "$list_output" | grep -q "1: test4;18:17;backup_test4" && ! printf '%s\n' "$list_output" | grep -q "test3;18:16;backup_test3"; then
    pass "delete removes index and reindexes list"
else
    fail "delete removes index and reindexes list"
fi

print_step "Start service and duplicate start error"
python3 ./backup_manager.py start
sleep 1
if ps -ef | grep "[b]ackup_service.py" >/dev/null; then
    pass "backup_service.py process is running"
else
    fail "backup_service.py process is running"
fi
python3 ./backup_manager.py start
assert_contains "logs/backup_manager.log" "Error: backup_service already running" "duplicate start error was logged"
python3 ./backup_manager.py stop
sleep 1

print_step "Create a backup for the current minute"
cleanup
mkdir -p testing testing2
touch testing/file1 testing/file2 testing/file3
current_time="$(date +%H:%M)"
python3 ./backup_manager.py create "testing;${current_time};backup_test"
python3 ./backup_manager.py create "testing2;00:00;passed_time_backup"
python3 ./backup_manager.py start
sleep 3
backups_output="$(python3 ./backup_manager.py backups)"
printf '%s\n' "$backups_output"
if printf '%s\n' "$backups_output" | grep -q "backup_test.tar"; then
    pass "current-minute backup was created"
else
    fail "current-minute backup was created"
fi
if printf '%s\n' "$backups_output" | grep -q "passed_time_backup.tar"; then
    fail "passed-time backup was not created"
else
    pass "passed-time backup was not created"
fi
if tar -tf backups/backup_test.tar | grep -q "testing/file1"; then
    pass "tar archive contains original files"
else
    fail "tar archive contains original files"
fi
python3 ./backup_manager.py stop
sleep 1

print_step "Create a backup that contains a zip file"
cleanup
mkdir -p zip_source/folder
printf 'audit data\n' > zip_source/folder/file.txt
zip -qr zip_source.zip zip_source
current_time="$(date +%H:%M)"
python3 ./backup_manager.py create "zip_source.zip;${current_time};zip_backup"
python3 ./backup_manager.py start
sleep 3
if [ -f backups/zip_backup.tar ] && tar -tf backups/zip_backup.tar | grep -q "zip_source.zip"; then
    pass "zip file backup was created successfully"
else
    fail "zip file backup was created successfully"
fi
python3 ./backup_manager.py stop
sleep 1

print_step "Error handling"
cleanup
python3 ./backup_manager.py invalid_command
python3 ./backup_manager.py stop
python3 ./backup_manager.py create "wrong_format"
python3 ./backup_manager.py backups
python3 ./backup_manager.py start
sleep 1
python3 ./backup_manager.py start
sleep 1
assert_contains "logs/backup_manager.log" "Error: unknown instruction" "unknown instruction was logged"
assert_contains "logs/backup_manager.log" "Error: can't stop backup_service" "stop without service was logged"
assert_contains "logs/backup_manager.log" "Error: malformed schedule: wrong_format" "malformed schedule was logged"
assert_contains "logs/backup_manager.log" "Error: can't find backups directory" "missing backups directory was logged"
assert_contains "logs/backup_manager.log" "Error: backup_service already running" "already running was logged"
assert_contains "logs/backup_service.log" "Error: cannot open backup_schedules" "missing schedules file was logged by service"
python3 ./backup_manager.py stop

print_step "Summary"
printf 'Passed: %s\nFailed: %s\n' "$pass_count" "$fail_count"

if [ "$fail_count" -eq 0 ]; then
    exit 0
fi
exit 1
