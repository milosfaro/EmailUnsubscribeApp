from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional

from . import auth
import tools.imap_client as imap_helper
import tools.llm as ollama
import tools.notifier as notify
import tools.reporting as utils


logger = logging.getLogger(__name__)


@dataclass
class EmailInfo:
    id: str
    from_addr: str
    subject: str
    date: str
    content: str
    is_spam: bool = False
    spam_score: Optional[int] = None
    unsubscribe_links: List[str] = field(default_factory=list)


class AuthManager:
    def __init__(self, service: str = "EmailUnsubscribeApp"):
        self.service = service

    def get_email_password(self, email_addr: str) -> Optional[str]:
        return auth.get_password(email_addr)

    def store_email_password(self, email_addr: str, password: str) -> bool:
        return auth.store_password_in_keyring(email_addr, password, service=self.service)

    def get_smtp_password(self, username: str) -> Optional[str]:
        return auth.get_smtp_password(username)

    def store_smtp_password(self, username: str, password: str) -> bool:
        return auth.store_smtp_password(username, password)


class OllamaClient:
    def __init__(self, url: str = "http://localhost:11434/api/generate", model: str = "llama3"):
        self.url = url
        self.model = model
        self._api = ollama.OllamaClient(url, model)

    def detect_spam(self, content: str, subject: str, from_addr: str) -> Optional[int]:
        resp = self._api.analyze(content, subject, from_addr, is_spam_detection=True)
        return self._api.parse_spam_probability(resp)

    def extract_unsubscribe_links(self, content: str, subject: str, from_addr: str) -> List[str]:
        resp = self._api.analyze(content, subject, from_addr, is_spam_detection=False)
        return self._api.extract_unsubscribe_links_from_response(resp)


class SMTPNotifier:
    def __init__(self, auth_manager: AuthManager):
        self.auth = auth_manager
        self._notifier = notify.NotificationService()

    def send_or_draft(self, smtp_conf: dict, runtime_email: str, unknown_senders: List[dict]) -> bool:
        sent = False
        if smtp_conf:
            sent = self._notifier.send_config_notification_via_smtp(smtp_conf, runtime_email, unknown_senders)
        if not sent:
            self._notifier.draft_config_notification(smtp_conf.get('username') if smtp_conf else None, runtime_email, unknown_senders)
        return sent


class AccountProcessor:
    def __init__(self, account_conf: dict, config: dict, auth_manager: AuthManager, ollama_client: OllamaClient, logger: logging.Logger = logger):
        self.account_conf = account_conf or {}
        self.config = config or {}
        self.auth = auth_manager
        self.ollama = ollama_client
        self.logger = logger
        self.reporter = utils.Reporter()
        self.notifier = notify.NotificationService()

    def collect_emails(self, days: int = 7, use_llm: bool = True) -> List[EmailInfo]:
        email_addr = self.account_conf.get('email')
        imap_host = self.account_conf.get('imap') or self.config.get('imap') or 'imap.mfaro.com'
        pw = self.auth.get_email_password(email_addr)
        if not pw:
            self.logger.error('No password for %s', email_addr)
            return []

        imapc = imap_helper.ImapSession(imap_host, email_addr, pw, logger=self.logger)
        if not imapc.connect():
            self.logger.error('Failed to connect IMAP for %s', email_addr)
            return []

        try:
            ids = imapc.search_since(days)
            processed = []
            for mid in ids:
                msg = imapc.fetch_message(mid)
                if not msg:
                    continue
                subject = msg.get('Subject', '')
                from_hdr = msg.get('From', '')
                date = msg.get('Date', '')
                content = imap_helper.get_email_content(msg)

                spam_score = None
                if use_llm:
                    try:
                        spam_score = self.ollama.detect_spam(content, subject, from_hdr)
                    except Exception:
                        spam_score = None
                if spam_score is None:
                    spam_score = 100 if 'viagra' in content.lower() or 'lottery' in content.lower() else 0
                is_spam = spam_score >= (self.config.get('settings', {}).get('spam_threshold', 50))

                unsubscribe_links = []
                if use_llm:
                    try:
                        unsubscribe_links = self.ollama.extract_unsubscribe_links(content, subject, from_hdr)
                    except Exception:
                        unsubscribe_links = []
                header_links = imap_helper.get_unsubscribe_links(msg)
                unsubscribe_links.extend(header_links)
                unsubscribe_links = list(set(unsubscribe_links))

                ei = EmailInfo(id=mid.decode() if isinstance(mid, bytes) else str(mid), from_addr=from_hdr, subject=subject, date=date, content=content, is_spam=is_spam, spam_score=spam_score, unsubscribe_links=unsubscribe_links)
                processed.append(ei)
            return processed
        finally:
            imapc.logout()

    def run(self, dry_run: bool = True, use_llm: bool = True, collect_only: bool = True, select_interactive: bool = False):
        email_addr = self.account_conf.get('email')
        processed = self.collect_emails(days=7, use_llm=use_llm)
        if dry_run or collect_only:
            self.reporter.print_dry_run_report(processed)

        if collect_only and select_interactive:
            flat = processed
            for i, e in enumerate(flat, 1):
                print(f"{i}. {e.from_addr} - {e.subject} (spam score: {e.spam_score}%)")
            sel = input('Enter comma-separated numbers to unsubscribe (or empty to skip): ')
            if sel.strip():
                idxs = []
                for part in sel.split(','):
                    try:
                        idx = int(part.strip())
                        idxs.append(idx-1)
                    except Exception:
                        continue
                unknown = []
                runtime_whitelist = self.account_conf.get('whitelist') or self.config.get('whitelist') or []
                runtime_blacklist = self.account_conf.get('blacklist') or self.config.get('blacklist') or []
                for idx in idxs:
                    if idx < 0 or idx >= len(flat):
                        continue
                    e = flat[idx]
                    addr = self.reporter.normalize_address(e.from_addr)
                    if self.reporter.in_list(addr, runtime_whitelist):
                        print(f"Skipping {addr} — in whitelist")
                        continue
                    if self.reporter.in_list(addr, runtime_blacklist):
                        print(f"Auto-unsubscribing {addr} — in blacklist")
                        if not dry_run:
                            imap_helper.send_unsubscribe_request(e.unsubscribe_links)
                        continue
                    if self.reporter.confirm_unsubscribe(e, e.unsubscribe_links):
                        if not dry_run:
                            imap_helper.send_unsubscribe_request(e.unsubscribe_links)
                    else:
                        unknown.append({'from': e.from_addr, 'spam_score': e.spam_score, 'unsubscribe_links': e.unsubscribe_links})

                if unknown:
                    smtp_conf = self.account_conf.get('smtp') or self.config.get('smtp')
                    sent = False
                    if smtp_conf:
                        sent = self.notifier.send_config_notification_via_smtp(smtp_conf, email_addr, unknown)
                    if not sent:
                        self.notifier.draft_config_notification(self.account_conf.get('name'), email_addr, unknown)
