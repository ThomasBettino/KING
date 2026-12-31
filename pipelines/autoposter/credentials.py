"""Chiavi necessarie, dove prenderle, controllo. È la fonte di .env.example."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from pipelines import common as c
from pipelines.autoposter.connectors import CONNECTORS
from pipelines.autoposter.connectors.base import ApiError, mask


@dataclass
class Key:
    name: str
    help: str
    default: str = ""
    required: bool = False


@dataclass
class Group:
    id: str
    title: str
    keys: list
    steps: list = field(default_factory=list)


GROUPS = [
    Group(
        "modalita",
        "Modalità",
        [
            Key("DRY_RUN", "true = mostra che cosa pubblicherebbe, senza inviare niente. false = pubblica davvero.", "true"),
            Key("AUTOPOST_PLATFORMS", "Piattaforme attive in live, separate da virgola: si può partire da una sola.", "youtube,instagram,tiktok"),
            Key("REQUIRE_APPROVAL", "true = ogni post aspetta «python3 -m pipelines.autoposter approva domani».", "false"),
            Key("COMMUNITY_REPLIES", "Risposte ai commenti in live: auto, revisione (le propone e aspetta) oppure off.", "auto"),
        ],
    ),
    Group(
        "youtube",
        "YouTube Data API v3",
        [
            Key("YOUTUBE_CLIENT_ID", "ID client OAuth di tipo «App desktop».", required=True),
            Key("YOUTUBE_CLIENT_SECRET", "Secret dello stesso client.", required=True),
            Key("YOUTUBE_REFRESH_TOKEN", "Non si scrive a mano: lo salva qui «python3 -m pipelines.autoposter accesso youtube».", required=True),
        ],
        [
            "console.cloud.google.com: crea un progetto e abilita «YouTube Data API v3» e «YouTube Analytics API».",
            "Schermata consenso OAuth: tipo Esterno, poi «Pubblica app» (servono homepage e privacy policy). In modalità test il token scade dopo 7 giorni.",
            "Credenziali: crea un ID client OAuth «App desktop» e copia ID e secret.",
            "python3 -m pipelines.autoposter accesso youtube",
        ],
    ),
    Group(
        "instagram",
        "Instagram Graph API (Meta)",
        [
            Key("META_ACCESS_TOKEN", "Token di un Utente di sistema (Business Suite), con instagram_basic, instagram_content_publish, instagram_manage_comments, instagram_manage_insights, pages_show_list, pages_read_engagement.", required=True),
            Key("IG_USER_ID", "ID numerico dell'account: lo trova e lo salva qui «python3 -m pipelines.autoposter accesso instagram».", required=True),
            Key("MEDIA_PUBLIC_BASE_URL", "Facoltativa: indirizzo pubblico di media_ready, per usare cover.jpg. Senza, la copertina è un fotogramma dell'hook."),
        ],
        [
            "Account Instagram professionale (Creator o Business) collegato a una Pagina Facebook.",
            "developers.facebook.com: crea un'app di tipo Business con il caso d'uso «Gestisci messaggi e contenuti su Instagram».",
            "business.facebook.com, Impostazioni, Utenti di sistema: crea l'utente, assegna Pagina e account Instagram, genera il token.",
            "python3 -m pipelines.autoposter accesso instagram. Per il tuo account non serve App Review.",
        ],
    ),
    Group(
        "tiktok",
        "TikTok Content Posting API",
        [
            Key("TIKTOK_CLIENT_KEY", "Client key dell'app.", required=True),
            Key("TIKTOK_CLIENT_SECRET", "Client secret dell'app.", required=True),
            Key("TIKTOK_REFRESH_TOKEN", "Non si scrive a mano: lo salva qui «python3 -m pipelines.autoposter accesso tiktok».", required=True),
            Key("TIKTOK_MODE", "inbox = il video arriva nelle bozze dell'app TikTok. direct = pubblica da solo, solo dopo la verifica di TikTok.", "inbox"),
            Key("TIKTOK_PRIVACY_LEVEL", "Solo per direct: PUBLIC_TO_EVERYONE. Le regole di TikTok vogliono che la scelga tu, quindi non ha un valore preimpostato."),
        ],
        [
            "developers.tiktok.com: crea l'app e aggiungi Login Kit e Content Posting API.",
            "Scope: user.info.basic, video.upload e video.publish. Indirizzo di ritorno (desktop): http://127.0.0.1:8723/callback/",
            "Invia l'app alla verifica (audit): finché non passa, i video pubblicati da API restano privati.",
            "python3 -m pipelines.autoposter accesso tiktok",
        ],
    ),
    Group(
        "voce",
        "Voce narrante (quella scelta è scritta in growth/library/presets.json)",
        [
            Key("ELEVENLABS_API_KEY", "La voce dei video. Senza, si producono con una voce di riserva e non escono."),
            Key("OPENAI_API_KEY", "Solo se scegli una voce di OpenAI."),
            Key("KOKORO_DIR", "Cartella della voce gratuita, se diversa da ~/.cache/kokoro. Si scarica con «python3 -m pipelines.video_factory --scarica-voce»."),
            Key("WHISPER_MODEL", "Facoltativa, per esempio small: tempi parola per parola con faster-whisper quando la voce non li dà (OpenAI o voce registrata)."),
        ],
        [
            "elevenlabs.io: serve un piano a pagamento, almeno Starter. Quello gratuito non dà né le voci della libreria né l'uso commerciale.",
            "API Keys, crea una chiave e accendi i permessi Text to Speech, che serve a leggere, e User, che serve a vedere i crediti rimasti: di partenza sono spenti.",
        ],
    ),
    Group(
        "stock",
        "Clip di sfondo (facoltative, gratuite)",
        [Key("PEXELS_API_KEY", "pexels.com/api"), Key("PIXABAY_API_KEY", "pixabay.com/api/docs")],
    ),
    Group(
        "radar",
        "Radar sui concorrenti (facoltativo, gratuito)",
        [Key("YOUTUBE_API_KEY", "Chiave API, diversa dal client OAuth: allo Scout basta per leggere dati pubblici. Senza, usa l'accesso YouTube qui sopra, se c'è.")],
        ["console.cloud.google.com: nello stesso progetto, Credenziali, Crea credenziali, Chiave API. Limitala a «YouTube Data API v3»."],
    ),
    Group(
        "claude",
        "Claude: script nuovi e risposte ai commenti (facoltativo, a consumo)",
        [
            Key("ANTHROPIC_MODEL", "Accende la funzione: ID del modello per ricerche e script. Vuota = brief da scrivere a mano e frasi pronte, gratis."),
            Key("ANTHROPIC_MODEL_LIGHT", "Facoltativa: un modello più economico per le risposte ai commenti."),
            Key("ANTHROPIC_API_KEY", "Da platform.claude.com. Non serve se hai già fatto l'accesso con la CLI ant."),
            Key("SCRIPTS_PER_DAY", "Script che l'Architetto può scrivere al giorno, compresi quelli non riusciti. 0 = nessuno.", "2"),
        ],
    ),
]


def env_example() -> str:
    lines = ["# Copia in .env e compila. Il file .env è ignorato da git: qui solo nomi, mai valori veri.", ""]
    for group in GROUPS:
        lines.append(f"# === {group.title} ===")
        lines += [f"# {i}. {step}" for i, step in enumerate(group.steps, 1)]
        for key in group.keys:
            lines.append(f"# {key.help}" + (" OBBLIGATORIA per questa piattaforma." if key.required else ""))
            lines.append(f"{key.name}={key.default}")
        lines.append("")
    return "\n".join(lines)


def active_platforms() -> list:
    wanted = os.environ.get("AUTOPOST_PLATFORMS", "").replace(" ", "").split(",")
    return [p for p in c.PLATFORMS if p in wanted] if any(wanted) else list(c.on_air())


def doctor(online: bool = False) -> tuple:
    """(testo, tutto pronto). online: prova le chiavi con una lettura."""
    lines, ready = [], True
    live = not c.env_flag("DRY_RUN", True)
    lines.append(f"Modalità: {'LIVE, pubblica davvero' if live else 'DRY_RUN, non invia niente'}")
    lines.append(f"File .env: {'trovato' if c.P.env.exists() else 'assente (cp .env.example .env)'}\n")
    for group in GROUPS[1:4]:
        connector = CONNECTORS[group.id]()
        missing = connector.missing()
        state = "chiavi presenti" if not missing else "mancano: " + ", ".join(missing)
        if not missing and online:
            try:
                state = f"funziona, account {connector.whoami()}"
            except (ApiError, KeyError) as exc:
                state = f"chiavi presenti ma non valide: {mask(exc)}"
                missing = ["?"]
        if group.id not in active_platforms():
            state += " (spenta in AUTOPOST_PLATFORMS)" if group.id in c.on_air() else " (in pausa in growth/calendar/plan.json)"
        elif missing:
            ready = False
        lines.append(f"[{'ok' if not missing else 'NO'}] {group.title}: {state}")
        if missing and missing != ["?"]:
            lines += [f"       {i}. {step}" for i, step in enumerate(group.steps, 1)]
    from pipelines import launch
    from pipelines.video_factory import factory, voice

    late = launch.notice()
    lines.append(f"[!!] {late}" if late else f"[ok] Il giorno 1 è {c.date_it(c.parse_day(c.day_one()), True, 'il')}")
    tool = factory.missing_tool()
    lines.append(f"[{'NO' if tool else 'ok'}] Montaggio: {tool or 'ffmpeg'}")
    talks, advice = voice.publishable(), voice.advice()
    if not talks:
        lines.append(f"[NO] Voce: {advice}")
    else:
        engine = voice.candidates()[0]
        state = engine.licence
        if online and isinstance(engine, voice.ElevenLabs):
            try:
                state = engine.check()
            except (voice.VoiceError, OSError, KeyError) as exc:
                talks, state = False, f"chiave presente ma {mask(exc)}"
        lines.append(f"[{'NO' if not talks else '!!' if advice else 'ok'}] Voce: {voice.label()}. " + ". ".join(x for x in (state, advice) if x))
    ready = ready and talks and not tool
    stock = [k for k in ("PEXELS_API_KEY", "PIXABAY_API_KEY") if os.environ.get(k)]
    lines.append(f"[{'ok' if stock else '--'}] Clip di sfondo: {', '.join(stock) if stock else 'nessuna chiave, si usa la grafica generata (va bene così)'}")
    radar, model = os.environ.get("YOUTUBE_API_KEY"), os.environ.get("ANTHROPIC_MODEL")
    lines.append(f"[{'ok' if radar else '--'}] Radar sui concorrenti: {'YOUTUBE_API_KEY' if radar else 'nessuna chiave, lo Scout legge solo eventi e commenti'}")
    lines.append(f"[{'ok' if model else '--'}] Claude: {'scrive script e risposte' if model else 'spento, gli script nuovi si scrivono dal brief'}")
    return "\n".join(lines), ready
