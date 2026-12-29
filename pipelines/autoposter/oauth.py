"""Accesso una volta sola: apre il consenso ufficiale e salva il token in .env.

    python3 -m pipelines.autoposter accesso youtube | tiktok | instagram
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import os
import secrets
import urllib.parse
import webbrowser

from pipelines import common as c
from pipelines.autoposter.connectors.base import ApiError, call
from pipelines.autoposter.connectors.instagram import Instagram

PORT = 8723
REDIRECT = f"http://127.0.0.1:{PORT}/callback/"
YOUTUBE_SCOPES = " ".join("https://www.googleapis.com/auth/" + s for s in ("youtube.upload", "youtube.force-ssl", "yt-analytics.readonly"))
TIKTOK_SCOPES = "user.info.basic,video.upload,video.publish"


def save_env(name: str, value: str) -> None:
    """Scrive una chiave in .env senza toccare le altre. Il valore non viene mai stampato."""
    path = c.P.env
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    row, done = f"{name}={value}", False
    for i, line in enumerate(lines):
        if line.split("=", 1)[0].strip() == name:
            lines[i], done = row, True
    c.write_text(path, "\n".join(lines if done else [*lines, row]) + "\n")
    os.chmod(path, 0o600)
    os.environ[name] = value


def _wait_code(url: str, state: str) -> str:
    """Server locale che riceve il codice di ritorno dal browser."""
    got = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            if "code" in query or "error" in query:
                got.update({k: v[0] for k, v in query.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("Fatto, puoi chiudere questa pagina.".encode())

        def log_message(self, *args):  # il codice non deve finire sul terminale
            pass

    with http.server.HTTPServer(("127.0.0.1", PORT), Handler) as server:
        print(f"Apri questo indirizzo e dai il consenso:\n\n{url}\n")
        webbrowser.open(url)
        while not got:
            server.handle_request()
    if got.get("state") != state:
        raise ApiError("risposta non valida: riprova")
    if "code" not in got:
        raise ApiError(f"consenso negato: {got.get('error_description') or got.get('error')}")
    return got["code"]


def _need(*names) -> None:
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise ApiError(f"prima scrivi in .env: {', '.join(missing)}")


def youtube() -> str:
    _need("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET")
    state, verifier = secrets.token_urlsafe(16), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    query = {"client_id": os.environ["YOUTUBE_CLIENT_ID"], "redirect_uri": REDIRECT, "response_type": "code", "scope": YOUTUBE_SCOPES, "access_type": "offline", "prompt": "consent", "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
    code = _wait_code("https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(query), state)
    form = {"client_id": query["client_id"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"], "code": code, "code_verifier": verifier, "grant_type": "authorization_code", "redirect_uri": REDIRECT}
    _, _, data = call("POST", "https://oauth2.googleapis.com/token", form=form)
    save_env("YOUTUBE_REFRESH_TOKEN", data["refresh_token"])
    return "YOUTUBE_REFRESH_TOKEN salvato in .env"


def tiktok() -> str:
    _need("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET")
    state, verifier = secrets.token_urlsafe(16), secrets.token_urlsafe(48)
    challenge = hashlib.sha256(verifier.encode()).hexdigest()  # TikTok vuole l'impronta in esadecimale, non base64
    query = {"client_key": os.environ["TIKTOK_CLIENT_KEY"], "scope": TIKTOK_SCOPES, "response_type": "code", "redirect_uri": REDIRECT, "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
    code = _wait_code("https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(query), state)
    form = {"client_key": query["client_key"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"], "code": code, "grant_type": "authorization_code", "redirect_uri": REDIRECT, "code_verifier": verifier}
    _, _, data = call("POST", "https://open.tiktokapis.com/v2/oauth/token/", form=form)
    if "refresh_token" not in data:
        raise ApiError(f"TikTok: {data.get('error_description') or data.get('error')}")
    save_env("TIKTOK_REFRESH_TOKEN", data["refresh_token"])
    return "TIKTOK_REFRESH_TOKEN salvato in .env"


def instagram() -> str:
    _need("META_ACCESS_TOKEN")
    api = Instagram()
    _, _, data = call("GET", f"{api.api}/me/accounts", params={"fields": "name,instagram_business_account{id,username}", "limit": 50}, headers=api.headers())
    found = [(p["name"], p["instagram_business_account"]) for p in data.get("data", []) if p.get("instagram_business_account")]
    if not found:
        raise ApiError("nessun account Instagram professionale collegato alle Pagine di questo token")
    if len(found) > 1:
        rows = "\n".join(f"  {ig['id']}  @{ig.get('username', '?')}  (Pagina {name})" for name, ig in found)
        return f"Più account collegati: scrivi in .env l'IG_USER_ID giusto\n{rows}"
    save_env("IG_USER_ID", found[0][1]["id"])
    return f"IG_USER_ID di @{found[0][1].get('username', '?')} salvato in .env"


LOGIN = {"youtube": youtube, "tiktok": tiktok, "instagram": instagram}
