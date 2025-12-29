import os
import json
from pathlib import Path
from datetime import datetime, timedelta

# ================= LOAD CONFIG =================
with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)

TARGET_DIR = config["target_directory"]
RETENTION_RULES = config["retention_rules_minutes"]
DEFAULT_RETENTION = config["default_retention_minutes"]
EXCLUDE_FILES = set(config["exclude_files"])
MAX_DELETE = config["max_delete_per_run"]

LOG_FILE = "data_retention.log"
PREVIEW_FILE = "preview_report.txt"
# ===============================================

now = datetime.now()

def log(message):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now()} | {message}\n")

def get_retention_minutes(file_path):
    return RETENTION_RULES.get(file_path.suffix.lower(), DEFAULT_RETENTION)

def scan_files(directory):
    candidates = []

    for file_path in Path(directory).rglob("*"):
        if not file_path.is_file():
            continue

        if file_path.name in EXCLUDE_FILES:
            continue

        modified_time = datetime.fromtimestamp(file_path.stat().st_mtime)
        retention_minutes = get_retention_minutes(file_path)
        deadline = modified_time + timedelta(minutes=retention_minutes)

        if now >= deadline:
            candidates.append({
                "path": file_path,
                "modified": modified_time,
                "deadline": deadline,
                "retention": retention_minutes
            })

    return candidates

def generate_preview_report(files):
    with open(PREVIEW_FILE, "w", encoding="utf-8") as f:
        f.write("DATA RETENTION PREVIEW REPORT\n")
        f.write(f"Generated at: {now}\n\n")

        for file in files:
            f.write(
                f"FILE: {file['path']}\n"
                f"LAST MODIFIED: {file['modified']}\n"
                f"RETENTION (minutes): {file['retention']}\n"
                f"DELETION DEADLINE: {file['deadline']}\n"
                f"STATUS: ELIGIBLE FOR DELETION\n\n"
            )

def main():
    print("\n===== DATA RETENTION TOOL (AUTOMATED MODE) =====")
    print(f"Target Directory : {TARGET_DIR}")

    files_to_delete = scan_files(TARGET_DIR)

    generate_preview_report(files_to_delete)

    if not files_to_delete:
        print("No files eligible for deletion.")
        log("No files eligible for deletion.")
        return

    if len(files_to_delete) > MAX_DELETE:
        log(
            f"ABORTED: {len(files_to_delete)} files exceed max delete limit ({MAX_DELETE})"
        )
        print("Deletion aborted: max delete limit exceeded.")
        return

    deleted_count = 0

    for file in files_to_delete:
        try:
            os.remove(file["path"])
            deleted_count += 1

            log(
                f"ACTION=DELETE | FILE={file['path']} | "
                f"LAST_MODIFIED={file['modified']} | "
                f"DEADLINE={file['deadline']} | "
                f"REASON=Retention exceeded"
            )
        except Exception as e:
            log(f"ERROR deleting {file['path']} | {e}")

    log(f"Deletion completed | Files deleted: {deleted_count}")
    print(f"Deletion completed. Files deleted: {deleted_count}")

if __name__ == "__main__":
    main()
