# Libreria

I pezzi che ogni video nuovo riusa. Stanno in file, non nella testa di qualcuno: la fabbrica, il validatore e l'Architetto leggono da qui.

| File | Che cosa contiene | Chi lo legge | Chi lo scrive |
|---|---|---|---|
| `presets.json` | montaggio: formato, x264, volume, ritmo, durata prevista delle frasi, sottotitoli, colori, zone sicure | fabbrica, storie, `tools/` | una persona |
| `structures.json` | ossature dei tre format: ogni parte, quanto dura, che cosa deve fare, come si chiude il loop | Architetto, validatore, chi scrive | una persona |
| `hooks.json` | tutte le aperture scritte e, quando sono uscite, quanto hanno fermato lo scroll | Architetto, per scegliere le tre aperture dei prossimi script | il Critico, solo con dati veri |

Cataloghi collegati, in `growth/market_intel/`: `hook_patterns.json` (gli schemi di apertura), `comment_triggers.json` (gli inneschi dei commenti), `cities.json` (affitti, spesa e trasporti con le fonti, da cui nascono i conti per città).

## Come un video nasce più forte del precedente

1. Un video esce con tre aperture, una per piattaforma.
2. Il Critico confronta ogni apertura con la mediana della sua piattaforma e scrive la forza in `hooks.json`. Un'apertura è promossa o bocciata dopo 3 post, uno schema dopo 15: prima resta `NON_TESTATO`.
3. L'Architetto mette nel brief le due aperture più forti e quella provata meno. Quelle bocciate tornano solo se non resta altro.
4. Le lezioni finiscono in [learnings.md](../learnings.md), che si legge prima di scrivere.

## Se cambi qualcosa

- **`presets.json`:** i video già prodotti ma non ancora usciti risultano vecchi, e il giro dopo li rifà. Prima conviene guardarne uno: `python3 -m pipelines.video_factory QR-001 --hook A --rifai`.
- **La voce, o la sua velocità:** `python3 -m tools.calibrate --scrivi` rimisura quanto durano le frasi. Senza, il validatore giudica i tempi sulla voce vecchia.
- **`structures.json`:** un test controlla che tutti gli script la rispettino ancora.
- **Un format nuovo** è lavoro di codice: sigla e nicchia in `pipelines/common.py`, ossatura qui, regole in `pipelines/validate.py`, disegno in `pipelines/video_factory/scenes.py` e in `tools/thumbnails.py`, un posto in `calendar/plan.json` e un test nel [registro](../experiments/README.md). Un argomento nuovo dentro un format che c'è già costa invece un solo file.
