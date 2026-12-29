"""Da script JSON a video finito in growth/media_ready/{video_id}/.

voice.py    voce (registrata, ElevenLabs, OpenAI, Edge, Kokoro, Pico), silenzi, tempi delle parole
captions.py sottotitoli parola per parola
scenes.py   grafica dei tre format, zoom, barra di avanzamento
sound.py    effetti sonori, mix e loudness
stock.py    clip Pexels / Pixabay (facoltative)
qa.py       controlli sul file finito
factory.py  regia: python3 -m pipelines.video_factory SM-001 --hook A
"""
from pipelines import common

common.need_libraries()
