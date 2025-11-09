import json
import argparse
import os
import sys
import getpass
from pathlib import Path

# Ensure the repository `src/` folder is importable when running this script
_REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
_SRC = os.path.join(_REPO_ROOT, 'src')
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from tools.core import AccountProcessor, AuthManager, OllamaClient
import logging


def load_config(config_path: str = "config.json"):
    """Load optional config.json from repo root.

    Returns parsed dict or None if file does not exist or fails to parse.
    Expected schema (example in .github/copilot-instructions.md):
      {
        "accounts": [ { "name": "personal", "email": "milos@...", "imap": "imap...", "use_local_llm": true } ],
        "ollama": { "url": "http://localhost:11434/api/generate", "model": "llama3" }
      }
    """
    p = Path(config_path)
    if not p.exists():
        return None
    try:
        with p.open('r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def find_account(config: dict, account_name: str):
    if not config or 'accounts' not in config:
        return None
    for acct in config.get('accounts', []):
        if acct.get('name') == account_name:
            return acct
    return None





if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    logger = logging.getLogger('email_unsubscribe')
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Email Spam Detector with Ollama')
    parser.add_argument('--dry-run', action='store_true', help='Show analysis without taking action')
    parser.add_argument('--email', default='milos@mfaro.com', help='Email address to use (overrides hard-coded default)')
    parser.add_argument('--imap-host', default='imap.mfaro.com', help='IMAP server host')
    parser.add_argument('--store-password', action='store_true', help='Interactively store the password into the OS keyring for future non-interactive runs')
    parser.add_argument('--store-smtp-password', action='store_true', help='Interactively store SMTP password into the OS keyring for SMTP notifications')
    parser.add_argument('--account', help='Account name from config.json to use (optional)')
    parser.add_argument('--collect-only', action='store_true', help='Collect emails and show grouped report only (no unsubscribe actions).')
    parser.add_argument('--with-llm', action='store_true', help='Enable LLM calls during collection (spam scoring and link extraction).')
    parser.add_argument('--select', action='store_true', help='After collecting, allow interactive selection of emails to unsubscribe')
    parser.add_argument('--all-accounts', action='store_true', help='Process all accounts listed in config.json (overrides --email)')
    args = parser.parse_args()

    # Load optional config.json and resolve account/overrides
    config = load_config()
    account_conf = find_account(config, args.account) if args.account else None

    # Resolve runtime email/imap host (priority: account config -> CLI args -> defaults)
    runtime_email = (account_conf.get('email') if account_conf and account_conf.get('email') else args.email)
    runtime_imap = (account_conf.get('imap') if account_conf and account_conf.get('imap') else args.imap_host)

    # If user asked to process all accounts, iterate them
    auth_mgr = AuthManager()
    ollama_client = OllamaClient()
    if args.all_accounts:
        if not config or 'accounts' not in config:
            logger.error('No config.json with accounts found; cannot --all-accounts')
        else:
            for acct in config.get('accounts', []):
                acct_email = acct.get('email')
                logger.info('Processing account: %s (%s)', acct.get('name'), acct_email)
                if args.store_password:
                    pw = auth_mgr.get_email_password(acct_email)
                    if pw:
                        if auth_mgr.store_email_password(acct_email, pw):
                            logger.info('Password stored in keyring for %s', acct_email)
                if args.store_smtp_password:
                    smtp_conf = acct.get('smtp') or config.get('smtp')
                    if smtp_conf and smtp_conf.get('username'):
                        smtp_user = smtp_conf.get('username')
                        smtp_pw = os.getenv('SMTP_PASSWORD')
                        if not smtp_pw:
                            smtp_pw = getpass.getpass(f"Enter SMTP password for {smtp_user}: ")
                        auth_mgr.store_smtp_password(smtp_user, smtp_pw)

                proc = AccountProcessor(acct, config, auth_mgr, ollama_client)
                proc.run(dry_run=args.dry_run, use_llm=args.with_llm, collect_only=args.collect_only, select_interactive=args.select)
    else:
        # Single account flow
        acct_conf = find_account(config, args.account) if args.account else None
        runtime_email = (acct_conf.get('email') if acct_conf and acct_conf.get('email') else args.email)
        if args.store_password:
            pw = auth_mgr.get_email_password(runtime_email)
            if pw and auth_mgr.store_email_password(runtime_email, pw):
                logger.info('Password stored in keyring for %s', runtime_email)

        if args.store_smtp_password:
            acct_conf = acct_conf or {}
            smtp_conf = acct_conf.get('smtp') or config.get('smtp')
            if smtp_conf and smtp_conf.get('username'):
                smtp_user = smtp_conf.get('username')
                smtp_pw = os.getenv('SMTP_PASSWORD')
                if not smtp_pw:
                    smtp_pw = getpass.getpass(f"Enter SMTP password for {smtp_user}: ")
                auth_mgr.store_smtp_password(smtp_user, smtp_pw)

        # Process one account (either from config or CLI specified email)
        account_cfg = acct_conf or {'email': args.email, 'imap': args.imap_host}
        proc = AccountProcessor(account_cfg, config, auth_mgr, ollama_client)
        proc.run(dry_run=args.dry_run, use_llm=args.with_llm, collect_only=args.collect_only, select_interactive=args.select)
