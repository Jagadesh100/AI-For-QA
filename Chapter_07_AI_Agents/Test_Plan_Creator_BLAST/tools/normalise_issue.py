"""Raw Jira issue JSON -> NormalisedIssue (schema 2.1 in LLM.md)."""
import re
from datetime import datetime, timezone

from tools.adf_to_text import adf_to_text

_AC_HEADER = re.compile(r"^\s*(?:#{1,6}\s*)?(?:\*\*)?acceptance criteria(?:\*\*)?\s*:?\s*(.*)$", re.I)
_LIST_ITEM = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+(.*)$")


def extract_acceptance_criteria(text):
    """Collect list items / lines after an 'Acceptance Criteria' line until the next heading."""
    items = []
    capturing = False
    for line in (text or "").splitlines():
        header = _AC_HEADER.match(line)
        if header and not capturing:
            capturing = True
            rest = header.group(1).strip()
            if rest:
                items.append(rest)
            continue
        if not capturing:
            continue
        if line.lstrip().startswith("#"):
            break
        if not line.strip():
            continue
        match = _LIST_ITEM.match(line)
        items.append((match.group(1) if match else line).strip())
    return items


def _field_to_items(value):
    text = adf_to_text(value) if not isinstance(value, list) else "\n".join(str(v) for v in value)
    items = []
    for line in text.splitlines():
        if not line.strip():
            continue
        match = _LIST_ITEM.match(line)
        items.append((match.group(1) if match else line).strip())
    return items


def _name(obj):
    return (obj or {}).get("name") if isinstance(obj, dict) else None


def normalise_issue(raw, base_url, ac_field="description", max_comments=30, now=None):
    fields = raw.get("fields") or {}
    key = raw.get("key", "")
    description_text = adf_to_text(fields.get("description"))

    if ac_field and ac_field != "description":
        acceptance = _field_to_items(fields.get(ac_field))
    else:
        acceptance = extract_acceptance_criteria(description_text)

    parent = fields.get("parent")
    links = []
    for link in fields.get("issuelinks") or []:
        for direction, side in (("outward", "outwardIssue"), ("inward", "inwardIssue")):
            other = link.get(side)
            if other:
                links.append({
                    "type": (link.get("type") or {}).get(direction) or (link.get("type") or {}).get("name", ""),
                    "direction": direction,
                    "key": other.get("key", ""),
                    "summary": (other.get("fields") or {}).get("summary", ""),
                })

    comments = []
    for c in ((fields.get("comment") or {}).get("comments") or [])[-max_comments:]:
        comments.append({
            "author": (c.get("author") or {}).get("displayName", "unknown"),
            "created": c.get("created", ""),
            "text": adf_to_text(c.get("body")),
        })

    gaps = []
    if not description_text:
        gaps.append("description is empty")
    if not acceptance:
        gaps.append("no acceptance criteria found")
    if not fields.get("priority"):
        gaps.append("priority not set")

    return {
        "key": key,
        "url": f"{base_url.rstrip('/')}/browse/{key}" if base_url else "",
        "issue_type": _name(fields.get("issuetype")) or "",
        "summary": fields.get("summary") or "",
        "status": _name(fields.get("status")) or "",
        "priority": _name(fields.get("priority")),
        "description_text": description_text,
        "acceptance_criteria": acceptance,
        "labels": fields.get("labels") or [],
        "components": [c.get("name", "") for c in fields.get("components") or []],
        "fix_versions": [v.get("name", "") for v in fields.get("fixVersions") or []],
        "parent": {"key": parent.get("key", ""), "summary": (parent.get("fields") or {}).get("summary", "")} if parent else None,
        "subtasks": [{"key": s.get("key", ""), "summary": (s.get("fields") or {}).get("summary", "")}
                     for s in fields.get("subtasks") or []],
        "links": links,
        "comments": comments,
        "attachments": [{"filename": a.get("filename", ""), "mime_type": a.get("mimeType", ""), "size": a.get("size", 0)}
                        for a in fields.get("attachment") or []],
        "fetched_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        "source_gaps": gaps,
    }
