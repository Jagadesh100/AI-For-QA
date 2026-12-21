"""Convert Atlassian Document Format (ADF) JSON to structured plain text."""
import re


def _inline(node):
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return ""
    kind = node.get("type")
    attrs = node.get("attrs") or {}
    if kind == "text":
        return node.get("text", "")
    if kind == "hardBreak":
        return "\n"
    if kind == "mention":
        return attrs.get("text") or "@user"
    if kind == "emoji":
        return attrs.get("text") or attrs.get("shortName", "")
    if kind in ("inlineCard", "blockCard", "embedCard"):
        return attrs.get("url", "")
    if kind == "status":
        return f"[{attrs.get('text', '')}]"
    if kind in ("media", "mediaInline"):
        return f"[attachment: {attrs.get('alt') or attrs.get('id', 'file')}]"
    return "".join(_inline(c) for c in node.get("content") or [])


def _children_blocks(node, depth):
    lines = []
    blocks = [_block(c, depth) for c in node.get("content") or []]
    for block in blocks:
        if not block:
            continue
        if lines:
            lines.append("")
        lines.extend(block)
    return lines


def _list(node, depth):
    ordered = node.get("type") == "orderedList"
    start = (node.get("attrs") or {}).get("order", 1)
    lines = []
    for i, item in enumerate(node.get("content") or []):
        item_lines = []
        for child in item.get("content") or []:
            item_lines.extend(_block(child, depth + 1))
        if not item_lines:
            continue
        marker = f"{start + i}. " if ordered else "- "
        lines.append(marker + item_lines[0])
        lines.extend("  " + ln if ln else ln for ln in item_lines[1:])
    return lines


def _block(node, depth=0):
    if isinstance(node, str):
        return [node] if node.strip() else []
    if not isinstance(node, dict):
        return []
    kind = node.get("type")
    if kind == "paragraph":
        text = _inline(node).strip()
        return text.split("\n") if text else []
    if kind == "heading":
        level = (node.get("attrs") or {}).get("level", 1)
        text = _inline(node).strip()
        return ["#" * level + " " + text] if text else []
    if kind in ("bulletList", "orderedList"):
        return _list(node, depth)
    if kind == "codeBlock":
        return ["```", *_inline(node).split("\n"), "```"]
    if kind == "blockquote":
        return ["> " + ln if ln else ">" for ln in _children_blocks(node, depth)]
    if kind == "rule":
        return ["---"]
    if kind == "table":
        rows = []
        for row in node.get("content") or []:
            cells = [" ".join(_children_blocks(cell, depth)).strip() for cell in row.get("content") or []]
            rows.append(" | ".join(cells))
        return rows
    if kind in ("media", "mediaInline"):
        return [_inline(node)]
    if node.get("content"):
        return _children_blocks(node, depth)
    text = _inline(node).strip()
    return [text] if text else []


def adf_to_text(node):
    """ADF dict (or plain string / None) to text. Never raises on unknown nodes."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node.strip()
    text = "\n".join(_block(node))
    return re.sub(r"\n{3,}", "\n\n", text).strip()
