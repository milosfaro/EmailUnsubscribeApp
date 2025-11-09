"""Reporting utilities for email grouping, normalization and interactive prompts."""
from typing import List


class Reporter:
    @staticmethod
    def normalize_address(raw_from: str) -> str:
        from email.utils import parseaddr

        name, addr = parseaddr(raw_from or '')
        return addr.lower()

    @staticmethod
    def in_list(addr: str, lst: List[str]) -> bool:
        if not addr:
            return False
        addr = addr.lower()
        domain = addr.split('@')[-1] if '@' in addr else ''
        for item in lst or []:
            it = item.lower()
            if it == addr or (domain and it == domain):
                return True
        return False

    @staticmethod
    def group_emails_by_domain(email_list: List[dict]) -> dict:
        domain_groups = {}
        for email_info in email_list:
            from_addr = Reporter._get(email_info, 'from') or Reporter._get(email_info, 'from_addr') or ''
            if '@' in from_addr:
                domain = from_addr.split('@')[1]
            else:
                domain = 'unknown'
            domain_groups.setdefault(domain, []).append(email_info)
        return domain_groups

    @staticmethod
    def print_dry_run_report(email_list: List[dict]) -> None:
        print("\n" + "=" * 80)
        print("DRY RUN REPORT - EMAILS GROUPED BY DOMAIN")
        print("=" * 80)
        domain_groups = Reporter.group_emails_by_domain(email_list)
        total_emails = len(email_list)
        spam_count = sum(1 for email in email_list if Reporter._get(email, 'is_spam'))
        print(f"Total emails processed: {total_emails}")
        print(f"Spam emails detected: {spam_count}")
        print(f"Non-spam emails: {total_emails - spam_count}")
        print()
        for domain, emails in domain_groups.items():
            print(f"\nDOMAIN: {domain}")
            print("-" * 50)
            spam_in_domain = sum(1 for email in emails if Reporter._get(email, 'is_spam'))
            print(f"Emails from this domain: {len(emails)}")
            print(f"Spam emails in this domain: {spam_in_domain}")
            for i, email_info in enumerate(emails, 1):
                from_display = Reporter._get(email_info, 'from') or Reporter._get(email_info, 'from_addr')
                subject = Reporter._get(email_info, 'subject')
                print(f"  {i}. From: {from_display}")
                print(f"     Subject: {subject}")
                spam_score = Reporter._get(email_info, 'spam_score')
                if spam_score is not None:
                    print(f"     Spam score: {spam_score}%")
                else:
                    print(f"     Spam: {'YES' if Reporter._get(email_info, 'is_spam') else 'NO'}")
                unsub_links = Reporter._get(email_info, 'unsubscribe_links') or []
                if Reporter._get(email_info, 'is_spam') or unsub_links:
                    print("     Recommendation: UNsubscribe (spam or has unsubscribe links)")
                else:
                    print("     Recommendation: No immediate action needed")
                if unsub_links:
                    print("     Unsubscribe links found:")
                    for link in unsub_links[:2]:
                        print(f"       - {link}")
                    if len(unsub_links) > 2:
                        print(f"       ... and {len(unsub_links) - 2} more")
                print()

    @staticmethod
    def confirm_unsubscribe(email_info: dict, unsubscribe_links: List[str]) -> bool:
        print("\n" + "=" * 60)
        print("EMAIL DETAIL")
        print("=" * 60)
        print(f"From: {Reporter._get(email_info, 'from') or Reporter._get(email_info, 'from_addr')}")
        print(f"Subject: {Reporter._get(email_info, 'subject')}")
        print(f"Date: {Reporter._get(email_info, 'date')}")
        print(f"Spam Detection: {'SPAM' if Reporter._get(email_info, 'is_spam') else 'NOT SPAM'}")
        if unsubscribe_links:
            print("Unsubscribe links found:")
            for i, link in enumerate(unsubscribe_links, 1):
                print(f"  {i}. {link}")
        else:
            print("No unsubscribe links found in email headers")
        print("-" * 60)
        if Reporter._get(email_info, 'is_spam'):
            response = input("This email is detected as spam. Do you want to unsubscribe? (y/n): ")
            return response.lower() in ['y', 'yes']
        print("This email is not detected as spam.")
        return False

    @staticmethod
    def _get(email_info, key, default=None):
        """Safe getter that supports dict-like and object-like email_info."""
        try:
            if email_info is None:
                return default
            if isinstance(email_info, dict):
                return email_info.get(key, default)
            # dataclass or object with attributes
            if hasattr(email_info, 'get'):
                # try dict-like get
                try:
                    return email_info.get(key, default)
                except Exception:
                    pass
            if hasattr(email_info, key):
                return getattr(email_info, key)
            if hasattr(email_info, '__dict__') and key in email_info.__dict__:
                return email_info.__dict__.get(key, default)
        except Exception:
            pass
        return default


# Module-level wrappers
def normalize_address(raw_from: str) -> str:
    return Reporter.normalize_address(raw_from)


def in_list(addr: str, lst: List[str]) -> bool:
    return Reporter.in_list(addr, lst)


def group_emails_by_domain(email_list: list) -> dict:
    return Reporter.group_emails_by_domain(email_list)


def print_dry_run_report(email_list: list) -> None:
    return Reporter.print_dry_run_report(email_list)


def confirm_unsubscribe(email_info, unsubscribe_links: list) -> bool:
    return Reporter.confirm_unsubscribe(email_info, unsubscribe_links)
