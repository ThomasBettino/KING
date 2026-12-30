# Diagnosi al 10/01/2027

> **MOCK_ONLY.** Numeri finti generati da `pipelines/mock_metrics.py` per provare il motore. Non dicono niente sul pubblico vero.

42 post giudicati, 25 sotto la mediana dell'account, 18 con una causa probabile. Indice = 0,6 × retention + 0,4 × condivisioni, rispetto alla mediana a 14 giorni.

## Dove abbiamo sbagliato

| Post | Indice | Causa probabile | Prova | Crollo |
|---|---|---|---|---|
| 2027-01-03_youtube_CR-003_A | 0,63 | formato inadatto alla piattaforma | indice 0,63 qui, almeno 0,98 sulle altre due | discesa regolare |
| 2027-01-04_instagram_QR-002_A | 0,67 | hook debole nei primi 2 secondi | scorrono via nei primi 3 s: 82,5% contro 54,7% di mediana | discesa regolare |
| 2027-01-03_instagram_QR-005_C | 0,70 | piace ma non si inoltra | condivisioni: 0,09% contro 0,65% di mediana | discesa regolare |
| 2027-01-03_tiktok_QR-005_B | 0,76 | piace ma non si inoltra | condivisioni: 0,15% contro 0,61% di mediana | discesa regolare |
| 2027-01-04_tiktok_QR-002_C | 0,79 | hook debole nei primi 2 secondi | scorrono via nei primi 3 s: 63,0% contro 40,7% di mediana | discesa regolare |
| 2027-01-04_youtube_QR-002_B | 0,80 | hook debole nei primi 2 secondi | scorrono via nei primi 3 s: 51,0% contro 32,9% di mediana | discesa regolare |
| 2027-01-04_tiktok_SM-002_C | 0,80 | pacing lento | arrivano alla fine: 17,2% contro 35,0% di mediana | 10,0-11,0 s, −13 punti, su «Sopra i 26.000 euro: poco più di uno su tre.» |
| 2027-01-07_youtube_SM-005_A | 0,84 | nessuna regola scattata |  | discesa regolare |
| 2027-01-04_youtube_SM-002_B | 0,84 | pacing lento | arrivano alla fine: 25,5% contro 45,9% di mediana | 10,0-11,0 s, −15 punti, su «Sopra i 26.000 euro: poco più di uno su tre.» |
| 2027-01-07_tiktok_SM-005_B | 0,89 | pacing lento | arrivano alla fine: 24,2% contro 35,0% di mediana | 8,0-9,0 s, −11 punti, su «Poi l'Iva: altri 180.» |
| 2027-01-02_instagram_SM-004_C | 0,92 | nessuna regola scattata |  | discesa regolare |
| 2027-01-05_tiktok_QR-003_A | 0,92 | nessuna regola scattata |  | discesa regolare |
| 2027-01-06_youtube_QR-004_A | 0,93 | payoff deludente | persi al secondo nel payoff: 11,5% contro 1,7% di mediana | 16,0-17,0 s, −11 punti, su «Restano 238 euro. E mancano bollette, telefono e» |
| 2027-01-06_instagram_SM-003_B | 0,93 | manca conflitto o curiosità | commenti: 0,07% contro 0,19% di mediana | discesa regolare |
| 2027-01-04_instagram_SM-002_A | 0,93 | pacing lento | arrivano alla fine: 12,2% contro 26,4% di mediana | 10,0-11,0 s, −10 punti, su «Sopra i 26.000 euro: poco più di uno su tre.» |
| 2027-01-05_instagram_CR-002_A | 0,94 | payoff deludente | persi al secondo nel payoff: 11,9% contro 2,5% di mediana | 17,0-18,0 s, −6 punti, su «Di norma, per la legge, la vincita è di Sara. Ma» |
| 2027-01-06_tiktok_QR-004_B | 0,95 | nessuna regola scattata |  | discesa regolare |
| 2027-01-06_tiktok_SM-003_A | 0,97 | manca conflitto o curiosità | commenti: 0,04% contro 0,20% di mediana | discesa regolare |
| 2027-01-05_instagram_QR-003_B | 0,97 | video non idoneo alla distribuzione | segnalato: has_watermark | discesa regolare |
| 2027-01-07_youtube_CR-004_C | 0,98 | nessuna regola scattata |  | discesa regolare |
| 2027-01-02_youtube_SM-004_A | 0,98 | fermo sul primo campione di pubblico | persone raggiunte: 520 contro 3.546 di mediana | discesa regolare |
| 2027-01-02_tiktok_SM-004_B | 0,98 | nessuna regola scattata |  | discesa regolare |
| 2027-01-03_instagram_CR-003_C | 0,98 | nessuna regola scattata |  | discesa regolare |
| 2027-01-06_instagram_QR-004_C | 0,98 | nessuna regola scattata |  | discesa regolare |
| 2027-01-03_tiktok_CR-003_B | 1,00 | nessuna regola scattata |  | discesa regolare |
| 2027-01-07_instagram_CR-004_B | 1,03 | fermo sul primo campione di pubblico | persone raggiunte: 204 contro 1.892 di mediana | discesa regolare |
| 2027-01-06_youtube_SM-003_C | 1,15 | manca conflitto o curiosità | commenti: 0,03% contro 0,07% di mediana | discesa regolare |

## Prossimi test

1. **QR-002**, hook debole nei primi 2 secondi (3 post): Rifare i primi 2 secondi con un altro pattern del catalogo hook, tutto il resto identico. Vera se in 3 post su Instagram Reels «scorrono via nei primi 3 s» scende da 82,5% a 60,2% o meno (mediana 54,7%) entro il 20/01, falsa altrimenti.
2. **QR-005**, piace ma non si inoltra (2 post): Rendere riconoscibile una persona precisa («quello che divide sempre il conto») e chiudere con un conto da rimandare a qualcuno. Niente «tagga un amico»: Meta lo penalizza. Vera se in 3 post su Instagram Reels «condivisioni» sale da 0,09% ad almeno 0,58% (mediana 0,65%) entro il 20/01, falsa altrimenti.
3. **SM-002**, pacing lento (3 post): Togliere il beat in cui crolla la retention o dimezzarlo, e cambiare inquadratura entro 2 secondi da lì. Vera se in 3 post su TikTok «arrivano alla fine» sale da 17,2% ad almeno 31,5% (mediana 35,0%) entro il 20/01, falsa altrimenti.
4. **CR-003**, formato inadatto alla piattaforma (1 post): Su questa piattaforma cambiare durata e primo fotogramma, oppure lasciare lo slot a un altro format. Vera se in 3 post su YouTube Shorts «indice» sale da 0,63 ad almeno 0,90 (mediana 1,00) entro il 20/01, falsa altrimenti.
5. **SM-003**, manca conflitto o curiosità (3 post): Sostituire la domanda finale con due posizioni entrambe difendibili e mettere un dettaglio discutibile nel corpo. Vera se in 3 post su Instagram Reels «commenti» sale da 0,07% ad almeno 0,17% (mediana 0,19%) entro il 20/01, falsa altrimenti.

## Che cosa ha funzionato

- 2027-01-01_tiktok_QR-001_A: indice 1,47, quota guardata 56,6%, condivisioni 1,28%
- 2027-01-01_youtube_QR-001_C: indice 1,45, quota guardata 63,6%, condivisioni 0,58%
- 2027-01-01_instagram_QR-001_B: indice 1,29, quota guardata 46,5%, condivisioni 0,98%

## Aperture a confronto

| Apertura | Scorrono via rispetto alla mediana | Post |
|---|---|---|
| SFIDA_CHIUSA | 1,00 volte | 14 |
| ACCUSA_DIRETTA | 1,00 volte | 13 |
| NUMERO_SHOCK | 1,00 volte | 14 |

Differenze troppo piccole o campione troppo corto per scegliere: si continua a ruotare.

Regole scattate su numeri troppo piccoli per farci un test (la differenza capita per caso più di una volta su dieci): 2027-01-01_instagram_QR-001_B (NO_CONFLICT); 2027-01-06_instagram_QR-004_C (NO_CONFLICT); 2027-01-07_instagram_CR-004_B (NO_CONFLICT).
