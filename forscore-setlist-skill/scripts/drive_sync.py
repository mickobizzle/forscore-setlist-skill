#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path

from forscore_sync_common import (
    build_local_index,
    ensure_dirs,
    find_best_local_match,
    is_supported_score,
    load_config,
    parse_dated_folder,
)


def run_json(cmd):
    result = subprocess.run(cmd + ["--json", "--no-input"], text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def run_plain(cmd):
    return subprocess.run(cmd, text=True, capture_output=True, check=True)


def walk_drive_files(folder_id, folder_name, relative_prefix=""):
    files = run_json(["gog", "drive", "ls", "--parent", folder_id, "--max", "500"]).get("files", [])
    nested = []
    current_prefix = f"{relative_prefix}/{folder_name}" if relative_prefix else folder_name
    for entry in files:
        if (entry.get("mimeType") or "").lower() == "application/vnd.google-apps.folder":
            nested.extend(walk_drive_files(entry["id"], entry["name"], current_prefix))
            continue
        nested.append(
            {
                "id": entry["id"],
                "name": entry["name"],
                "mimeType": entry.get("mimeType", ""),
                "modifiedTime": entry.get("modifiedTime"),
                "relative_path": f"{current_prefix}/{entry['name']}",
                "is_supported_score": is_supported_score(entry["name"]),
            }
        )
    nested.sort(key=lambda item: item["relative_path"].lower())
    return nested


def list_target_folders(root_id):
    folders = run_json(["gog", "drive", "ls", "--parent", root_id, "--max", "500"]).get("files", [])
    today = date.today()
    choices = []
    for folder in folders:
        folder_date = parse_dated_folder(folder.get("name", ""))
        if not folder_date or folder_date < today:
            continue
        choices.append((folder_date, folder["name"], folder["id"]))
    return sorted(choices)


def load_previous_state(state_path):
    if not state_path.exists():
        return {}
    return json.loads(state_path.read_text(encoding="utf-8"))


def download_file(file_id, name, tmp_dir):
    destination = tmp_dir / name
    if destination.exists():
        destination.unlink()
    run_plain(["gog", "drive", "download", file_id, "--output", str(destination), "--no-input"])
    return destination


def import_into_forscore(source_path, local_root):
    destination = local_root / source_path.name
    if destination.exists():
        return destination
    shutil.copy2(source_path, destination)
    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    config = load_config(args.config)
    output_dir, tmp_dir = ensure_dirs(config)
    report_path = output_dir / "drive_sync_report.md"
    inventory_path = output_dir / "drive_sync_inventory.json"
    state_path = output_dir / "drive_sync_state.json"
    local_root = Path(config["local"]["forscore_documents"])
    folders = list_target_folders(config["remote"]["root_id"])
    previous = load_previous_state(state_path)
    previous_ids = {entry["id"] for entry in previous.get("folders", []) if isinstance(entry, dict) and entry.get("id")}
    folder_snapshot = [{"id": folder_id, "name": name, "date": folder_date.isoformat()} for folder_date, name, folder_id in folders]
    new_folders = [entry for entry in folder_snapshot if entry["id"] not in previous_ids]
    local_records = build_local_index(local_root)

    report_lines = [
        "# Drive sync report",
        "",
        f"Run: {datetime.now().isoformat(timespec='seconds')}",
        f"Scope start: {date.today().isoformat()}",
        "",
    ]
    if new_folders:
        report_lines.append("## Newly seen folders")
        for entry in new_folders:
            report_lines.append(f"- {entry['date']} — `{entry['name']}`")
        report_lines.append("")

    inventory = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "scope_start": date.today().isoformat(),
        "folders_considered": folder_snapshot,
        "new_folders": new_folders,
        "remote_files": [],
    }

    imported = []
    for folder_date, folder_name, folder_id in folders:
        files = walk_drive_files(folder_id, folder_name)
        if not files:
            continue
        report_lines.append(f"## {folder_name}")
        report_lines.append(f"- Folder date: {folder_date.isoformat()}")
        summary = {"present_exact": 0, "present_renamed": 0, "ambiguous": 0, "imported": 0, "unsupported": 0}
        for entry in files:
            relative_path = entry["relative_path"]
            if not entry["is_supported_score"]:
                summary["unsupported"] += 1
                inventory["remote_files"].append({**entry, "status": "unsupported"})
                report_lines.append(f"- ⚪ unsupported: `{relative_path}`")
                continue
            match = find_best_local_match(entry["name"], local_records)
            if match and match["match_type"] == "exact":
                summary["present_exact"] += 1
                inventory["remote_files"].append({**entry, "status": "present_exact", "matched_local_name": match["candidate"]["name"]})
                report_lines.append(f"- ✅ present exact: `{relative_path}`")
                continue
            if match and match["match_type"] == "renamed":
                summary["present_renamed"] += 1
                inventory["remote_files"].append({**entry, "status": "present_renamed", "matched_local_name": match["candidate"]["name"], "match_score": match["score"]})
                report_lines.append(f"- ✅ present renamed: `{relative_path}` -> `{match['candidate']['name']}`")
                continue
            if match and match["match_type"] == "ambiguous":
                summary["ambiguous"] += 1
                inventory["remote_files"].append({**entry, "status": "ambiguous", "matched_local_name": match["candidate"]["name"], "match_score": match["score"]})
                report_lines.append(f"- ⚠️ ambiguous: `{relative_path}` -> `{match['candidate']['name']}`")
                continue
            downloaded = download_file(entry["id"], entry["name"], tmp_dir)
            imported_path = import_into_forscore(downloaded, local_root)
            local_records = build_local_index(local_root)
            imported.append(str(imported_path))
            summary["imported"] += 1
            inventory["remote_files"].append({**entry, "status": "imported", "imported_local_path": str(imported_path)})
            report_lines.append(f"- ⬇️ imported: `{relative_path}`")
        report_lines.append(
            "- Summary: "
            f"present_exact={summary['present_exact']}, "
            f"present_renamed={summary['present_renamed']}, "
            f"ambiguous={summary['ambiguous']}, "
            f"imported={summary['imported']}, "
            f"unsupported={summary['unsupported']}, "
            f"total={len(files)}"
        )
        report_lines.append("")

    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    inventory_path.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    state_path.write_text(json.dumps({"updated_at": datetime.now().isoformat(timespec="seconds"), "folders": folder_snapshot}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report_path": str(report_path), "inventory_path": str(inventory_path), "imported": imported}, indent=2))


if __name__ == "__main__":
    main()
