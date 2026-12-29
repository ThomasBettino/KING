"""Chiamate facoltative a Claude con l'SDK ufficiale (pip install anthropic). Le usano le risposte ai commenti e l'autore degli script.

Si accendono con ANTHROPIC_MODEL in .env; ANTHROPIC_MODEL_LIGHT, se c'è, fa i lavori ripetitivi. Le credenziali le trova l'SDK
(ANTHROPIC_API_KEY o accesso con la CLI ant). Se una chiamata non riesce il motivo finisce in `say` e si va avanti senza.
"""
from __future__ import annotations

import json
import os

MAX_RESUMES = 5  # riprese di una ricerca lunga prima di lasciar perdere
SEARCH = {"type": "web_search_20260318", "name": "web_search", "user_location": {"type": "approximate", "country": "IT", "timezone": "Europe/Rome"}}


def model(light: bool = False) -> str:
    """Modello scelto in .env, "" se Claude è spento."""
    main = os.environ.get("ANTHROPIC_MODEL", "").strip()
    return (light and main and os.environ.get("ANTHROPIC_MODEL_LIGHT", "").strip()) or main


def ask(system: list, messages: list, schema: dict, say, effort: str = "medium", light: bool = False, searches: int = 0, client=None) -> tuple:
    """(dati secondo `schema`, link usciti dalla ricerca web), oppure (None, []).

    Le risposte si aggiungono a `messages`, così chi chiama può proseguire la stessa conversazione."""
    try:
        import anthropic
    except ImportError:
        say("    Claude non usato: manca il pacchetto (pip install anthropic)")
        return None, []
    name = model(light)
    request = {"model": name, "max_tokens": 16000, "system": system, "messages": messages, "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}}}
    if searches:
        request["tools"] = [{**SEARCH, "max_uses": searches}]
    if "haiku" not in name:  # se un filtro rifiuta la richiesta, risponde un altro modello
        request.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    links, again = [], True
    try:
        client = client or anthropic.Anthropic()
        for _ in range(MAX_RESUMES + 2):
            with client.beta.messages.stream(**request) as stream:
                answer = stream.get_final_message()
            if answer.stop_reason == "schema_enforcement_failed" and again:  # quella risposta si butta e si riprova una volta
                again = False
                continue
            messages.append({"role": "assistant", "content": answer.content})
            for block in answer.content:
                if block.type == "web_search_tool_result" and isinstance(block.content, list):
                    links += [found.url for found in block.content]
            if answer.container:
                request["container"] = answer.container.id
            if answer.stop_reason != "pause_turn":
                break
    except anthropic.APIStatusError as exc:
        say(f"    Claude non usato: HTTP {exc.status_code}")
        return None, []
    except anthropic.APIConnectionError:
        say("    Claude non usato: servizio non raggiungibile")
        return None, []
    except (anthropic.AnthropicError, TypeError):  # credenziali mancanti
        say("    Claude non usato: nessuna credenziale trovata dall'SDK")
        return None, []
    if answer.stop_reason != "end_turn":
        say(f"    Claude non usato: risposta interrotta ({answer.stop_reason})")
        return None, []
    try:
        return json.loads([b.text for b in answer.content if b.type == "text"][-1]), links
    except (IndexError, json.JSONDecodeError):
        say("    Claude non usato: risposta non leggibile")
        return None, []


# --- schemi chiusi: ogni oggetto elenca tutti i suoi campi -------------------------

TEXT, NUMBER, WHOLE = {"type": "string"}, {"type": "number"}, {"type": "integer"}


def one_of(*values) -> dict:
    return {"type": "string", "enum": list(values)}


def many(item: dict) -> dict:
    return {"type": "array", "items": item}


def closed(**fields) -> dict:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
