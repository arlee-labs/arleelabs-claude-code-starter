# Arlee Labs — Remote MCP Starter for Claude Code & AI Clients

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-arlee-labs-arleelabs-claude-code-starter-28dbd8f0/badge.svg)](https://www.tensorblock.co/mcp/servers/github-arlee-labs-arleelabs-claude-code-starter-28dbd8f0)

## Try it offline

Validate the MCP setup against the included test cases.

```sh
python3 -B -m unittest discover -s .
```

![Excerpt from the offline run](offline-preview.png)

[Connect Claude Code](https://arleelabs.com/docs/mcp?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=quickstart)

Secret-free setup templates and zero-dependency Python 3.10+ verifier for connecting **Claude Code** and other MCP clients to the **Arlee Labs Remote MCP server** (`https://api.arleelabs.com/mcp`, Streamable HTTP + OAuth sign-in).

Connect once to generate **images, video, voice, and text** directly from Claude Code or your favorite AI client under one flat-price subscription with hourly quotas and monthly video credits — sharing the exact same limits as the Arlee Labs Web Studio and HTTP API.

## Claude Code Quickstart (2 Steps)

1. Add the remote MCP server over Streamable HTTP:
   ```bash
   claude mcp add --transport http arlee https://api.arleelabs.com/mcp
   ```
   *(Add `--scope user` after `http` if you want Arlee available across every project.)*
2. Inside Claude Code, run `/mcp`, pick `arlee`, and sign in via browser OAuth.
3. Ask Claude Code to generate assets using your Arlee plan:
   > "Make an image of a red fox in the snow with Arlee."

## Quick Verification (Offline by Default)

`verify_arlee_mcp_setup.py` defaults to `--dry-run` (zero network calls, zero secrets required):

```bash
python3 verify_arlee_mcp_setup.py
python3 verify_arlee_mcp_setup.py --client claude-code
python3 verify_arlee_mcp_setup.py --client cursor
python3 -m unittest discover -s . -p "test_*.py" -v
```

## Supported MCP Clients

| Client | Transport & Auth | Setup |
| --- | --- | --- |
| **Claude Code** | Streamable HTTP + OAuth | `claude mcp add --transport http arlee https://api.arleelabs.com/mcp`, then `/mcp` -> `arlee` |
| **Claude (Web / Desktop / Mobile)** | Custom connector + OAuth | Settings / Customize -> Connectors -> Add custom connector -> `https://api.arleelabs.com/mcp` |
| **ChatGPT** | Custom MCP server + OAuth | `chatgpt.com/plugins` -> Add custom MCP server -> `https://api.arleelabs.com/mcp` |
| **Codex** | Streamable HTTP + OAuth | `codex mcp add arlee --url https://api.arleelabs.com/mcp` && `codex mcp login arlee` |
| **Cursor** | `~/.cursor/mcp.json` + OAuth | `{"mcpServers": {"arlee": {"url": "https://api.arleelabs.com/mcp"}}}` |
| **VS Code** | User `mcp.json` + OAuth | `{"servers": {"arlee": {"type": "http", "url": "https://api.arleelabs.com/mcp"}}}` |
| **Gemini CLI** | Streamable HTTP + OAuth | `gemini mcp add --transport http arlee https://api.arleelabs.com/mcp`, then `/mcp auth arlee` |
| **OpenCode** | Streamable HTTP + OAuth | `opencode mcp add arlee --url https://api.arleelabs.com/mcp` && `opencode mcp auth arlee` |
| **OpenClaw** | Streamable HTTP + OAuth | `openclaw mcp add arlee --url https://api.arleelabs.com/mcp --transport streamable-http --auth oauth` |
| **Hermes** | `~/.hermes/config.yaml` + OAuth | `mcp_servers.arlee` with `url: "https://api.arleelabs.com/mcp"`, `auth: oauth`, then `hermes mcp login arlee` |
| **n8n** | HTTP Streamable + Bearer Auth | MCP Client Tool node with Endpoint `https://api.arleelabs.com/mcp` and Bearer token credential |

See all client guides at [https://arleelabs.com/docs/mcp](https://arleelabs.com/docs/mcp?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide).

## 8 Remote MCP Tools

| Tool | Description | Key Arguments |
| --- | --- | --- |
| `models` | List the models included in your active plan | *(none)* |
| `usage` | Inspect current hourly limits, monthly video credits, and reset timestamps | *(none)* |
| `generate_text` | Generate text with a text model (`gemini-4-neon`, `gemini-4-hydrogen`, `gemini-3.5-flash-lite`, `gpt-6.1-terra`, `claude-sonnet-5-5`, `claude-haiku-5-5`) | `model`, `prompt` or `messages`, optional `max_tokens`, `request_id` |
| `generate_image` | Generate one image from a prompt or up to 10 `reference_images` (`nano-banana-3`, `nano-banana-2.1`, `nano-banana-pro`, `nano-banana-2-lite`, `chatgpt-image-2.6-fast`, `chatgpt-image-2.6-thinking`) | `model`, `prompt`, optional `size`, `reference_images` (<= 10), `request_id` |
| `generate_speech` | Synthesize audio (`eleven_v4`, `eleven_v4_turbo`, `gemini-3.8-flash-tts`) | `model`, `input`, optional `voice`, `response_format`, `request_id` |
| `transcribe_audio` | Transcribe base64 audio up to 25 MB *(appears once a transcription model is active in catalog)* | `model`, `audio_base64`, `filename`, optional `max_minutes`, `request_id` |
| `start_video` | Start an async video job (`gemini-omni-1.2-flash`, `veo-3.1-lite`) and return its `id` | `model`, `prompt`, optional `duration_seconds`, `resolution`, `aspect_ratio`, `request_id` |
| `video_status` | Poll a video job by `id` and retrieve the link when completed | `id` |

## Shared Subscription Limits

- **Trial:** 3 days for `$5` · **Beta seats:** up to 10 at a time, beta price locked while subscribed · Card via Stripe in USD.
- **Creator (`$39/mo` beta, `$79/mo` regular):** `125` images/hr · `200,000` voice chars/hr · `200,000` text tokens/hr · `60` video credits/mo · `5` parallel jobs
- **Pro (`$119/mo` beta, `$239/mo` regular):** `500` images/hr · `500,000` voice chars/hr · `500,000` text tokens/hr · `150` video credits/mo · `15` parallel jobs
- **Business (`$199/mo` beta, `$399/mo` regular):** `1,000` images/hr · `1,000,000` voice chars/hr · `2,000,000` text tokens/hr · `600` video credits/mo · `25` parallel jobs

Hourly limits reset at the top of every hour (UTC). Video credits renew monthly and do not roll over.

## Links

- [MCP Guide](https://arleelabs.com/docs/mcp?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide)
- [Pricing & Models](https://arleelabs.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide)
- [API Reference](https://arleelabs.com/docs/api-reference?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide)
- [Public OpenAPI 3.1](https://arleelabs.com/api/public/openapi.json?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide)
- [FAQ](https://arleelabs.com/faq?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide) · [Contact](https://arleelabs.com/contact?utm_source=github&utm_medium=readme&utm_campaign=arleelabs-claude-code-starter&utm_content=guide)

Operated by **Arlee, LLC**, 2810 N Church St, STE 91730, Wilmington, DE 19802, USA (`admin@arleelabs.com`).
