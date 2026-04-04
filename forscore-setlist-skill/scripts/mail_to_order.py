#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: pip install pyyaml") from exc


def fetch_message(sender, subject):
    script = f'''
tell application "Mail"
  set msgs to (every message of inbox whose sender contains "{sender}" and subject contains "{subject}")
  if (count of msgs) is 0 then error "No matching message found"
  set theMsg to item 1 of msgs
  return (id of theMsg as text) & linefeed & (subject of theMsg) & linefeed & (content of theMsg)
end tell
'''
    result = subprocess.run(["osascript", "-"], input=script, text=True, capture_output=True, check=True)
    parts = result.stdout.splitlines()
    return {"mail_id": parts[0], "subject": parts[1], "content": "\n".join(parts[2:])}


def parse_items(content):
    items = []
    in_block = False
    for raw in content.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("wednesday rehearsal"):
            in_block = True
            continue
        if not in_block:
            continue
        if line.lower().startswith("maundy thursday") and items:
            break
        if re.search(r"\b\d{1,2}:\d{2}\b", line):
            continue
        if line.lower().startswith("if there"):
            continue
        if line.lower().startswith("up to the loft"):
            continue
        if line.lower().startswith("hello friends") or line.lower().startswith("much love"):
            continue
        items.append({"title": re.sub(r"\s*\([^)]*\)", "", line).replace("[white book]", "").strip()})
    return items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sender", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    message = fetch_message(args.sender, args.subject)
    items = parse_items(message["content"])
    payload = {"title": message["subject"], "mail_id": message["mail_id"], "items": items}
    Path(args.output).write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(json.dumps({"mail_id": message["mail_id"], "subject": message["subject"], "output": args.output, "item_count": len(items)}, indent=2))


if __name__ == "__main__":
    main()
