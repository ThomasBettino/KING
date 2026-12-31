# Diagnosi al 09/01/2027

> **MOCK_ONLY.** Numeri finti generati da `pipelines/mock_metrics.py` per provare il motore. Non dicono niente sul pubblico vero.

30 post giudicati, 16 sotto la mediana dell'account, 12 con una causa probabile. Indice = 0,6 × retention + 0,4 × condivisioni, rispetto alla mediana a 14 giorni.

## Dove abbiamo sbagliato

| Post | Indice | Causa probabile | Prova | Crollo |
|---|---|---|---|---|
| 2027-01-02_instagram_QR-002_A | 0,68 | hook debole nei primi 2 secondi | scorrono via nei primi 3 s: 82,5% contro 54,6% di mediana | discesa regolare |
| 2027-01-03_instagram_SM-002_A | 0,70 | pacing lento | arrivano alla fine: 7,1% contro 20,6% di mediana | 13,0-14,0 s, −8 punti, su «Sopra i 26.000 euro: poco più di uno su tre.» |
| 2027-01-01_tiktok_QR-005_B | 0,73 | piace ma non si inoltra | condivisioni: 0,11% contro 0,65% di mediana | discesa regolare |
| 2027-01-01_instagram_QR-005_C | 0,79 | piace ma non si inoltra | condivisioni: 0,21% contro 0,64% di mediana | discesa regolare |
| 2027-01-02_tiktok_QR-002_C | 0,80 | hook debole nei primi 2 secondi | scorrono via nei primi 3 s: 63,0% contro 41,0% di mediana | discesa regolare |
| 2027-01-03_tiktok_SM-002_C | 0,82 | pacing lento | arrivano alla fine: 10,6% contro 30,8% di mediana | 13,0-14,0 s, −10 punti, su «Sopra i 26.000 euro: poco più di uno su tre.» |
| 2027-01-06_tiktok_SM-005_B | 0,82 | pacing lento | arrivano alla fine: 15,5% contro 30,8% di mediana | 12,0-13,0 s, −10 punti, su «Poi l'Iva: altri 180.» |
| 2027-01-05_instagram_CR-002_A | 0,90 | pacing lento | arrivano alla fine: 6,6% contro 20,6% di mediana | 20,0-21,0 s, −6 punti, su «Però quella sera lei gli aveva detto: «Se vinco,» |
| 2027-01-02_tiktok_SM-004_B | 0,92 | nessuna regola scattata |  | discesa regolare |
| 2026-12-31_instagram_CR-003_C | 0,92 | nessuna regola scattata |  | discesa regolare |
| 2027-01-04_tiktok_QR-004_B | 0,93 | nessuna regola scattata |  | discesa regolare |
| 2027-01-04_instagram_QR-004_C | 0,95 | nessuna regola scattata |  | discesa regolare |
| 2026-12-31_tiktok_CR-003_B | 0,97 | nessuna regola scattata |  | discesa regolare |
| 2027-01-05_tiktok_CR-002T_C | 0,97 | nessuna regola scattata |  | discesa regolare |
| 2027-01-02_instagram_SM-004_C | 0,99 | nessuna regola scattata |  | discesa regolare |
| 2027-01-04_tiktok_SM-003_A | 0,99 | manca conflitto o curiosità | commenti: 0,07% contro 0,24% di mediana | discesa regolare |
| 2027-01-03_instagram_CR-004_B | 1,01 | fermo sul primo campione di pubblico | persone raggiunte: 206 contro 1.840 di mediana | discesa regolare |
| 2027-01-04_instagram_SM-003_B | 1,05 | manca conflitto o curiosità | commenti: 0,08% contro 0,20% di mediana | discesa regolare |
| 2027-01-05_instagram_QR-003_B | 1,10 | video non idoneo alla distribuzione | segnalato: has_watermark | discesa regolare |

## Prossimi test

1. **QR-002**, hook debole nei primi 2 secondi (2 post): Rifare i primi 2 secondi con un altro pattern del catalogo hook, tutto il resto identico. Vera se in 3 post su Instagram Reels «scorrono via nei primi 3 s» scende da 82,5% a 60,1% o meno (mediana 54,6%) entro il 19/01, falsa altrimenti.
2. **SM-002**, pacing lento (2 post): Togliere il beat in cui crolla la retention o dimezzarlo, e cambiare inquadratura entro 2 secondi da lì. Vera se in 3 post su Instagram Reels «arrivano alla fine» sale da 7,1% ad almeno 18,5% (mediana 20,6%) entro il 19/01, falsa altrimenti.
3. **QR-005**, piace ma non si inoltra (2 post): Rendere riconoscibile una persona precisa («quello che divide sempre il conto») e chiudere con un conto da rimandare a qualcuno. Niente «tagga un amico»: Meta lo penalizza. Vera se in 3 post su TikTok «condivisioni» sale da 0,11% ad almeno 0,58% (mediana 0,65%) entro il 19/01, falsa altrimenti.
4. **SM-005**, pacing lento (1 post): Togliere il beat in cui crolla la retention o dimezzarlo, e cambiare inquadratura entro 2 secondi da lì. Vera se in 3 post su TikTok «arrivano alla fine» sale da 15,5% ad almeno 27,7% (mediana 30,8%) entro il 19/01, falsa altrimenti.
5. **CR-002**, pacing lento (1 post): Togliere il beat in cui crolla la retention o dimezzarlo, e cambiare inquadratura entro 2 secondi da lì. Vera se in 3 post su Instagram Reels «arrivano alla fine» sale da 6,6% ad almeno 18,5% (mediana 20,6%) entro il 19/01, falsa altrimenti.

## Che cosa ha funzionato

- 2026-12-31_instagram_QR-001_B: indice 1,53, quota guardata 45,9%, condivisioni 1,26%
- 2026-12-31_tiktok_QR-001_A: indice 1,33, quota guardata 54,6%, condivisioni 1,05%
- 2027-01-01_instagram_SM-001_B: indice 1,23, quota guardata 39,1%, condivisioni 0,91%

## Aperture a confronto

| Apertura | Scorrono via rispetto alla mediana | Post |
|---|---|---|
| ACCUSA_DIRETTA | 0,99 volte | 11 |
| SFIDA_CHIUSA | 1,00 volte | 9 |
| NUMERO_SHOCK | 1,00 volte | 9 |

Differenze troppo piccole o campione troppo corto per scegliere: si continua a ruotare.

Regole scattate su numeri troppo piccoli per farci un test (la differenza capita per caso più di una volta su dieci): 2027-01-03_instagram_SM-002_A (LOW_FORWARDABILITY); 2027-01-03_instagram_CR-004_B (NO_CONFLICT); 2027-01-06_instagram_CR-018_C (NO_CONFLICT).
