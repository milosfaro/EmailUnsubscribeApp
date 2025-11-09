"""LLM client for Ollama-style endpoints.
"""
from typing import List, Optional
import requests
import re


class OllamaClient:
    def __init__(self, url: str = "http://localhost:11434/api/generate", model: str = "llama3"):
        self.url = url
        self.model = model

    def analyze(self, email_content: str, subject: str, from_addr: str, is_spam_detection: bool = False) -> str:
        try:
            if is_spam_detection:
                prompt = (
                    "You are a spam detection expert. Analyze the following email content and determine if it's spam or not.\n\n"
                    f"Email Details:\nFrom: {from_addr}\nSubject: {subject}\nContent: {email_content[:2000]}\n\n"
                    "Respond with a single integer 0-100 representing the probability that this is spam. Return only the number."
                )
            else:
                prompt = (
                    "You are an email analysis expert. Extract all unsubscribe links from this email.\n\n"
                    f"Email Details:\nFrom: {from_addr}\nSubject: {subject}\nContent: {email_content[:2000]}\n\n"
                    'If there are no unsubscribe links, respond with "NO_UNSUBSCRIBE_LINKS". Otherwise list links one per line prefixed with "LINK:".'
                )

            payload = {"model": self.model, "prompt": prompt, "stream": False}
            resp = requests.post(self.url, json=payload, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("response", "").strip()
            print(f"Ollama API error: {resp.status_code}")
            return ""
        except Exception as exc:
            print(f"Error in Ollama analysis: {exc}")
            return ""

    @staticmethod
    def extract_unsubscribe_links_from_response(response_text: str) -> List[str]:
        links: List[str] = []
        if not response_text:
            return []
        if response_text.strip() == "NO_UNSUBSCRIBE_LINKS":
            return []
        lines = response_text.split("\n")
        for line in lines:
            line = line.strip()
            if line.upper().startswith("LINK:"):
                link = line[5:].strip()
                if link:
                    links.append(link)
            elif line.startswith("http"):
                links.append(line)
        return links

    @staticmethod
    def parse_spam_probability(response_text: str) -> Optional[int]:
        if not response_text:
            return None
        m = re.search(r"(\d{1,3})", response_text)
        if m:
            try:
                v = int(m.group(1))
                return max(0, min(100, v))
            except Exception:
                return None
        txt = response_text.strip().upper()
        if txt.startswith("SPAM"):
            return 100
        if txt.startswith("NOT") or txt.startswith("HAM"):
            return 0
        return None


# backwards-compatible functional API
def analyze_email_with_ollama(email_content: str, subject: str, from_addr: str, ollama_url: str = "http://localhost:11434/api/generate", model_name: str = "llama3", is_spam_detection: bool = False) -> str:
    client = OllamaClient(ollama_url, model_name)
    return client.analyze(email_content, subject, from_addr, is_spam_detection=is_spam_detection)


def extract_unsubscribe_links_from_response(response_text: str) -> List[str]:
    return OllamaClient.extract_unsubscribe_links_from_response(response_text)


def parse_spam_probability(response_text: str) -> Optional[int]:
    return OllamaClient.parse_spam_probability(response_text)
