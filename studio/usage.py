"""Quanto o painel usa do Gemini por dia: só números, nunca perguntas, respostas ou nomes."""

import json
import time
from pathlib import Path

from faces import Problem
import store

DAYS = 31
KINDS = ("text", "image", "request", "listen", "speech")
FIELDS = ("calls", "input", "output")


def kind(body):
    """O que foi a chamada, pelo formato do pedido."""
    options = body.get("generationConfig", {})
    parts = [p for c in body.get("contents", []) for p in c.get("parts", [])]
    media = {p["inline_data"]["mime_type"].split("/")[0] for p in parts if "inline_data" in p}
    if "responseModalities" in options:
        return "speech"
    if "responseSchema" in options:
        return "request"
    return "listen" if "audio" in media else "image" if "image" in media else "text"


class Meter:
    def __init__(self, path: Path):
        self.path, self.days = path, {}
        try:
            found = json.loads(path.read_text("utf8"))
            self.days = {str(d): dict(v) for d, v in found.items()} if isinstance(found, dict) else {}
        except (OSError, ValueError, TypeError):
            pass

    def add(self, name, answer, today=""):
        """Nunca impede a conversa: um erro aqui só deixa de contar."""
        try:
            day = self.days.setdefault(today or time.strftime("%Y-%m-%d"), {})
            used = answer.get("usageMetadata") or {}
            row = day.setdefault(name, dict.fromkeys(FIELDS, 0))
            row["calls"] += 1
            row["input"] += int(used.get("promptTokenCount") or 0) + int(used.get("toolUsePromptTokenCount") or 0)
            row["output"] += int(used.get("candidatesTokenCount") or 0) + int(used.get("thoughtsTokenCount") or 0)
            grounded = (answer.get("candidates") or [{}])[0].get("groundingMetadata") or {}
            day["searches"] = day.get("searches", 0) + len(grounded.get("webSearchQueries") or [])
            self.days = dict(sorted(self.days.items())[-DAYS:])
            store.write(self.path, json.dumps(self.days).encode())
        except (OSError, ValueError, TypeError, AttributeError, KeyError, Problem):
            pass

    def summary(self, today=""):
        today = today or time.strftime("%Y-%m-%d")
        month = [v for d, v in self.days.items() if d[:7] == today[:7]]

        def total(days):
            kinds = {k: {f: sum(d.get(k, {}).get(f, 0) for d in days) for f in FIELDS} for k in KINDS}
            return dict(kinds=kinds, searches=sum(d.get("searches", 0) for d in days))

        return dict(today=total([self.days.get(today, {})]), month=total(month))
