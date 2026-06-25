from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AutoVidError(Exception):
    stage: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    fatal: bool = True

    def __str__(self) -> str:
        return f"{self.stage}: {self.message}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": self.stage,
            "message": self.message,
            "details": self.details,
            "fatal": self.fatal,
        }
