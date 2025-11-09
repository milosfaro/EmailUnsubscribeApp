## Copilot / AI agent instructions for EmailUnsubscribeApp

Keep instructions short and actionable. Aim to make small, safe edits and ask the user before making high-impact changes.

Key facts (read before editing)
- This repository contains a single Python script (provided by the owner) that: connects to IMAP `imap.mfaro.com`, logs in as `milos@mfaro.com`, uses an Ollama endpoint at `http://localhost:11434/api/generate` and model `llama3` to detect spam and extract unsubscribe links.
- Important functions and places to inspect: `connect_to_imap()`, `analyze_email_with_ollama(...)`, `get_unsubscribe_links(...)`, `extract_unsubscribe_links_from_response(...)`, `print_dry_run_report(...)`, and the `main()` entrypoint. These contain most project logic and the default configuration values.

What the agent should do first
- Avoid changing credentials or network endpoints without user confirmation.
- Look for CLI arg parsing around `argparse` at the bottom of the file; that's the normal place to add flags (e.g. `--dry-run`, `--collect-only`, `--account`, `--config`).
- When adding features, prefer non-destructive defaults (e.g. `--dry-run` true by default for new actions) and preserve the existing behavior unless the user asked to change it.

Project-specific conventions and examples
- IMAP and account defaults are currently hard-coded: `imap.mfaro.com` and `email_addr = "milos@mfaro.com"`. If you add config, use a JSON/YAML `config.json` in the repo root (example schema below) and fall back to existing constants when the file is missing.

  Example `config.json` schema (use this exact shape when adding code that reads config):

  {
    "accounts": [
      {
        "name": "personal",
        "email": "milos@mfaro.com",
        "imap": "imap.mfaro.com",B
        "use_local_llm": true
      }
    ],
    "ollama": {
      "url": "http://localhost:11434/api/generate",
      "model": "llama3"
    },
    "whitelist": ["friend@example.com"],
    "blacklist": ["bad@scam.com"]
  }

- When reading or displaying email senders, the script currently prints the full `From:` header (see `email_info['from']`). If you need a normalized address for grouping or whitelist checks, extract the email address (split on `<` / `>` or use `email.utils.parseaddr`).

Behavioral rules for edits
- Do not change how LLM analysis is called unless you provide a safer default (e.g., keep the existing `ollama_url` but add a `OLLAMA_URL` env var override). Add configuration via env var and `config.json`, in that priority.
- Keep network timeouts and non-blocking behavior: existing call uses `requests.post(..., timeout=30)`; preserve or make configurable but never remove timeouts.
- When adding CLI options, update `argparse` help text and ensure unit-friendly behavior: `--dry-run` must not perform unsubscribe HTTP requests. Default behavior must remain unchanged until user requests otherwise.

Recommended low-risk improvements you may be asked to implement
- Add CLI flags:
  - `--dry-run` (existing): gather and print results only.
  - `--collect-only`: collect senders/emails and print grouped output (no LLM calls unless requested).
  - `--account <name>`: select account from `config.json`.
- Add `config.json` loader with env var overrides (e.g. `OLLAMA_URL`, `OLLAMA_MODEL`).
- Store whitelist/blacklist in `config.json` (lists of emails/domains). Use normalized addresses when checking membership.
- Replace interactive password input with a pluggable secret strategy: environment variable `EMAIL_PASSWORD`, OS credential store (Windows credential manager), or an encrypted file. If adding code to read secrets, do not commit secrets to repo.

Security & privacy guidance (critical)
- This script currently sends raw email content to the configured LLM endpoint. Do not send email bodies to an external service you do not control. Prefer these options, in descending order of privacy:
  1. Local/self-hosted LLM (Ollama, running at `http://localhost:11434`) — safe for full-content analysis.
 2. Run local inference via `llama.cpp`/other local runtimes and never call a cloud API.
 3. If calling a cloud LLM, redact or summarize email content (remove PII) and get explicit user consent first.

Quick examples from the codebase (copy-paste friendly):
- Detect spam (current): `spam_result = analyze_email_with_ollama(content, subject, from_addr, is_spam_detection=True)`
- Extract unsubscribe links (current): `links_result = analyze_email_with_ollama(content, subject, from_addr, is_spam_detection=False)`
- Check header links (current): `header_links = get_unsubscribe_links(msg)`

Short Q&A: "Can I use free LLMs to analyze emails without them having access to my emails?"
- If the model runs in your environment (Ollama or a local runtime), the LLM does not leave your machine and therefore cannot access your emails externally. If you use an external cloud API, you must send the email content (or a redacted summary) to that API — so the model will see the content. For privacy, prefer a local runtime or send only extracted features (subject, sender, small excerpt) instead of full bodies.

When to ask the user
- Before changing or removing hard-coded defaults (email address, IMAP server, LLM endpoint).
- Before adding any network call that will send raw email content to a cloud API.
- Before storing any secret in the repo.

Follow-up ask
- I used the script you pasted as the canonical source. If there are additional files or a different project root, point me to them and I will merge/update these instructions accordingly.
