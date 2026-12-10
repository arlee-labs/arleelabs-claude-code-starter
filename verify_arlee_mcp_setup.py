#!/usr/bin/env python3
"""Zero-dependency Python 3.10+ Remote MCP setup generator & verifier for Arlee Labs.

Defaults to --dry-run (0 network calls). Generates and validates secret-free
Remote MCP setups for Claude Code, Claude web, ChatGPT, Codex, Cursor, VS Code,
Gemini CLI, OpenCode, OpenClaw, Hermes, and n8n, plus validates all 8 Arlee Labs
MCP tool argument schemas.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
from typing import Any
from urllib.parse import urlparse

MCP_ENDPOINT = "https://api.arleelabs.com/mcp"
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
MAX_AUDIO_BYTES = 25 * 1024 * 1024
MAX_REFERENCE_IMAGES = 10

LIVE_MODELS: dict[str, tuple[str, ...]] = {
    "image": (
        "nano-banana-3",
        "nano-banana-2.1",
        "nano-banana-pro",
        "nano-banana-2-lite",
        "chatgpt-image-2.6-fast",
        "chatgpt-image-2.6-thinking",
    ),
    "speech": (
        "eleven_v4",
        "eleven_v4_turbo",
        "gemini-3.8-flash-tts",
    ),
    "text": (
        "gemini-4-neon",
        "gemini-4-hydrogen",
        "gemini-3.5-flash-lite",
        "gpt-6.1-terra",
        "claude-sonnet-5-5",
        "claude-haiku-5-5",
    ),
    "video": (
        "gemini-omni-1.2-flash",
        "veo-3.1-lite",
    ),
}

MCP_TOOLS: tuple[str, ...] = (
    "models",
    "usage",
    "generate_text",
    "generate_image",
    "generate_speech",
    "transcribe_audio",
    "start_video",
    "video_status",
)

SECRET_LIKE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\barlo_[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"Bearer\s+(?!YOUR_ARLEE_KEY\b|\$\{[A-Z0-9_]+\})[A-Za-z0-9._-]{16,}"),
)


def validate_mcp_url(url: str = MCP_ENDPOINT) -> str:
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"MCP URL must use https, got: {url!r}")
    if parsed.path != "/mcp":
        raise ValueError(f"MCP URL path must be '/mcp', got: {parsed.path!r}")
    return cleaned


def assert_secret_free(text: str) -> None:
    """Reject configs containing hardcoded live tokens or API keys."""
    for pattern in SECRET_LIKE_PATTERNS:
        if pattern.search(text):
            raise ValueError("Secret-like bearer token or API key detected in generated config")


def generate_client_setup(client: str, mcp_url: str = MCP_ENDPOINT) -> dict[str, Any]:
    """Generate a secret-free setup descriptor for a supported MCP client."""
    url = validate_mcp_url(mcp_url)
    key = client.strip().lower()

    setups: dict[str, dict[str, Any]] = {
        "claude-code": {
            "client": "claude-code",
            "name": "Claude Code",
            "transport": "streamable-http",
            "auth": "oauth",
            "command": f"claude mcp add --transport http arlee {url}",
            "user_scope_command": f"claude mcp add --transport http --scope user arlee {url}",
            "next_step": "Run /mcp in Claude Code, select arlee, and finish OAuth sign-in in the browser.",
        },
        "claude-web": {
            "client": "claude-web",
            "name": "Claude (Web, Desktop, Mobile)",
            "transport": "streamable-http",
            "auth": "oauth",
            "mcp_server_url": url,
            "next_step": "Open Customize -> Connectors -> Add custom connector, name it Arlee, paste the URL, and sign in.",
        },
        "chatgpt": {
            "client": "chatgpt",
            "name": "ChatGPT",
            "transport": "streamable-http",
            "auth": "oauth",
            "mcp_server_url": url,
            "next_step": "Open chatgpt.com/plugins -> Add custom MCP server, set Server URL and OAuth, then install and sign in.",
        },
        "codex": {
            "client": "codex",
            "name": "Codex",
            "transport": "streamable-http",
            "auth": "oauth",
            "commands": [
                f"codex mcp add arlee --url {url}",
                "codex mcp login arlee",
            ],
            "next_step": "Finish sign-in on the browser page opened by codex mcp login arlee.",
        },
        "cursor": {
            "client": "cursor",
            "name": "Cursor",
            "transport": "streamable-http",
            "auth": "oauth",
            "config_path": "~/.cursor/mcp.json",
            "config": {
                "mcpServers": {
                    "arlee": {
                        "url": url,
                    }
                }
            },
            "next_step": "Restart Cursor, open Customize -> MCPs, and sign in to arlee.",
        },
        "vscode": {
            "client": "vscode",
            "name": "VS Code",
            "transport": "streamable-http",
            "auth": "oauth",
            "config_path": "mcp.json (MCP: Open User Configuration)",
            "config": {
                "servers": {
                    "arlee": {
                        "type": "http",
                        "url": url,
                    }
                }
            },
            "next_step": "Approve server startup and OAuth sign-in when prompted by VS Code.",
        },
        "gemini-cli": {
            "client": "gemini-cli",
            "name": "Gemini CLI",
            "transport": "streamable-http",
            "auth": "oauth",
            "command": f"gemini mcp add --transport http arlee {url}",
            "next_step": "In Gemini CLI run /mcp auth arlee and sign in in the browser.",
        },
        "opencode": {
            "client": "opencode",
            "name": "OpenCode",
            "transport": "streamable-http",
            "auth": "oauth",
            "commands": [
                f"opencode mcp add arlee --url {url}",
                "opencode mcp auth arlee",
            ],
            "next_step": "Finish OAuth sign-in on the page opened by opencode mcp auth arlee.",
        },
        "openclaw": {
            "client": "openclaw",
            "name": "OpenClaw",
            "transport": "streamable-http",
            "auth": "oauth",
            "command": f"openclaw mcp add arlee --url {url} --transport streamable-http --auth oauth",
            "next_step": "In Control UI open Settings -> MCP and click Sign in next to arlee.",
        },
        "hermes": {
            "client": "hermes",
            "name": "Hermes",
            "transport": "streamable-http",
            "auth": "oauth",
            "config_path": "~/.hermes/config.yaml",
            "yaml": f'mcp_servers:\n  arlee:\n    url: "{url}"\n    auth: oauth\n',
            "command": "hermes mcp login arlee",
            "next_step": "Run hermes mcp login arlee, finish browser sign-in, then type /reload-mcp in Hermes.",
        },
        "n8n": {
            "client": "n8n",
            "name": "n8n",
            "transport": "streamable-http",
            "auth": "bearer-credential",
            "node": "MCP Client Tool",
            "fields": {
                "endpoint": url,
                "server_transport": "HTTP Streamable",
                "authentication": "Bearer Auth",
                "bearer_token_placeholder": "YOUR_ARLEE_KEY",
            },
            "next_step": "Create a Bearer Auth credential in n8n (never commit live keys to JSON exports).",
        },
    }

    if key not in setups:
        raise ValueError(f"Unsupported client {client!r}; choose from {sorted(setups)}")

    result = setups[key]
    assert_secret_free(json.dumps(result))
    return result


def supported_clients() -> list[str]:
    return [
        "claude-code",
        "claude-web",
        "chatgpt",
        "codex",
        "cursor",
        "vscode",
        "gemini-cli",
        "opencode",
        "openclaw",
        "hermes",
        "n8n",
    ]


def _check_request_id(args: dict[str, Any]) -> None:
    if "request_id" in args and args["request_id"] is not None:
        rid = args["request_id"]
        if not isinstance(rid, str) or not REQUEST_ID_PATTERN.match(rid):
            raise ValueError("request_id must match ^[A-Za-z0-9_.:-]{1,128}$")


def validate_mcp_tool_call(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Validate arguments for all 8 Arlee Labs MCP tools."""
    if tool_name not in MCP_TOOLS:
        raise ValueError(f"Unknown MCP tool {tool_name!r}; expected one of {MCP_TOOLS}")
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be a dict")

    _check_request_id(arguments)

    if tool_name in {"models", "usage"}:
        if arguments:
            raise ValueError(f"{tool_name} takes no arguments")
        return {"tool": tool_name, "valid": True}

    if tool_name == "generate_text":
        model = arguments.get("model")
        if model not in LIVE_MODELS["text"]:
            raise ValueError(f"Unsupported text model: {model!r}")
        prompt = arguments.get("prompt")
        messages = arguments.get("messages")
        if not prompt and not messages:
            raise ValueError("generate_text requires 'prompt' or 'messages'")
        if messages is not None:
            if not isinstance(messages, list) or not messages:
                raise ValueError("messages must be a non-empty list")
            for msg in messages:
                if not isinstance(msg, dict) or msg.get("role") not in {"system", "user", "assistant"}:
                    raise ValueError(f"Invalid message role in {msg!r}")
                if not isinstance(msg.get("content"), str) or not msg["content"]:
                    raise ValueError("Message content must be a non-empty string")
        if "max_tokens" in arguments:
            mt = arguments["max_tokens"]
            if not isinstance(mt, int) or mt <= 0:
                raise ValueError("max_tokens must be a positive integer")
        return {"tool": tool_name, "valid": True}

    if tool_name == "generate_image":
        model = arguments.get("model")
        if model not in LIVE_MODELS["image"]:
            raise ValueError(f"Unsupported image model: {model!r}")
        prompt = arguments.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("generate_image requires a non-empty 'prompt'")
        refs = arguments.get("reference_images")
        if refs is not None:
            if not isinstance(refs, list) or len(refs) > MAX_REFERENCE_IMAGES:
                raise ValueError(f"reference_images must be a list of at most {MAX_REFERENCE_IMAGES} items")
            for ref in refs:
                if not isinstance(ref, str) or not (ref.startswith("https://") or ref.startswith("data:image/")):
                    raise ValueError("Each reference_images entry must be an https URL or data:image/... URI")
        return {"tool": tool_name, "valid": True}

    if tool_name == "generate_speech":
        model = arguments.get("model")
        if model not in LIVE_MODELS["speech"]:
            raise ValueError(f"Unsupported speech model: {model!r}")
        text_in = arguments.get("input")
        if not isinstance(text_in, str) or not text_in.strip():
            raise ValueError("generate_speech requires a non-empty 'input'")
        return {"tool": tool_name, "valid": True}

    if tool_name == "transcribe_audio":
        model = arguments.get("model")
        if not isinstance(model, str) or not model.strip():
            raise ValueError("transcribe_audio requires a non-empty 'model'")
        filename = arguments.get("filename")
        if not isinstance(filename, str) or "." not in filename:
            raise ValueError("transcribe_audio requires a 'filename' with an audio extension")
        audio_b64 = arguments.get("audio_base64")
        if not isinstance(audio_b64, str) or not audio_b64:
            raise ValueError("transcribe_audio requires 'audio_base64'")
        try:
            raw = base64.b64decode(audio_b64, validate=True)
        except Exception as exc:
            raise ValueError("audio_base64 must be valid base64") from exc
        if len(raw) > MAX_AUDIO_BYTES:
            raise ValueError("audio_base64 exceeds the 25 MB limit")
        return {"tool": tool_name, "valid": True, "decoded_bytes": len(raw)}

    if tool_name == "start_video":
        model = arguments.get("model")
        if model not in LIVE_MODELS["video"]:
            raise ValueError(f"Unsupported video model: {model!r}")
        prompt = arguments.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("start_video requires a non-empty 'prompt'")
        if "duration_seconds" in arguments:
            dur = arguments["duration_seconds"]
            if not isinstance(dur, int) or dur <= 0:
                raise ValueError("duration_seconds must be a positive integer")
        return {"tool": tool_name, "valid": True}

    # video_status
    job_id = arguments.get("id")
    if not isinstance(job_id, str) or not job_id.strip():
        raise ValueError("video_status requires a non-empty 'id'")
    return {"tool": tool_name, "valid": True}


def run_dry_run(client: str | None = None, mcp_url: str = MCP_ENDPOINT) -> dict[str, Any]:
    url = validate_mcp_url(mcp_url)
    clients = [client] if client else supported_clients()
    generated = [generate_client_setup(c, url) for c in clients]

    sample_tool_checks = [
        validate_mcp_tool_call("models", {}),
        validate_mcp_tool_call("usage", {}),
        validate_mcp_tool_call("generate_text", {"model": "claude-sonnet-5-5", "prompt": "Summarize our release notes.", "request_id": "mcp-txt-001"}),
        validate_mcp_tool_call("generate_image", {"model": "nano-banana-3", "prompt": "Red fox in fresh snow, crisp daylight", "request_id": "mcp-img-001"}),
        validate_mcp_tool_call("generate_speech", {"model": "eleven_v4", "input": "Welcome to Arlee Labs.", "request_id": "mcp-tts-001"}),
        validate_mcp_tool_call("transcribe_audio", {"model": "gemini-3.5-transcribe", "audio_base64": base64.b64encode(b"RIFFdemo").decode("ascii"), "filename": "clip.wav", "request_id": "mcp-stt-001"}),
        validate_mcp_tool_call("start_video", {"model": "gemini-omni-1.2-flash", "prompt": "Paper boat drifting down a rainy street", "duration_seconds": 8, "request_id": "mcp-vid-001"}),
        validate_mcp_tool_call("video_status", {"id": "vid_job_example_001"}),
    ]

    return {
        "mode": "dry-run",
        "network_calls": 0,
        "mcp_endpoint": url,
        "clients_verified": len(generated),
        "tools_verified": len(sample_tool_checks),
        "tool_names": list(MCP_TOOLS),
        "client_setups": generated,
        "tool_checks": sample_tool_checks,
        "status": "ok",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate and validate secret-free Remote MCP setups for Arlee Labs."
    )
    parser.add_argument(
        "--client",
        choices=supported_clients(),
        default=None,
        help="Emit setup for one specific MCP client (default: validate all 11 clients)",
    )
    parser.add_argument("--mcp-url", default=MCP_ENDPOINT, help="Arlee Remote MCP endpoint URL")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Offline validation (default, 0 network calls)")
    args = parser.parse_args(argv)

    report = run_dry_run(client=args.client, mcp_url=args.mcp_url)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
