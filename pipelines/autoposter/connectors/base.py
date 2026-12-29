"""Chiamate HTTP comuni ai connettori: errori classificati, segreti mai nei log."""
from __future__ import annotations

import json
import os
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

SECRET_NAME = re.compile(r"(TOKEN|SECRET|API_KEY|PASSWORD|CLIENT_KEY)$")
_known_secrets: set = set()


class ApiError(RuntimeError):
    """retry: vale la pena riprovare. uncertain: il server potrebbe aver già eseguito la richiesta."""

    def __init__(self, message: str, status: int = 0, retry: bool = False, uncertain: bool = False, code: str = ""):
        super().__init__(mask(message))
        self.status, self.retry, self.uncertain, self.code = status, retry, uncertain, code


def remember_secret(value: str) -> str:
    """Registra un token ottenuto durante l'esecuzione, così mask() lo copre."""
    if value and len(value) >= 8:
        _known_secrets.add(value)
    return value


def mask(text: str) -> str:
    """Toglie i segreti da un testo destinato a log, coda o schermo."""
    text = str(text)
    secrets = _known_secrets | {v for k, v in os.environ.items() if SECRET_NAME.search(k) and len(v) >= 8}
    for secret in sorted(secrets, key=len, reverse=True):
        text = text.replace(secret, "***").replace(urllib.parse.quote(secret, safe=""), "***")
    return re.sub(r"((?:access_token|client_secret|refresh_token|upload_token|key)=)[^&\s\"']+", r"\1***", text)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Un'API non rimanda altrove: seguire un redirect porterebbe il token a un altro host."""

    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def call(method: str, url: str, *, headers=None, params=None, form=None, body=None, data: bytes | None = None, timeout: int = 60, commits: bool = False, accept=()):
    """Esegue la richiesta e restituisce (stato, intestazioni, JSON).

    commits: la richiesta pubblica qualcosa, quindi un timeout lascia l'esito incerto.
    accept: stati non-2xx da restituire invece di sollevare un errore.
    """
    headers = dict(headers or {})
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    if form is not None:
        data = urllib.parse.urlencode({k: v for k, v in form.items() if v is not None}).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json; charset=UTF-8"
    where = f"{method} {urllib.parse.urlsplit(url).hostname}{urllib.parse.urlsplit(url).path}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with _opener.open(req, timeout=timeout) as resp:
            return resp.status, resp.headers, _parse(resp.read())
    except urllib.error.HTTPError as exc:
        parsed = _parse(exc.read())
        if exc.code in accept:
            return exc.code, exc.headers, parsed
        message, code = _reason(parsed)
        raise ApiError(f"{where}: HTTP {exc.code} {message}", exc.code, exc.code in (408, 425, 429) or exc.code >= 500, commits and exc.code >= 500, code) from None
    except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        refused = isinstance(reason, (ConnectionRefusedError, socket.gaierror)) or "Tunnel connection failed" in str(reason)
        raise ApiError(f"{where}: rete non raggiungibile ({reason})", 0, True, commits and not refused) from None


def _parse(raw: bytes):
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {"text": raw[:300].decode(errors="replace")}


def _reason(parsed) -> tuple:
    """Messaggio e codice d'errore nei tre stili: Google, Meta, TikTok."""
    err = parsed.get("error", parsed) if isinstance(parsed, dict) else {}
    if isinstance(err, str):
        return parsed.get("error_description", err), err
    details = err.get("errors") or [{}]
    code = str(details[0].get("reason") or err.get("code") or "")
    return err.get("error_user_msg") or err.get("message") or json.dumps(parsed, ensure_ascii=False)[:200], code


class Connector:
    """Ciclo di vita di un post. save(step, **dati) scrive sul disco prima di ogni passo irreversibile."""

    platform = ""
    required: tuple = ()
    native_schedule = False

    def missing(self) -> list:
        return [k for k in self.required if not os.environ.get(k)]

    def plan(self, item: dict, meta: dict) -> dict:
        """Ciò che verrebbe inviato, senza segreti: è quello che mostra il dry-run."""
        raise NotImplementedError

    def publish(self, item: dict, meta: dict, video: str, save, when=None) -> dict:
        """Restituisce {state: published|scheduled|inbox, remote_id, url}."""
        raise NotImplementedError

    def resolve(self, item: dict) -> dict | None:
        """Dopo un'interruzione: il post è uscito? None se non si può sapere."""
        return None

    def whoami(self) -> str:
        """Chiamata di sola lettura per verificare le credenziali."""
        raise NotImplementedError

    def comments(self, item: dict, known=frozenset()) -> list:
        """Commenti sotto un post: {id, text, likes, replies, at, answered, hidden}. Vuoto se l'API non li dà."""
        return []

    has_insights = False  # l'API dà quota guardata e condivisioni del singolo video?

    def insights(self, item: dict, duration: float) -> dict | None:
        """Numeri del post con i nomi di colonna di import_metrics. None se non sono ancora arrivati."""
        return None

    def find(self, url: str) -> str | None:
        """Id del post dal suo link, per ciò che è stato pubblicato a mano."""
        parts = urllib.parse.urlsplit(url)
        return dict(urllib.parse.parse_qsl(parts.query)).get("v") or parts.path.rstrip("/").rsplit("/", 1)[-1] or None

    def followers(self) -> int | None:
        """Follower dell'account adesso. None se l'API non li dà con i permessi che chiediamo."""
        return None

    def first_comment(self, item: dict, text: str) -> str | None:
        """Primo commento sotto il post. None se l'API non lo permette."""
        return None
