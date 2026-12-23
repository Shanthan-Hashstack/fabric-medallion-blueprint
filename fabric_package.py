#!/usr/bin/env python3
"""Convert generated .py notebooks into Fabric Git-syncable notebook items."""
from __future__ import annotations
import argparse, json, uuid
from pathlib import Path

_NS = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
_PLATFORM_SCHEMA = ("https://developer.microsoft.com/json-schemas/fabric/"
                    "gitIntegration/platformProperties/2.0.0/schema.json")
_MARK = "*" * 20

def _platform(display_name: str) -> str:
    return json.dumps({
        "$schema": _PLATFORM_SCHEMA,
        "metadata": {"type": "Notebook", "displayName": display_name},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(_NS, display_name))},
    }, indent=2)

def _meta_block(obj: dict) -> list[str]:
    out = []
    for line in json.dumps(obj, indent=2).splitlines():
        out.append(f"# META {line}" if line else "# META")
    return out

def _notebook_content(code, lh_name, lh_id, ws_id) -> str:
    deps = {"lakehouse": {"default_lakehouse": lh_id,
                          "default_lakehouse_name": lh_name,
                          "default_lakehouse_workspace_id": ws_id}} if (lh_id and ws_id) else {}
    header = {"kernel_info": {"name": "synapse_pyspark"}, "dependencies": deps}
    cell_meta = {"language": "python", "language_group": "synapse_pyspark"}
    lines = ["# Fabric notebook source", "", f"# METADATA {_MARK}", ""]
    lines += _meta_block(header)
    lines += ["", f"# CELL {_MARK}", ""]
    lines += code.rstrip("\n").splitlines()
    lines += ["", f"# METADATA {_MARK}", ""]
    lines += _meta_block(cell_meta)
    lines.append("")
    return "\n".join(lines) + "\n"

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="output")
    ap.add_argument("--out", default="fabric-workspace")
    ap.add_argument("--lakehouse-name", default="SalesLakehouse")
    ap.add_argument("--lakehouse-id", default=None)
    ap.add_argument("--workspace-id", default=None)
    args = ap.parse_args()
    src, out = Path(args.src), Path(args.out)
    if not src.exists():
        print(f"ERROR: source folder not found: {src}"); return 1
    py_files = sorted(p for p in src.rglob("*.py"))
    if not py_files:
        print(f"ERROR: no .py notebooks under {src}"); return 1
    out.mkdir(parents=True, exist_ok=True)
    bound = bool(args.lakehouse_id and args.workspace_id)
    seen = set()
    for py in py_files:
        name = py.stem
        if name in seen:
            print(f"WARNING: duplicate '{name}', skipping {py}"); continue
        seen.add(name)
        item = out / f"{name}.Notebook"; item.mkdir(parents=True, exist_ok=True)
        (item / ".platform").write_text(_platform(name), encoding="utf-8")
        (item / "notebook-content.py").write_text(
            _notebook_content(py.read_text(encoding="utf-8"),
                              args.lakehouse_name, args.lakehouse_id, args.workspace_id),
            encoding="utf-8")
    print(f"Packaged {len(seen)} notebook item(s) into '{out}/' "
          f"(lakehouse binding: {'ON' if bound else 'OFF'})")
    for n in sorted(seen):
        print(f"  - {out}/{n}.Notebook/")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
