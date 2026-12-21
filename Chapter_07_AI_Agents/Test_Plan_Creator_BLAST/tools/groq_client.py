"""Groq (OpenAI-compatible) client."""
import json
import re
import time

import requests

BASE = "https://api.groq.com/openai/v1"
TIMEOUT = 120
HEADERS_EXTRA = {"User-Agent": "test-plan-creator/1.0"}


class LLMError(Exception):
    def __init__(self, kind, message, status=None):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.status = status


def _headers(cfg):
    if not cfg.get("GROQ_API_KEY"):
        raise LLMError("not_configured", "Missing Groq API key. Add it in Settings.")
    return {"Authorization": f"Bearer {cfg['GROQ_API_KEY']}", **HEADERS_EXTRA}


def test_connection(cfg):
    try:
        resp = requests.get(f"{BASE}/models", headers=_headers(cfg), timeout=30)
    except LLMError as err:
        return {"ok": False, "kind": err.kind, "message": err.message}
    except requests.exceptions.RequestException as exc:
        return {"ok": False, "kind": "network", "message": f"Could not reach Groq: {type(exc).__name__}"}
    if resp.status_code == 401:
        return {"ok": False, "kind": "auth", "message": "Groq rejected the API key (401)."}
    if resp.status_code != 200:
        return {"ok": False, "kind": "http", "message": f"Groq returned HTTP {resp.status_code}."}
    try:
        ids = [m.get("id") for m in resp.json().get("data", [])]
    except ValueError:
        return {"ok": False, "kind": "bad_response", "message": "Groq returned a non-JSON response."}
    model = cfg.get("GROQ_MODEL")
    if model not in ids:
        return {"ok": False, "kind": "model", "message": f"Key is valid, but model '{model}' is not available to this key."}
    return {"ok": True, "message": f"Connected to Groq. Model '{model}' is available."}


def _extract_json(text):
    text = (text or "").strip()
    if not text:
        raise LLMError("empty", "The model returned an empty answer.")
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.S)
    if fenced:
        text = fenced.group(1)
    try:
        data = json.loads(text)
    except ValueError:
        raise LLMError("bad_json", "The model did not return valid JSON (it may have been cut off).") from None
    if not isinstance(data, dict):
        raise LLMError("bad_json", "The model returned JSON that is not an object.")
    return data


def chat_json(cfg, messages, temperature=0, max_tokens=8192):
    headers = {**_headers(cfg), "Content-Type": "application/json"}
    payload = {
        "model": cfg.get("GROQ_MODEL"),
        "messages": messages,
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    rate_waited = False
    format_dropped = False
    while True:
        try:
            resp = requests.post(f"{BASE}/chat/completions", headers=headers, json=payload, timeout=TIMEOUT)
        except requests.exceptions.RequestException as exc:
            raise LLMError("network", f"Could not reach Groq: {type(exc).__name__}") from None
        if resp.status_code == 200:
            break
        if resp.status_code == 401:
            raise LLMError("auth", "Groq rejected the API key (401).", 401)
        if resp.status_code == 429 and not rate_waited:
            rate_waited = True
            time.sleep(min(int(float(resp.headers.get("retry-after", 5))), 30))
            continue
        if resp.status_code == 400 and not format_dropped:
            format_dropped = True
            payload.pop("response_format", None)
            continue
        detail = ""
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except ValueError:
            pass
        raise LLMError("http", f"Groq returned HTTP {resp.status_code}. {detail}".strip(), resp.status_code)
    body = resp.json()
    content = (body.get("choices") or [{}])[0].get("message", {}).get("content")
    return _extract_json(content), body.get("usage", {})
