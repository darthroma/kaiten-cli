"""Read the text of one explicitly referenced knowledge-base document."""

import json
import re
from urllib.parse import urlsplit

from .client import UID
from .policy import KaitenError


def document_uid(reference, tenant):
    if re.fullmatch(UID, reference.lower()):
        return reference.lower()
    try:
        url = urlsplit(reference)
    except ValueError:
        url = None
    if url and url.netloc:
        if url.scheme != "https" or url.netloc.lower() != tenant:
            raise KaitenError("forbidden", "Use an HTTPS document URL on the configured tenant.")
        match = re.fullmatch(rf"/documents/d/({UID})/?", url.path, re.IGNORECASE | re.ASCII)
        if match:
            return match[1].lower()
    raise KaitenError("document_invalid", "Use a document UUID or an HTTPS link ending in /documents/d/UUID.")


def _web_link(value, *, media=False):
    if not isinstance(value, str):
        return ""
    try:
        url = urlsplit(value)
        if url.scheme in {"http", "https"} and url.hostname and url.username is None:
            if not media or not url.query:
                return value
    except ValueError:
        pass
    return ""


def _node_text(node):
    if not isinstance(node, dict) or not isinstance(node.get("type"), str):
        raise ValueError
    kind = node["type"]
    attrs = node.get("attrs", {})
    children = node.get("content", [])
    if not isinstance(attrs, dict) or not isinstance(children, list):
        raise ValueError

    if kind == "text":
        text = node.get("text")
        if not isinstance(text, str):
            raise ValueError
        for mark in node.get("marks", []):
            if mark.get("type") == "link":
                href = _web_link(mark.get("attrs", {}).get("href"))
                if href and href != text:
                    return f"{text} ({href})"
        return text
    if kind == "hard_break":
        return "\n"
    if kind == "image":
        label = attrs.get("alt") or attrs.get("title") or "image"
        src = _web_link(attrs.get("src"), media=True)
        return f"[{label}] ({src})" if src else f"[{label}]"

    parts = [_node_text(child) for child in children]
    if kind == "ordered_list":
        start = attrs.get("order", 1)
        return "\n".join(f"{n}. {part}" for n, part in enumerate(parts, start=start))
    if kind == "bullet_list":
        return "\n".join(f"- {part}" for part in parts)
    if kind == "table_row":
        return " | ".join(part.replace("\n", " ") for part in parts)
    if kind in {"paragraph", "code_block", "heading"} or re.fullmatch(r"heading[1-6]", kind):
        return "".join(parts)
    if parts or kind == "doc":
        return "\n".join(parts)
    return f"[{kind}]"


def document_result(document, uid, tenant):
    if (not isinstance(document, dict) or document.get("uid") != uid
            or not isinstance(document.get("title"), str) or "data" not in document):
        raise KaitenError("bad_json", "Kaiten returned an invalid document or a different UUID.")
    body = document["data"]
    try:
        if isinstance(body, str):
            body = json.loads(body)
        if body is None and document["data"] is None:
            text = ""
        elif isinstance(body, dict) and body.get("type") == "doc":
            text = _node_text(body)
        else:
            raise ValueError
    except (ValueError, TypeError, AttributeError, RecursionError) as exc:
        raise KaitenError("bad_json", "Kaiten returned invalid document content.") from exc

    return {"uid": uid, "title": document["title"], "url": f"https://{tenant}/documents/d/{uid}", "text": text}


def terminal_text(result):
    text = result["title"] + "\n"
    if result["text"]:
        text += "\n" + result["text"] + "\n"
    # Preserve newlines and tabs while keeping remote control characters off the terminal.
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", text)
