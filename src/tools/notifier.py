"""NotificationService implementation for src layout."""
from typing import List
import os
import ssl
import smtplib
from email.message import EmailMessage

from tools.auth import get_smtp_password


class NotificationService:
    def __init__(self) -> None:
        pass

    def draft_config_notification(self, account_name: str, runtime_email: str, unknown_senders: List[dict]) -> None:
        os.makedirs('pending_config_notifications', exist_ok=True)
        fname = f"pending_config_notifications/{account_name or runtime_email}_notify.txt"
        lines: List[str] = []
        lines.append(f"To: {runtime_email}")
        lines.append("Subject: Action needed — unknown email senders for unsubscribe decisions")
        lines.append("")
        lines.append(
            "The following senders were found but are not present in your whitelist/blacklist in config.json.\n"
            "Please update config.json to include them under \"whitelist\" or \"blacklist\" with the desired action.\n"
        )
        for s in unknown_senders:
            lines.append(f"- {s['from']} (detected spam probability: {s.get('spam_score')})")
            if s.get('unsubscribe_links'):
                for link in s['unsubscribe_links'][:3]:
                    lines.append(f"    link: {link}")
                if len(s['unsubscribe_links']) > 3:
                    lines.append(f"    ... and {len(s['unsubscribe_links'])-3} more links")
        lines.append("")
        lines.append("Edit config.json example schema: see .github/copilot-instructions.md")
        with open(fname, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(f"Drafted config notification to: {fname}")

    def send_config_notification_via_smtp(self, smtp_conf: dict, runtime_email: str, unknown_senders: List[dict]) -> bool:
        if not smtp_conf:
            return False
        host = smtp_conf.get('host')
        port = smtp_conf.get('port', 587)
        username = smtp_conf.get('username')
        use_tls = smtp_conf.get('use_tls', True)
        if not host or not username:
            return False

        msg = EmailMessage()
        msg['From'] = username
        msg['To'] = runtime_email
        msg['Subject'] = 'Action needed — unknown email senders for unsubscribe decisions'
        body_lines: List[str] = []
        body_lines.append('The following senders were found but are not present in your whitelist/blacklist in config.json.')
        body_lines.append('Please update config.json to include them under "whitelist" or "blacklist" with the desired action.')
        body_lines.append('')
        for s in unknown_senders:
            body_lines.append(f"- {s['from']} (detected spam probability: {s.get('spam_score')})")
            if s.get('unsubscribe_links'):
                for link in s['unsubscribe_links'][:3]:
                    body_lines.append(f"    link: {link}")
                if len(s['unsubscribe_links']) > 3:
                    body_lines.append(f"    ... and {len(s['unsubscribe_links'])-3} more links")
        msg.set_content('\n'.join(body_lines))

        try:
            smtp_password = get_smtp_password(username)
        except Exception:
            smtp_password = None

        try:
            if use_tls:
                context = ssl.create_default_context()
                with smtplib.SMTP(host, port, timeout=30) as server:
                    server.starttls(context=context)
                    if smtp_password:
                        server.login(username, smtp_password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(host, port, timeout=30) as server:
                    if smtp_password:
                        server.login(username, smtp_password)
                    server.send_message(msg)
            print(f"Sent notification to {runtime_email} via SMTP {host}:{port}")
            return True
        except Exception as exc:  # pragma: no cover - external network
            print(f"Failed to send SMTP notification: {exc}")
            return False


# Backwards-compatible wrappers
_NOTIFIER = NotificationService()


def draft_config_notification(account_name: str, runtime_email: str, unknown_senders: List[dict]):
    return _NOTIFIER.draft_config_notification(account_name, runtime_email, unknown_senders)


def send_config_notification_via_smtp(smtp_conf: dict, runtime_email: str, unknown_senders: List[dict]) -> bool:
    return _NOTIFIER.send_config_notification_via_smtp(smtp_conf, runtime_email, unknown_senders)
