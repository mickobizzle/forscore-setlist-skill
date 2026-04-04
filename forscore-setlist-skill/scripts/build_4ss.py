#!/usr/bin/env python3
import argparse
import json
from datetime import date
from pathlib import Path

from forscore_sync_common import ensure_dirs, load_config

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: pip install pyyaml") from exc


def xml_escape(text):
    return (
        text.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--order", required=True, help="Path to YAML order file")
    args = parser.parse_args()

    config = load_config(args.config)
    output_dir, _ = ensure_dirs(config)
    payload = yaml.safe_load(Path(args.order).read_text(encoding="utf-8"))
    title = payload.get("title") or f"forScore Setlist {date.today().isoformat()}"
    items = payload.get("items") or []
    if not items:
        raise SystemExit("Order YAML contains no items")

    lines = ['<?xml version="1.0" encoding="UTF-8" ?>', f'<forScore kind="setlist" version="1.0" title="{xml_escape(title)}">']
    for item in items:
        lines.append(f'  <score path="{xml_escape(item["path"])}" title="{xml_escape(item.get("title") or item["path"])}" />')
    lines.append("</forScore>")
    out_path = output_dir / f"{title.lower().replace(' ', '_')}.4ss"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"setlist_title": title, "item_count": len(items), "path": str(out_path)}, indent=2))


if __name__ == "__main__":
    main()
