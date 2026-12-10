#!/usr/bin/env python3
"""Offline unit tests for verify_arlee_mcp_setup.py (0 network calls)."""

import base64
from io import StringIO
import json
import unittest
from unittest.mock import patch

import verify_arlee_mcp_setup as mod


class TestArleeMcpSetup(unittest.TestCase):
    def test_mcp_url_validation(self) -> None:
        self.assertEqual(mod.validate_mcp_url("https://api.arleelabs.com/mcp/"), "https://api.arleelabs.com/mcp")
        with self.assertRaises(ValueError):
            mod.validate_mcp_url("http://api.arleelabs.com/mcp")
        with self.assertRaises(ValueError):
            mod.validate_mcp_url("https://api.arleelabs.com/v1")

    def test_all_11_clients_generate_clean_configs(self) -> None:
        clients = mod.supported_clients()
        self.assertGreaterEqual(len(clients), 11)
        for client in clients:
            setup = mod.generate_client_setup(client)
            self.assertEqual(setup["client"], client)
            serialized = json.dumps(setup)
            self.assertIn("https://api.arleelabs.com/mcp", serialized)
            self.assertEqual(setup["transport"], "streamable-http")

        claude_code = mod.generate_client_setup("claude-code")
        self.assertEqual(
            claude_code["command"],
            "claude mcp add --transport http arlee https://api.arleelabs.com/mcp",
        )

    def test_secret_hygiene_rejects_live_tokens(self) -> None:
        mod.assert_secret_free('{"Authorization": "Bearer YOUR_ARLEE_KEY"}')
        with self.assertRaises(ValueError):
            mod.assert_secret_free('{"token": "arlo_liveSecretToken123456"}')
        with self.assertRaises(ValueError):
            mod.assert_secret_free('{"Authorization": "Bearer real_secret_token_987654321"}')

    def test_all_8_mcp_tools_validate(self) -> None:
        self.assertEqual(len(mod.MCP_TOOLS), 8)
        self.assertTrue(mod.validate_mcp_tool_call("models", {})["valid"])
        self.assertTrue(mod.validate_mcp_tool_call("usage", {})["valid"])
        self.assertTrue(
            mod.validate_mcp_tool_call(
                "generate_text",
                {"model": "gemini-4-neon", "messages": [{"role": "user", "content": "Hi"}], "max_tokens": 100},
            )["valid"]
        )
        self.assertTrue(
            mod.validate_mcp_tool_call(
                "generate_image",
                {
                    "model": "nano-banana-pro",
                    "prompt": "Product bottle on stone plinth",
                    "reference_images": ["https://example.com/ref.png"],
                },
            )["valid"]
        )
        self.assertTrue(
            mod.validate_mcp_tool_call("generate_speech", {"model": "eleven_v4_turbo", "input": "Hello"})["valid"]
        )
        self.assertTrue(
            mod.validate_mcp_tool_call(
                "transcribe_audio",
                {
                    "model": "gemini-3.5-transcribe",
                    "audio_base64": base64.b64encode(b"sample").decode("ascii"),
                    "filename": "voice.mp3",
                },
            )["valid"]
        )
        self.assertTrue(
            mod.validate_mcp_tool_call(
                "start_video",
                {"model": "veo-3.1-lite", "prompt": "Ocean waves at sunrise", "duration_seconds": 6},
            )["valid"]
        )
        self.assertTrue(mod.validate_mcp_tool_call("video_status", {"id": "job_123"})["valid"])

    def test_invalid_mcp_tool_arguments_raise(self) -> None:
        with self.assertRaises(ValueError):
            mod.validate_mcp_tool_call("generate_image", {"model": "nano-banana-3", "prompt": "ok", "reference_images": ["https://a.test/1.png"] * 11})
        with self.assertRaises(ValueError):
            mod.validate_mcp_tool_call("generate_text", {"model": "claude-haiku-5-5"})
        with self.assertRaises(ValueError):
            mod.validate_mcp_tool_call("transcribe_audio", {"model": "stt", "audio_base64": "not-valid!!!", "filename": "a.mp3"})
        with self.assertRaises(ValueError):
            mod.validate_mcp_tool_call("start_video", {"model": "nano-banana-3", "prompt": "wrong kind"})

    def test_dry_run_cli_output(self) -> None:
        buf = StringIO()
        with patch("sys.stdout", buf):
            code = mod.main(["--client", "claude-code"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["mode"], "dry-run")
        self.assertEqual(data["network_calls"], 0)
        self.assertEqual(data["clients_verified"], 1)
        self.assertEqual(data["tools_verified"], 8)
        self.assertEqual(data["status"], "ok")


if __name__ == "__main__":
    unittest.main()
