#!/usr/bin/env python3
import argparse
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from forscore_sync_common import ensure_dirs, load_config

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: pip install pyyaml") from exc


def backup_bundle(db_path, output_dir, setlist_pk):
    backup_dir = output_dir / f"{datetime.now().date().isoformat()}-pre-reorder-{setlist_pk}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        path = Path(str(db_path) + suffix)
        if path.exists():
            shutil.copy2(path, backup_dir / path.name)
    return backup_dir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--setlist-title", required=True)
    parser.add_argument("--order", required=True)
    args = parser.parse_args()

    config = load_config(args.config)
    output_dir, _ = ensure_dirs(config)
    db_path = Path(config["local"]["forscore_database"])
    order = yaml.safe_load(Path(args.order).read_text(encoding="utf-8"))
    ordered_paths = [item["path"] for item in order.get("items", [])]
    if not ordered_paths:
        raise SystemExit("Order YAML contains no items")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    setlist = cur.execute("select Z_PK from ZSETLIST where ZTITLE=? order by Z_PK desc limit 1", (args.setlist_title,)).fetchone()
    if not setlist:
        raise SystemExit(f"Setlist not found: {args.setlist_title}")
    setlist_pk = setlist["Z_PK"]
    rows = cur.execute(
        """
        select c.Z_PK as link_pk, i.ZPATH
        from ZCYLON c
        join ZITEM i on i.Z_PK=c.ZITEM
        where c.ZSETLIST=?
        """,
        (setlist_pk,),
    ).fetchall()
    row_by_path = {row["ZPATH"]: row["link_pk"] for row in rows}
    missing = [path for path in ordered_paths if path not in row_by_path]
    if missing:
        raise SystemExit(f"Paths not found in imported setlist: {missing}")

    backup_dir = backup_bundle(db_path, output_dir, setlist_pk)
    cur.execute("BEGIN")
    for index, path in enumerate(ordered_paths, start=1):
        cur.execute("update ZCYLON set ZSHUFFLE=? where Z_PK=?", (index * 1000, row_by_path[path]))
    conn.commit()
    conn.close()
    print(f"Reordered setlist '{args.setlist_title}' with backup at {backup_dir}")


if __name__ == "__main__":
    main()
