"""IMAP session and helper utilities.

This module provides ImapSession (stateful IMAP connection) and ImapUtils
stateless helpers. This file is the canonical implementation in the src
layout.
"""
from __future__ import annotations

import imaplib
import re
from datetime import datetime, timedelta
from typing import List, Optional


class ImapSession:
    def __init__(self, host: str, email_addr: str, password: str, logger=None):
        self.host = host
        self.email_addr = email_addr
        self.password = password
        self.mail: Optional[imaplib.IMAP4_SSL] = None
        self.logger = logger

    def connect(self) -> bool:
        try:
            self.mail = imaplib.IMAP4_SSL(self.host)
            self.mail.login(self.email_addr, self.password)
            self.mail.select('inbox')
            return True
        except Exception as exc:
            if self.logger:
                self.logger.error('IMAP login failed: %s', exc)
            else:
                print('IMAP login failed:', exc)
            return False

    def search_since(self, days: int = 7) -> List[bytes]:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        start_date_str = start_date.strftime("%d-%b-%Y")
        end_date_str = end_date.strftime("%d-%b-%Y")
        criteria = f'(SINCE {start_date_str} BEFORE {end_date_str})'
        status, messages = self.mail.search(None, criteria)
        if status != 'OK':
            return []
        return messages[0].split()

    def fetch_message(self, msg_id: bytes):
        status, msg_data = self.mail.fetch(msg_id, '(RFC822)')
        if status != 'OK':
            return None
        import email as _email

        return _email.message_from_bytes(msg_data[0][1])

    def logout(self) -> None:
        try:
            if self.mail:
                self.mail.close()
                self.mail.logout()
        except Exception:
            pass


class ImapUtils:
    @staticmethod
    def get_email_content(msg) -> str:
        content = ""
        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype == "text/plain":
                    try:
                        content += part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except Exception:
                        content += part.get_payload(decode=True).decode('latin-1', errors='ignore')
                elif ctype == "text/html":
                    try:
                        content += part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except Exception:
                        content += part.get_payload(decode=True).decode('latin-1', errors='ignore')
        else:
            try:
                content = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            except Exception:
                content = msg.get_payload(decode=True).decode('latin-1', errors='ignore')
        return content

    @staticmethod
    def get_unsubscribe_links(headers) -> List[str]:
        unsubscribe_links: List[str] = []
        for key, value in headers.items():
            if key.lower() in ['list-unsubscribe', 'unsubscribe']:
                if isinstance(value, str):
                    urls = re.findall(
                        r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
                        value,
                    )
                    unsubscribe_links.extend(urls)
        return unsubscribe_links

    @staticmethod
    def send_unsubscribe_request(unsubscribe_links: List[str]) -> None:
        print(f"Attempting to unsubscribe from {len(unsubscribe_links)} links")
        for i, link in enumerate(unsubscribe_links, 1):
            try:
                print(f"Sending unsubscribe request {i}/{len(unsubscribe_links)} to: {link}")
                print(f"  Would send request to: {link}")
            except Exception as exc:
                print(f"  Failed to unsubscribe from {link}: {str(exc)}")


# Module-level helpers
def ImapSessionFactory(host: str, email_addr: str, password: str, logger=None) -> ImapSession:
    return ImapSession(host, email_addr, password, logger=logger)


def get_email_content(msg) -> str:
    return ImapUtils.get_email_content(msg)


def get_unsubscribe_links(headers) -> List[str]:
    return ImapUtils.get_unsubscribe_links(headers)


def send_unsubscribe_request(links: List[str]) -> None:
    return ImapUtils.send_unsubscribe_request(links)
