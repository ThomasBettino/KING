"""Pubblicazione automatica con le sole API ufficiali. DRY_RUN=true finché non si passa al live.

post_queue.py   coda e stati: draft, ready, scheduled, published, failed
scheduler.py    orchestratore: legge il calendario, produce, pubblica, riprova, scrive il log
stories.py      storie Instagram del giorno: teaser, sondaggio, domanda
credentials.py  chiavi necessarie e controllo (doctor)
connectors/     YouTube Data API v3, Instagram Graph API, TikTok Content Posting API
"""
