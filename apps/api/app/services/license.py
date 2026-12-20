"""Listen-line license gate (CAP-LEGAL-LISTEN)."""

from __future__ import annotations

ALLOWED_SOURCES = frozenset({"generated", "imported"})


class LicenseError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def assert_ack_rights(ack: bool) -> None:
    if not ack:
        raise LicenseError("LEGAL_IMPORT_UNACKED", "请确认有权使用后再导入")


def assert_source_allowed(source: str) -> None:
    s = (source or "").strip().lower()
    if s.startswith("partner:"):
        # Wave8: partner:* allowed only after capability gate (caller responsibility)
        return
    if s.startswith("scraped"):
        raise LicenseError("LEGAL_SOURCE_DENIED", "禁止未授权爬取来源")
    if s not in ALLOWED_SOURCES:
        raise LicenseError("LEGAL_SOURCE_DENIED", f"不允许的来源: {source}")
