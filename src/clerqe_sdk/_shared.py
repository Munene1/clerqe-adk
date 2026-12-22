import json
import math
import os
import random
import re
from urllib.parse import urlsplit

from .errors import ProtocolError

VERSION = "0.1.0"
RETRY_STATUSES = {429, 502, 503, 504}


def configuration(base_url, api_key, timeout, retries):
    base = base_url if base_url is not None else os.getenv("CLERQE_BASE_URL", "http://127.0.0.1:8080")
    key = api_key if api_key is not None else os.getenv("CLERQE_API_KEY", "")
    parsed = urlsplit(base)
    local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
    if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")
            or (not local and parsed.scheme != "https")):
        raise ValueError("Use an HTTPS API origin or a loopback URL")
    if not isinstance(key, str) or not key or any(ord(c) < 33 or ord(c) > 126 for c in key):
        raise ValueError("A valid Clerqe API key is required")
    if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0 or type(retries) is not int or not 0 <= retries <= 5:
        raise ValueError("Invalid timeout or retry count")
    return base.rstrip("/"), key


def agent_payload(name, instructions, config):
    if isinstance(name, dict):
        if instructions is not None or config:
            raise ValueError("Use a configuration object or name and instructions")
        return {"publish": True, **name}
    if not isinstance(name, str) or not isinstance(instructions, str):
        raise ValueError("Name and instructions are required")
    return {"name": name, "instructions": instructions, "publish": True, **config}


def segment(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise ValueError("Invalid resource ID")
    return value


def validate_path(path):
    if (not isinstance(path, str) or not path.startswith("/") or path.startswith("//")
            or any(c in path for c in ("\\", "\r", "\n", "#", "?"))
            or any(p in (".", "..") for p in path.split("/")) or "%" in path):
        raise ValueError("Use an absolute API path and separate query parameters")


def headers(key, actor=None, idempotency_key=None):
    if not isinstance(key, str) or not key or any(ord(c) < 33 or ord(c) > 126 for c in key):
        raise ValueError("A valid Clerqe API key is required")
    result = {"Authorization": "Bearer " + key, "User-Agent": "clerqe-adk/" + VERSION,
              "X-Clerqe-SDK": "clerqe-adk/" + VERSION}
    for name, value in (("X-Clerqe-Actor", actor), ("Idempotency-Key", idempotency_key)):
        if value is not None:
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,8192}", value):
                raise ValueError("Invalid request header")
            result[name] = value
    return result


def delay(attempt):
    return random.uniform(0, min(2.0, 0.2 * 2 ** attempt))


class SSEParser:
    def __init__(self):
        self.data = []
        self.size = 0

    def line(self, line):
        if not line:
            if not self.data:
                return None
            raw = "\n".join(self.data)
            self.data, self.size = [], 0
            try:
                value = json.loads(raw)
            except ValueError:
                raise ProtocolError("Invalid SSE JSON") from None
            if not isinstance(value, dict):
                raise ProtocolError("Invalid SSE event")
            return value
        if line.startswith("data:"):
            value = line[5:].removeprefix(" ")
            self.size += len(value)
            if self.size > 1048576:
                raise ProtocolError("SSE event exceeds limit")
            self.data.append(value)
        return None
