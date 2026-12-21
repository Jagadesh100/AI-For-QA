"""Raw Jira issue JSON -> NormalisedStory. Reporter/assignee/comment authors are deliberately dropped."""
import re
from datetime import datetime, timezone

from tools.adf_to_text import adf_to_text

_AC_HEADER = re.compile(r"^\s*(?:#{1,6}\s*)?(?:\*\*)?acceptance criteria(?:\*\*)?\s*:?\s*(.*)$", re.I)
_LIST_ITEM = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+(.*)$")


def extract_acceptance_criteria(text):
    items, capturing = [], False
    for line in (text or "").splitlines():
        header = _AC_HEADER.match(line)
        if header and not capturing:
            capturing = True
            if header.group(1).strip():
                items.append(header.group(1).strip())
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
    text = "\n".join(str(v) for v in value) if isinstance(value, list) else adf_to_text(value)
    items = []
    for line in text.splitlines():
        if line.strip():
            match = _LIST_ITEM.match(line)
            items.append((match.group(1) if match else line).strip())
    return items


def _name(obj):
    return obj.get("name") if isinstance(obj, dict) else None


def normalise_story(raw, base_url, ac_field="description", max_comments=30, now=None):
    fields = raw.get("fields") or {}
    key = raw.get("key", "")
    description_text = adf_to_text(fields.get("description"))
    if ac_field and ac_field != "description":
        acceptance = _field_to_items(fields.get(ac_field))
    else:
        acceptance = extract_acceptance_criteria(description_text)

    links = []
    for link in fields.get("issuelinks") or []:
        for direction, side in (("outward", "outwardIssue"), ("inward", "inwardIssue")):
            other = link.get(side)
            if other:
                ltype = link.get("type") or {}
                links.append({"type": ltype.get(direction) or ltype.get("name", ""), "key": other.get("key", ""),
                              "summary": (other.get("fields") or {}).get("summary", "")})

    comments = []
    for i, c in enumerate(((fields.get("comment") or {}).get("comments") or [])[-max_comments:], 1):
        comments.append({"label": f"comment {i}", "text": adf_to_text(c.get("body"))})

    gaps = []
    if not description_text:
        gaps.append("description is empty")
    if not acceptance:
        gaps.append("no acceptance criteria found")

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
        "links": links,
        "comments": comments,
        "attachments": [{"filename": a.get("filename", "")} for a in fields.get("attachment") or []],
        "fetched_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        "source_gaps": gaps,
    }
