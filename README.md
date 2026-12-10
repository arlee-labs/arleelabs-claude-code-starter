# Arlee Labs Claude Code Starter (`POST /v1/messages`)

Step-by-step setup and offline-verifiable configuration kit for running **Claude Code CLI** and Anthropic Messages API clients through **Arlee Labs** (`https://api.arleelabs.com`) with one `ARLEE_API_KEY` and prepaid USD card billing.

## Canonical Links & Documentation

- **Website:** [https://arleelabs.com](https://arleelabs.com)
- **Live Model Catalog (138 models):** [https://arleelabs.com/models](https://arleelabs.com/models)
- **Claude API Pricing Comparison:** [https://arleelabs.com/compare/claude-api-pricing](https://arleelabs.com/compare/claude-api-pricing)
- **API Reference:** [https://arleelabs.com/docs/api-reference](https://arleelabs.com/docs/api-reference)
- **Public OpenAPI Specification:** [https://arleelabs.com/api/public/openapi.json](https://arleelabs.com/api/public/openapi.json)
- **FAQ & Contact:** [https://arleelabs.com/faq](https://arleelabs.com/faq) · [https://arleelabs.com/contact](https://arleelabs.com/contact)

---

## Verified Claude 5.5 Token Rates on Arlee Labs

| Model ID | Arlee Labs Input (per 1M tokens) | Arlee Labs Output (per 1M tokens) | Wire Contract | Recommended Role |
|---|---|---|---|---|
| `claude-sonnet-5-5` | **$0.60** | **$3.00** | `POST /v1/messages` | Daily interactive coding, multi-file edits, tool loops |
| `claude-opus-5-5` | **$1.20** | **$6.00** | `POST /v1/messages` | Deep architectural refactoring, complex debugging |

> **Billing & Operator:** Customers pay by card in USD against a prepaid balance. Arlee Labs is operated by Arlee, LLC, 2810 N Church St, STE 91730, Wilmington, DE 19802, USA (`admin@arleelabs.com`).

---

## Critical Endpoint & Authentication Rules

1. **Omit trailing `/v1` in `ANTHROPIC_BASE_URL`:**
   Set `ANTHROPIC_BASE_URL=https://api.arleelabs.com` (without `/v1`). The Anthropic SDK and Claude Code CLI append `/v1/messages` automatically. Adding `/v1` to `ANTHROPIC_BASE_URL` creates a broken `/v1/v1/messages` path (`HTTP 404`).
2. **Environment-based credentials (`ARLEE_API_KEY` -> `ANTHROPIC_API_KEY` / `ANTHROPIC_AUTH_TOKEN`):**
   - For standard `x-api-key` authentication on `POST https://api.arleelabs.com/v1/messages`, export `ANTHROPIC_API_KEY="$ARLEE_API_KEY"` (and `ANTHROPIC_AUTH_TOKEN="$ARLEE_API_KEY"` if your local wrapper expects a bearer token).
   - Never commit live API keys or JWT tokens into `.claude/settings.json` or any tracked file.
3. **Verify active session settings before sending code context:**
   Run `/status` inside Claude Code immediately after launch to confirm the active base URL (`https://api.arleelabs.com`) and selected model (`claude-sonnet-5-5` or `claude-opus-5-5`).

---

## Step-by-Step Setup

### 1. macOS / Linux / WSL (`bash` / `zsh`)

```bash
# Read your Arlee Labs key silently without saving it to shell history
read -rs -p "Arlee Labs API Key: " ARLEE_API_KEY && echo
export ARLEE_API_KEY
export ANTHROPIC_API_KEY="$ARLEE_API_KEY"
export ANTHROPIC_AUTH_TOKEN="$ARLEE_API_KEY"

# Origin URL without trailing /v1 (Claude Code appends /v1/messages)
export ANTHROPIC_BASE_URL="https://api.arleelabs.com"
export ANTHROPIC_MODEL="claude-sonnet-5-5"

# Validate your configuration offline before launching Claude Code
python3 -B verify_arlee_claude_code.py

# Launch Claude Code
claude
```

### 2. Windows PowerShell

```powershell
$sec = Read-Host "Arlee Labs API Key" -AsSecureString
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
$env:ARLEE_API_KEY = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
$env:ANTHROPIC_API_KEY = $env:ARLEE_API_KEY
$env:ANTHROPIC_AUTH_TOKEN = $env:ARLEE_API_KEY
[System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($BSTR)

$env:ANTHROPIC_BASE_URL = "https://api.arleelabs.com"
$env:ANTHROPIC_MODEL = "claude-sonnet-5-5"

python -B .\verify_arlee_claude_code.py
claude
```

### 3. Project-Local `.claude/settings.json` Template (Zero Hardcoded Secrets)

Keep credentials in environment variables and commit only non-secret model and origin settings:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.arleelabs.com",
    "ANTHROPIC_MODEL": "claude-sonnet-5-5",
    "ANTHROPIC_SMALL_FAST_MODEL": "claude-sonnet-5-5"
  }
}
```

---

## Offline Verifier & CLI (`verify_arlee_claude_code.py`)

Run the bundled zero-dependency Python 3.10+ stdlib verifier to validate `ANTHROPIC_BASE_URL` normalization (rejecting trailing `/v1`), secret hygiene, exact `Decimal` token cost estimation (`claude-sonnet-5-5` at `$0.60/$3.00` and `claude-opus-5-5` at `$1.20/$6.00` per 1M tokens), and `Retry-After` header parsing with **zero network calls**:

```bash
# Default offline self-check (0 network calls, prints JSON with "ok": true)
python3 -B verify_arlee_claude_code.py

# Validate a local .claude/settings.json file offline
python3 -B verify_arlee_claude_code.py --settings .claude/settings.json

# Estimate USD session cost offline
python3 -B verify_arlee_claude_code.py --estimate --model claude-opus-5-5 --input-tokens 500000 --output-tokens 250000
```
