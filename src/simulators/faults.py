"""Failures on demand. Each fault ends after a number of calls or a number of seconds."""

import threading
import time
from dataclasses import dataclass
from typing import Literal

Kind = Literal["down", "slow", "lose_reply", "reject_token", "busy", "rename_field"]


@dataclass
class Fault:
    system: str
    kind: Kind
    calls: int | None = None      # how many calls it affects
    until: float | None = None    # or when it ends
    match: str | None = None      # only calls whose body contains this text


class Faults:
    def __init__(self) -> None:
        self._active: list[Fault] = []
        self._lock = threading.Lock()

    def add(self, system: str, kind: Kind, calls: int | None = None, seconds: float | None = None,
            match: str | None = None) -> None:
        with self._lock:
            self._active.append(Fault(system, kind, calls, time.monotonic() + seconds if seconds else None, match))

    def hit(self, system: str, kind: Kind, body: str = "") -> bool:
        """True when this call must fail. Uses up one call of the fault."""
        with self._lock:
            now = time.monotonic()
            self._active = [f for f in self._active if (f.until is None or f.until > now) and f.calls != 0]
            for f in self._active:
                if f.system == system and f.kind == kind and (f.match is None or f.match in body):
                    if f.calls is not None:
                        f.calls -= 1
                    return True
        return False

    def clear(self) -> None:
        with self._lock:
            self._active.clear()
