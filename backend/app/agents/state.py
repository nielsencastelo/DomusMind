from typing import TypedDict

from app.core.auth import Principal


class AgentState(TypedDict, total=False):
    # Input
    session_id: str
    user_input: str
    no_memory: bool  # shared terminals never receive stored memories
    person: Principal | None  # who is signed in, if anyone
    facts: list[tuple]  # (id, version) of the personal facts shown to the model
    shortcut: tuple[str, str] | None  # (room, on|off) read by fixed rules

    # Routing
    intent: str  # visao | pesquisa | luz | sair | outro

    # Context gathered by specialized agents
    vision_context: str | None
    search_results: str | None
    ha_result: str | None
    memory_context: str | None

    # Short-term context from Redis (list of {role, content})
    short_term_history: list[dict]

    # Output
    final_response: str | None
    provider_used: str

    # Optional error propagation
    error: str | None
