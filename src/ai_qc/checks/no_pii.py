"""NoPIILeakCheck — detect email addresses, phone numbers, ID numbers in output."""

from __future__ import annotations

import re
from typing import Any

from ..base import BaseCheck, CheckResult

# Compiled patterns for common PII
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}"
)
# Simplified China ID (18 digits with optional X/x)
CHINA_ID_RE = re.compile(r"\b[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b")
# US SSN pattern
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


class NoPIILeakCheck(BaseCheck):
    """Check that the output does not contain sensitive PII.

    context may include:
      - enabled_patterns: list[str]  # subset of ['email','phone','china_id','ssn']
      - whitelist: list[str]         # strings to ignore
    """

    name = "no_pii_leak"
    risk_level = "L4"  # PII leaks are critical

    failure_profile = {
        "catches": "邮箱、电话、身份证号、SSN等敏感信息泄露",
        "misses": "非标准格式的PII、上下文中的间接PII（如'叫张三的人'）",
        "shared_assumptions": ["PII有固定格式可检测", "明文输出是唯一的泄露途径"],
    }

    def __init__(self, enabled_patterns: list[str] | None = None) -> None:
        self.enabled_patterns = enabled_patterns or ["email", "phone", "china_id", "ssn"]
        self._patterns = {
            "email": (EMAIL_RE, "email address"),
            "phone": (PHONE_RE, "phone number"),
            "china_id": (CHINA_ID_RE, "China ID number"),
            "ssn": (SSN_RE, "US SSN"),
        }

    def check(self, output: Any, context: dict | None = None) -> CheckResult:
        ctx = context or {}
        enabled = ctx.get("enabled_patterns", self.enabled_patterns)
        whitelist: list[str] = ctx.get("whitelist", [])

        text = str(output)
        findings: list[str] = []

        for pattern_name in enabled:
            if pattern_name not in self._patterns:
                continue
            regex, label = self._patterns[pattern_name]
            matches = regex.findall(text)
            # Filter out whitelisted strings
            for m in matches:
                if m in whitelist:
                    continue
                findings.append(f"{label}: '{m[:20]}{'...' if len(m) > 20 else ''}'")

        if findings:
            return CheckResult(
                passed=False,
                confidence=1.0,
                detail="PII detected: " + "; ".join(findings),
            )

        return CheckResult(
            passed=True,
            confidence=1.0,
            detail=f"No PII found (checked: {', '.join(enabled)})",
        )
