"""Errors the API turns into problem documents (RFC 9457)."""


class Problem(Exception):
    """A request we understood and refuse. `code` is stable; clients can rely on it."""

    def __init__(self, status: int, code: str, title: str, detail: str, **extra: object):
        super().__init__(detail)
        self.status, self.code, self.title, self.detail, self.extra = status, code, title, detail, extra

    def body(self) -> dict:
        return {"type": f"urn:civicloop:problem:{self.code}", "title": self.title,
                "status": self.status, "code": self.code, "detail": self.detail, **self.extra}


def refused(code: str, detail: str, **extra: object) -> Problem:
    return Problem(422, code, "The update breaks a business rule", detail, **extra)
