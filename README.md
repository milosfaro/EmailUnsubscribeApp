# EmailUnsubscribeApp

Lightweight tool to detect spam, extract unsubscribe links, and optionally unsubscribe or notify you for decisions.

Quick overview
- The main script is `scripts/email_unsubscribe.py`.
- Credentials: managed via environment variables or the OS keyring (recommended). See "Credentials" below.
- Local LLM: the tool expects an Ollama-style endpoint by default (`http://localhost:11434/api/generate`) but LLM calls are optional.
- Config: `config.json` (optional) contains accounts, whitelist/blacklist, and SMTP settings.

Commands
- Dry-run collection (no actions):
```powershell
python .\scripts\email_unsubscribe.py --email milos@mfaro.com --dry-run --with-llm
```
- Collect-only and interactive selection:
```powershell
python .\scripts\email_unsubscribe.py --account personal --collect-only --with-llm --select
```
- Process all accounts from `config.json` (useful for scheduled runs):
```powershell
python .\scripts\email_unsubscribe.py --all-accounts --collect-only --with-llm
```

Credentials
- Preferred (non-interactive): store per-account password in OS keyring (Windows Credential Manager) using the `--store-password` flag once:
```powershell
python .\scripts\email_unsubscribe.py --account personal --store-password
```
This stores the password under the account email in the OS keyring (requires Python package `keyring`).

- Alternative: set environment variables (less secure):
  - Per-account: `EMAIL_PASSWORD_<SANITIZED_EMAIL>`, where `@` and `.` become `_` (e.g. `EMAIL_PASSWORD_MILOS_MFARO_COM`).
  - Generic: `EMAIL_PASSWORD`.

LLM privacy
- If you run a local Ollama instance (recommended), your email content stays on your machine.
- If you configure a cloud LLM, redact or summarize content before sending; do so only with explicit consent.

SMTP notifications (optional)
- `config.json` may include an `smtp` section with host/port/username and TLS settings. The script will attempt to read the SMTP password from:
  1. `SMTP_PASSWORD` environment variable
  2. keyring entry `EmailUnsubscribeApp-smtp` with the username


SMTP config example (exact keys)
Add an `smtp` object at the top-level of `config.json`. Example:

```json
"smtp": {
  "host": "smtp.example.com",
  "port": 587,
  "username": "notify@example.com",
  "use_tls": true
}
```

Per-account SMTP (preferred)
- You can configure SMTP settings per account inside the `accounts[]` entries of `config.json`. When present, the script prefers an account's `smtp` block over the top-level `smtp` configuration for sending notifications and when storing the SMTP password with `--store-smtp-password`.

Example account-level `smtp` inside `config.json`:

```json
{
  "name": "personal",
  "email": "milos@mfaro.com",
  "imap": "imap.mfaro.com",
  "smtp": {
    "host": "smtp.mfaro.com",
    "port": 587,
    "username": "milos@mfaro.com",
    "use_tls": true
  }
}
```

Use `--store-smtp-password` to store the password for the account's SMTP `username` into the OS keyring (service `EmailUnsubscribeApp-smtp`).

Password retrieval order used by the script (secure options):
- Environment variable: set `SMTP_PASSWORD` before running scheduled jobs.
- OS keyring: store the password under service name `EmailUnsubscribeApp-smtp` and the SMTP username. Example Python snippet to store it interactively:

```python
import keyring
keyring.set_password('EmailUnsubscribeApp-smtp', 'notify@example.com', 'your_smtp_password')
```

The script will try `SMTP_PASSWORD` first, then attempt to read the keyring entry. If both are missing the script will fall back to creating a draft file in `pending_config_notifications/`.

Storing SMTP password with the CLI
- You can also store the SMTP password using the tool's CLI helper which will place the secret in the OS keyring:

```powershell
python .\scripts\email_unsubscribe.py --store-smtp-password
```

This reads `SMTP_PASSWORD` first (if you set it) or prompts interactively, then stores it under the keyring service name `EmailUnsubscribeApp-smtp` with the SMTP username defined in your `config.json`.

Scheduling on Windows (Task Scheduler)
1. Open Task Scheduler → Create Task.
2. On the "Actions" tab create an action that runs PowerShell and executes the helper script or runs the Python command directly.
   - Example action (Program/script): `powershell.exe`
   - Add arguments (replace paths):
```text
-NoProfile -WindowStyle Hidden -Command "& 'C:\Path\To\run_all_accounts.ps1'"
```
3. Set triggers (daily/weekly) and configure "Run whether user is logged on or not". Ensure stored credentials (keyring or env vars) are available to that account.

Files of interest
- `scripts/email_unsubscribe.py` — main script. Look for `load_config()` and `--account`/`--all-accounts` flags.
- `src/tools/auth.py` — credential helpers (env var, keyring, interactive fallback).
- `config.json` — example configuration (accounts, LLM settings, whitelist/blacklist, smtp).

If you want, I can add an example PowerShell Task Scheduler XML export or tailor the README with your exact Python path. 

Quick start
-----------

Install the project in editable (development) mode inside your virtual environment:

```powershell
pip install -e .
```

Run a dry-run collection (no unsubscribe actions):

```powershell
python .\email_unsubscribe.py --email milos@mfaro.com --dry-run --collect-only --with-llm
```

Run the test suite (basic smoke test):

```powershell
pytest -q
```

Project layout
--------------

This repository now uses a src/ layout. The main packages live under:

- `src/tools/` — canonical high-level orchestrator (`core`, `cli`, `auth`) and low-level utilities (imap, llm, notifier, reporting)

When developing locally use editable install to ensure imports resolve correctly:

```powershell
pip install -e .
```
