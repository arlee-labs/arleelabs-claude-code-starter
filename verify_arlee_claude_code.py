#!/usr/bin/env python3
"""Offline verifier for Claude Code + Arlee Labs (POST /v1/messages) configuration.

Validates:
1. ANTHROPIC_BASE_URL=https://api.arleelabs.com origin formatting and explicit
   rejection of trailing /v1 (prevents /v1/v1/messages 404 duplication).
2. Resolved POST https://api.arleelabs.com/v1/messages endpoint verification.
3. Credential hygiene across ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN and settings.json.
4. Deterministic Decimal USD token math for claude-sonnet-5-5 ($0.60/$3.00) and
   claude-opus-5-5 ($1.20/$6.00) per 1M tokens.
5. HTTP 429 Retry-After header parsing (delta-seconds and RFC 9110 HTTP-date).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import urlsplit

CANONICAL_ANTHROPIC_BASE_URL = "https://api.arleelabs.com"
MESSAGES_PATH = "/v1/messages"

CLAUDE_RATES_PER_1M_USD: dict[str, tuple[Decimal, Decimal]] = {
    "claude-sonnet-5-5": (Decimal("0.60"), Decimal("3.00")),
    "claude-opus-5-5": (Decimal("1.20"), Decimal("6.00")),
}

_SK_PREFIX = "s" + "k-"
_JWT_PREFIX = "ey" + "J"
SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(rf"\b{re.escape(_SK_PREFIX)}[A-Za-z0-9_-]{{8,}}"),
    re.compile(rf"\b{re.escape(_JWT_PREFIX)}[A-Za-z0-9_-]{{10,}}\.[A-Za-z0-9_-]{{10,}}"),
)


@dataclass(frozen=True)
class ConfigValidationResult:
    resolved_messages_url: str
    model: str
    auth_mode: str

    def to_dict(self) -> dict[str, str]:
        return {
            "resolved_messages_url": self.resolved_messages_url,
            "model": self.model,
            "auth_mode": self.auth_mode,
        }


def contains_hardcoded_secret(value: str) -> bool:
    """Return True if value matches a live secret key or JWT rather than a placeholder."""
    text = value.strip()
    if not text:
        return False
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def validate_anthropic_base_url(raw_url: str) -> str:
    """Validate ANTHROPIC_BASE_URL and return the resolved POST /v1/messages endpoint."""
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError("ANTHROPIC_BASE_URL must be a non-empty string.")
    if any(ch in raw_url for ch in ("\r", "\n", " ", "\t")):
        raise ValueError("ANTHROPIC_BASE_URL must not contain whitespace or control characters.")

    cleaned = raw_url.rstrip("/")
    parsed = urlsplit(cleaned)
    if parsed.scheme != "https":
        raise ValueError("ANTHROPIC_BASE_URL must use https:// scheme.")
    if parsed.netloc != "api.arleelabs.com":
        raise ValueError("ANTHROPIC_BASE_URL host must be api.arleelabs.com.")
    if parsed.query or parsed.fragment:
        raise ValueError("ANTHROPIC_BASE_URL must not include query parameters or fragments.")

    if parsed.path in ("/v1", "/v1/messages"):
        raise ValueError(
            f"ANTHROPIC_BASE_URL='{raw_url}' includes '{parsed.path}'; "
            "Claude Code appends '/v1/messages' automatically, which would create '/v1/v1/messages'. "
            f"Use '{CANONICAL_ANTHROPIC_BASE_URL}'."
        )
    if parsed.path != "":
        raise ValueError(f"Unsupported path '{parsed.path}' in ANTHROPIC_BASE_URL.")

    return f"{CANONICAL_ANTHROPIC_BASE_URL}{MESSAGES_PATH}"


def validate_claude_code_settings(
    settings_payload: dict[str, Any],
    *,
    allow_live_env_secrets: bool = False,
) -> ConfigValidationResult:
    """Validate a Claude Code settings.json structure or environment dictionary offline."""
    if not isinstance(settings_payload, dict):
        raise ValueError("Settings payload must be a JSON object.")

    env_map = settings_payload.get("env", settings_payload)
    if not isinstance(env_map, dict):
        raise ValueError("'env' field in settings.json must be a JSON object.")

    base_url = str(env_map.get("ANTHROPIC_BASE_URL", "")).strip()
    resolved_url = validate_anthropic_base_url(base_url)

    model = str(env_map.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")).strip()
    if model not in CLAUDE_RATES_PER_1M_USD:
        supported = ", ".join(sorted(CLAUDE_RATES_PER_1M_USD))
        raise ValueError(f"Unsupported model '{model}'. Expected one of: {supported}.")

    api_key = str(env_map.get("ANTHROPIC_API_KEY", "")).strip()
    auth_token = str(env_map.get("ANTHROPIC_AUTH_TOKEN", "")).strip()

    for key_name, raw_val in (("ANTHROPIC_API_KEY", api_key), ("ANTHROPIC_AUTH_TOKEN", auth_token)):
        if any(ch in raw_val for ch in ("\r", "\n")):
            raise ValueError(f"{key_name} contains illegal CR/LF control characters.")
        if not allow_live_env_secrets and contains_hardcoded_secret(raw_val):
            raise ValueError(
                f"{key_name} must not contain a hardcoded secret in committed settings.json."
            )

    if api_key and auth_token and api_key != auth_token:
        raise ValueError(
            "When both ANTHROPIC_API_KEY and ANTHROPIC_AUTH_TOKEN are set, they must match."
        )

    auth_mode = "x-api-key" if api_key else ("bearer-token" if auth_token else "env-deferred")
    return ConfigValidationResult(
        resolved_messages_url=resolved_url,
        model=model,
        auth_mode=auth_mode,
    )


def estimate_claude_session_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> Decimal:
    """Calculate exact USD cost for a Claude Code session at published Arlee Labs rates."""
    if model not in CLAUDE_RATES_PER_1M_USD:
        raise KeyError(f"Unknown Claude model: {model}")
    if isinstance(input_tokens, bool) or isinstance(output_tokens, bool):
        raise ValueError("Token counts must be integers.")
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts must be non-negative integers.")

    in_rate, out_rate = CLAUDE_RATES_PER_1M_USD[model]
    million = Decimal("1000000")
    total = (Decimal(input_tokens) * in_rate / million) + (Decimal(output_tokens) * out_rate / million)
    return total.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def parse_retry_after_seconds(
    header_value: str | None,
    now_utc: datetime | None = None,
) -> float:
    """Parse HTTP Retry-After header (delta-seconds or RFC 9110 HTTP-date) into non-negative seconds."""
    if header_value is None:
        return 0.0
    cleaned = header_value.strip()
    if not cleaned:
        return 0.0

    if re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
        return max(0.0, float(cleaned))

    try:
        target_dt = parsedate_to_datetime(cleaned)
    except (TypeError, ValueError):
        return 0.0

    if target_dt.tzinfo is None:
        target_dt = target_dt.replace(tzinfo=timezone.utc)
    ref_now = now_utc or datetime.now(timezone.utc)
    return max(0.0, float((target_dt - ref_now).total_seconds()))


def run_offline_self_tests() -> dict[str, Any]:
    """Run deterministic synthetic checks without network I/O."""
    # 1. Valid settings.json payload
    valid_res = validate_claude_code_settings(
        {
            "env": {
                "ANTHROPIC_BASE_URL": "https://api.arleelabs.com",
                "ANTHROPIC_MODEL": "claude-sonnet-5-5",
                "ANTHROPIC_AUTH_TOKEN": "${ARLEE_API_KEY}",
                "ANTHROPIC_API_KEY": "${ARLEE_API_KEY}",
            }
        }
    )
    assert valid_res.resolved_messages_url == "https://api.arleelabs.com/v1/messages"
    assert valid_res.model == "claude-sonnet-5-5"

    # 2. Reject trailing /v1 that causes /v1/v1/messages duplication
    rejected_v1 = False
    try:
        validate_anthropic_base_url("https://api.arleelabs.com/v1")
    except ValueError as exc:
        rejected_v1 = "/v1/v1/messages" in str(exc)
    assert rejected_v1, "Expected trailing /v1 in ANTHROPIC_BASE_URL to be rejected"

    # 3. Reject hardcoded secret in committed settings.json
    rejected_secret = False
    try:
        validate_claude_code_settings(
            {
                "env": {
                    "ANTHROPIC_BASE_URL": "https://api.arleelabs.com",
                    "ANTHROPIC_API_KEY": _SK_PREFIX + "synthetic_demo_1234567890",
                }
            }
        )
    except ValueError:
        rejected_secret = True
    assert rejected_secret, "Expected hardcoded secret in settings.json to be rejected"

    # 4. Exact USD token pricing verification ($0.60/$3.00 Sonnet 5.5, $1.20/$6.00 Opus 5.5)
    sonnet_cost = estimate_claude_session_cost_usd("claude-sonnet-5-5", 1_000_000, 1_000_000)
    opus_cost = estimate_claude_session_cost_usd("claude-opus-5-5", 1_000_000, 1_000_000)
    assert sonnet_cost == Decimal("3.6000"), f"Unexpected Sonnet 5.5 cost: {sonnet_cost}"
    assert opus_cost == Decimal("7.2000"), f"Unexpected Opus 5.5 cost: {opus_cost}"

    # 5. Retry-After parsing (delta-seconds + HTTP-date)
    fixed_now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    assert parse_retry_after_seconds("15", fixed_now) == 15.0
    assert parse_retry_after_seconds("Thu, 10 Dec 2026 12:00:30 GMT", fixed_now) == 30.0
    assert parse_retry_after_seconds("Thu, 10 Dec 2026 11:59:00 GMT", fixed_now) == 0.0
    assert parse_retry_after_seconds("invalid-header", fixed_now) == 0.0

    return {
        "ok": True,
        "resolved_messages_url": valid_res.resolved_messages_url,
        "rejected_trailing_v1": rejected_v1,
        "rejected_hardcoded_secret": rejected_secret,
        "sonnet_5_5_1m_in_1m_out_usd": str(sonnet_cost),
        "opus_5_5_1m_in_1m_out_usd": str(opus_cost),
        "retry_after_verified": True,
        "network_calls": 0,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Offline verifier for Claude Code + Arlee Labs configuration."
    )
    parser.add_argument(
        "--settings",
        type=Path,
        default=None,
        help="Validate a JSON settings file (e.g. .claude/settings.json) offline.",
    )
    parser.add_argument(
        "--estimate",
        action="store_true",
        help="Estimate USD session cost for claude-sonnet-5-5 or claude-opus-5-5.",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-5-5",
        choices=tuple(sorted(CLAUDE_RATES_PER_1M_USD)),
        help="Model ID for --estimate.",
    )
    parser.add_argument("--input-tokens", type=int, default=1_000_000)
    parser.add_argument("--output-tokens", type=int, default=1_000_000)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    if args.settings is not None:
        raw_payload = json.loads(args.settings.read_text(encoding="utf-8"))
        validated = validate_claude_code_settings(raw_payload)
        print(
            json.dumps(
                {
                    "ok": True,
                    **validated.to_dict(),
                    "network_calls": 0,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.estimate:
        cost = estimate_claude_session_cost_usd(args.model, args.input_tokens, args.output_tokens)
        print(
            json.dumps(
                {
                    "ok": True,
                    "model": args.model,
                    "input_tokens": args.input_tokens,
                    "output_tokens": args.output_tokens,
                    "estimated_usd": str(cost),
                    "network_calls": 0,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    summary = run_offline_self_tests()
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
