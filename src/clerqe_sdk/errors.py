class ClerqeError(Exception):
    pass


class APIError(ClerqeError):
    def __init__(self, status: int, code: str):
        self.status = status
        self.code = code
        super().__init__(f"Clerqe API returned {status}: {code}")


class NetworkError(ClerqeError):
    def __init__(self):
        super().__init__("Clerqe network request failed")


class SDKTimeoutError(NetworkError):
    def __init__(self):
        ClerqeError.__init__(self, "Clerqe request timed out")


class ProtocolError(ClerqeError):
    pass


def error_code(value):
    allowed = {"unauthorized", "not_found", "conflict", "internal_error", "actor_forbidden",
               "integration_unavailable", "origin_forbidden", "quota_exceeded", "ownership_unavailable",
               "draining", "upstream_unavailable", "rate_limited", "invalid_request", "http_error"}
    return value if isinstance(value, str) and value in allowed else "http_error"
