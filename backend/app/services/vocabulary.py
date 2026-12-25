"""Nomes da casa para ajudar a transcrição, e o filtro de trechos que não são fala."""

from collections.abc import Iterable

LIMIT = 40


def hotwords(names: Iterable[str]) -> str | None:
    """Lista curta para o faster-whisper. Só nomes do cadastro: não entram pessoas, memórias nem eventos."""
    chosen = list(dict.fromkeys(" ".join(n.replace("_", " ").split())[:60] for n in names if n and n.strip()))[:LIMIT]
    return ", ".join(chosen) or None


def reliable(segment) -> bool:
    """Descarta o que o modelo inventa em silêncio ou ruído."""
    return not (segment.no_speech_prob > 0.6 and segment.avg_logprob < -0.7) and segment.avg_logprob > -1.5
