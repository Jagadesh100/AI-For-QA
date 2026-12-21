"""Atomic file writes into output/ and .tmp/."""
import json
import os
from pathlib import Path

from tools.jira_client import validate_key

ROOT = Path(__file__).resolve().parent.parent


def _atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
    return path


def write_plan(key, markdown, output_dir="output", root=ROOT):
    key = validate_key(key)
    return _atomic_write(Path(root) / output_dir / f"{key}-test-plan.md", markdown)


def write_tmp(name, data, tmp_dir=".tmp", root=ROOT):
    text = data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False)
    return _atomic_write(Path(root) / tmp_dir / name, text)


def list_plans(output_dir="output", root=ROOT):
    folder = Path(root) / output_dir
    if not folder.exists():
        return []
    files = sorted(folder.glob("*-test-plan.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"key": f.name[: -len("-test-plan.md")], "file": f.name, "modified": int(f.stat().st_mtime), "size": f.stat().st_size}
            for f in files]


def read_plan(key, output_dir="output", root=ROOT):
    key = validate_key(key)
    path = Path(root) / output_dir / f"{key}-test-plan.md"
    return path.read_text(encoding="utf-8") if path.exists() else None
