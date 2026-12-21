"""Atomic file writes into output/ and .tmp/. Only called on explicit user action (output/)."""
import json
import os
import re
from pathlib import Path

from tools.jira_client import validate_key

ROOT = Path(__file__).resolve().parent.parent
FILE_RE = re.compile(r"^[A-Z][A-Z0-9_]+-\d+_Test_Cases(?:_(?:simple|full)\.md|\.xlsx)$")


def _atomic_write(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    if isinstance(content, bytes):
        tmp.write_bytes(content)
    else:
        tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)
    return path


def write_tmp(name, data, tmp_dir=".tmp", root=ROOT):
    text = data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False)
    return _atomic_write(Path(root) / tmp_dir / name, text)


def read_tmp_json(name, tmp_dir=".tmp", root=ROOT):
    path = Path(root) / tmp_dir / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def write_output(key, template, markdown, output_dir="output", root=ROOT):
    key = validate_key(key)
    if template not in ("simple", "full"):
        raise ValueError("template must be 'simple' or 'full'")
    return _atomic_write(Path(root) / output_dir / f"{key}_Test_Cases_{template}.md", markdown)


def write_excel(key, workbook, output_dir="output", root=ROOT):
    key = validate_key(key)
    return _atomic_write(Path(root) / output_dir / f"{key}_Test_Cases.xlsx", workbook)


def safe_output_path(name, output_dir="output", root=ROOT):
    """Return the path for a downloadable file, or None if the name is not one we create."""
    if not FILE_RE.match(name or ""):
        return None
    path = Path(root) / output_dir / name
    return path if path.exists() else None
