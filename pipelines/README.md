# Dallo script al post

## Installare

Serve Python 3.10 o più recente e ffmpeg.

```bash
sudo apt install ffmpeg python3-venv                 # su Mac: brew install ffmpeg
python3 -m venv .venv && source .venv/bin/activate   # il secondo comando si ripete a ogni nuovo terminale
pip install -r pipelines/requirements.txt
cp .env.example .env                                 # poi ELEVENLABS_API_KEY: è la voce dei video
python3 -m pipelines.autoposter doctor               # che cosa manca ancora
```

Su Windows: `winget install ffmpeg`, l'ambiente si attiva con `.venv\Scripts\activate` e al posto di `python3` si scrive `python`. Su Windows e Mac non l'ho potuto provare: il codice non usa niente che esista solo su Linux, ma il primo giro va guardato.

Senza la chiave della voce i video si possono vedere lo stesso, con una voce di riserva (`python3 -m pipelines.video_factory --scarica-voce`, gratuita, 350 MB), ma non escono. Per le piattaforme non serve ancora niente: si prova la giornata e si pubblica a mano con il foglio pronto.

## Fare un video

```bash
python3 -m pipelines.validate QR-001                   # lunghezza, hook, payoff, fonti, regole di ogni piattaforma
python3 -m pipelines.video_factory QR-001 --hook tutti # tre video, uno per apertura
python3 -m pipelines.video_factory --test              # il video di prova, growth/media_ready/test_001.mp4
```

In `growth/media_ready/QR-001_A/` arrivano `video.mp4` (1080×1920, 30 fotogrammi al secondo, 60 con `--fps 60`), `cover.jpg` e `metadata.json`. Mezzo minuto di calcolo a video, circa, su quattro processori.

La durata la decide la voce: ogni frase è un file a sé, e immagini, sottotitoli e suoni si agganciano ai suoi tempi. Prima di dirsi pronto il video passa un controllo su formato, volume (−14 LUFS), silenzi, momenti fermi e testi sotto i comandi delle app. Se lo script cambia, il video risulta vecchio e si rifà da solo.

### La voce

È **Adriatico, di ElevenLabs**, scelto dopo aver ascoltato il primo video: sta scritto alla voce `voice` di `growth/library/presets.json`, insieme al modello, alle impostazioni e alle voci dei due personaggi di «Chi ha ragione?» (`f` e `m`). Se quella voce non si può usare, il video si fa con una di riserva, per vederlo, ma non esce: nessuno sente una voce che non hai scelto.

| Voce | Costo | Come si accende |
|---|---|---|
| ElevenLabs, quella scelta | un credito ogni 4 o 5 caratteri; serve un piano a pagamento, anche per l'uso commerciale | `ELEVENLABS_API_KEY` |
| La tua, registrata: vince su tutte | niente | `growth/scripts/vo/QR-001_hookA.wav` e `QR-001_corpo.wav` (vanno bene anche mp3 e m4a) |
| Kokoro, in locale | niente, licenza Apache 2.0 | `"engine": "kokoro"` in `presets.json`, poi `--scarica-voce` |
| OpenAI | a consumo; va dichiarato che la voce è sintetica | `"engine": "openai"` in `presets.json`, `OPENAI_API_KEY` |

**Quanto si spende.** Un video con le sue tre aperture sono circa 460 caratteri, un mese intero circa 29.000: con Adriatico, Sara e Thomas fanno 6.300 crediti, sui 30.000 del piano Starter (misurato il 30 dicembre 2026 con il contatore che ElevenLabs manda a ogni lettura). Ogni frase si paga una volta sola: resta in `growth/media_ready/.cache`, e se correggi uno script si rileggono la frase nuova e le due accanto.

**Provare un'altra voce.** Chiamare una voce della libreria la aggiunge da sola alle «My Voices» dell'account: dopo le prove vanno tolte quelle che non servono.

Edge-TTS si può sentire con `--voce edge`, ma il video resta una bozza: Microsoft non dà un permesso d'uso commerciale.

**Più lento o più veloce.** Il passo vale per tutti i video e sta in `growth/library/presets.json`: `speed` di ognuna delle tre voci; `syllables_per_s`, il minimo e il massimo a cui il montaggio riporta ogni frase (da 6 a 6,8 sillabe al secondo, pause escluse); `keep_pause_s`, `gap_s` e `reply_gap_s`, il respiro dentro e fra le frasi. I primi video arrivavano a 9,7 e non si riusciva a seguirli.

Dopo un cambio di voce o di passo lancia una volta `python3 -m tools.calibrate --scrivi`, che rimisura quanto durano le frasi, e poi `python3 -m pipelines.validate`, che dice quali aperture superano i 4 secondi: si accorcia il testo, non si accelera la voce. Con la tua voce non serve: il video prende i tempi dal file, e se un'apertura dura troppo il controllo finale lo dice.

La voce registrata è la mossa che rende di più: il rischio principale di questo progetto è che una voce sintetica su una grafica sempre uguale venga saltata nel primo secondo.

## Andare in onda

Due strade, e si può cominciare dalla prima e passare alla seconda.

### Con Buffer: niente chiavi, niente app da sviluppatore

[Buffer](https://buffer.com) pubblica al posto nostro con i permessi ufficiali di TikTok, Instagram e YouTube. Il piano gratuito tiene 3 profili e 10 post in fila per profilo: con due video al giorno sono cinque giorni, quindi si riempie due volte a settimana.

1. **Si aprono i tre profili e si collegano a Buffer.** Lo fa una persona, una volta sola: servono il suo telefono, la sua data di nascita e una password. Instagram esce da solo se il profilo è professionale; collegato come «Personale», all'ora giusta arriva un avviso sul telefono e si finisce lì. YouTube si collega come proprietario, e un canale nuovo può metterci un giorno o due: una piattaforma che non è pronta si mette in pausa in `growth/calendar/plan.json`, con il motivo, e coda, pagine e obiettivi la saltano.
2. **Si accende il connettore Buffer in Claude**, da [claude.ai/customize/connectors](https://claude.ai/customize/connectors). Da quel momento Claude Code vede i profili, carica i video e programma gli orari.
3. **Si guardano i video prima di mandarli:** `python3 -m apps.preview 2027-01-01 2027-01-05` li mette in una pagina con orari, testi e primo commento. La pagina si apre anche dal telefono, e si va avanti solo quando chi decide dice «vai». Accanto c'è `voci.json`, con le frasi già lette: se i video si perdono, `python3 -m pipelines.video_factory --riprendi-voci FILE` e si rifanno uguali, senza spendere altri crediti.
4. **Si prende la giornata pronta:** `python3 -m pipelines.autoposter foglio 2027-01-01 --json` dà file, ora, titolo, didascalia, primo commento e copertina di ogni video, da passare a Buffer così come sono; senza `--json` lo stesso foglio si legge e si copia a mano. Prima si guarda che `python3 -m pipelines.autoposter fatti` non abbia più niente in sospeso su quei video. Ognuno si dichiara fatto con l'IA, perché la voce è sintetica. Per caricare i file, fra i siti ammessi dell'ambiente serve `uploads.buffer.com`.
5. **Caricati i post, si segnano:** `python3 -m pipelines.autoposter programmato ID ID …`. Il piano resta fermo al suo giorno, e da qui non parte un doppione.
6. **Usciti, si segnano:** l'elenco dei post di Buffer, con i numeri, si salva in `growth/analytics/data/` (git non lo segue) e si passa a `python3 -m tools.exports FILE.json --importa`: segna quelli usciti da soli e porta le metriche. Quelli finiti dal telefono si segnano uno per uno con `python3 -m pipelines.autoposter pubblicato ID`. È da lì che il Critico conta le ore e giudica; una piattaforma che non dà numeri non blocca il giudizio delle altre.

Restano a mano le risposte ai commenti e gli adesivi delle storie: Buffer non li fa. Le storie si possono saltare finché il profilo è nuovo: non le vede quasi nessuno, e nel piano gratuito toglierebbero posto ai video.

### Con le proprie chiavi: anche commenti e metriche si leggono da soli

1. **Chiavi.** `python3 -m pipelines.autoposter doctor` dice quali mancano e come ottenerle, passo per passo. Le chiavi dell'app si copiano nel file `.env`; il resto lo salva `python3 -m pipelines.autoposter accesso youtube` (oppure `instagram`, `tiktok`), che apre il consenso ufficiale della piattaforma. `doctor --online` controlla che funzionino.
2. **Fonti.** `python3 -m pipelines.autoposter fatti` elenca i dati da riaprire prima della prima uscita; `fatti SM-001 --ok` li conferma. Senza conferma quel video non parte.
3. **Prova generale.** `python3 -m pipelines.autoposter tick --giorno domani` mostra che cosa manderebbe, e non manda niente. Al posto di `domani` va bene ogni giorno in calendario, `AAAA-MM-GG`.
4. **Interruttore.** Nel file `.env`: `DRY_RUN=false`. Con `AUTOPOST_PLATFORMS=youtube` si parte da una piattaforma sola.

**Se il giorno 1 è già passato non si perde niente:** al primo giro vero il piano ricomincia dal primo giorno utile, con calendario, prove della settimana e obiettivo a 30 giorni. Per scegliere il giorno: `python3 -m pipelines.launch 2027-01-12`. Dopo la prima uscita non si sposta più, quindi chi pubblica a mano segni i post con `pubblicato`: altrimenti il piano crede di non essere partito e, appena accendi quella vera, rimanda fuori gli stessi video.

**YouTube è la più rapida**: niente verifica dell'app, e il video si carica fino a 24 ore prima con l'orario già scritto. **Instagram** non chiede l'App Review per il proprio account. **TikTok** chiede una verifica dell'app: finché non passa, il video arriva nelle bozze (`TIKTOK_MODE=inbox`) e si pubblica con due tocchi.

Chi vuole vedere tutto prima mette `REQUIRE_APPROVAL=true`: ogni giorno aspetta `python3 -m pipelines.autoposter approva domani`.

Finché una piattaforma non ha le chiavi, `python3 -m pipelines.autoposter foglio` stampa file, didascalia e primo commento da incollare; dopo, `pubblicato ID` lo segna nella coda con l'ora dello slot, oppure con quella vera se aggiungi `--quando 2027-01-01T13:20`.

### La coda

`draft` (manca qualcosa, e dice che cosa) → `ready` → `scheduled` (consegnato alla piattaforma, uscirà all'ora scritta) → `published`, oppure `failed`. Un errore passeggero si riprova dopo 2, 10 e 30 minuti. Se la rete cade a metà, prima di riprovare il programma chiede alla piattaforma se il post è già uscito. Un ritardo oltre tre ore fa saltare lo slot.

```bash
python3 -m pipelines.autoposter stato        # tutta la coda
python3 -m pipelines.autoposter riprova ID   # rimette in fila un post fallito: a orario passato esce al prossimo giro
```

## Tenerla accesa

**Un computer o un piccolo server sempre acceso** è la strada consigliata: fa tutto, commenti compresi. Con `crontab -e`:

```cron
*/5 * * * * cd /percorso/KING && .venv/bin/python -m pipelines.autoposter tick >> pipelines/state/cron.log 2>&1
42 3 * * *  cd /percorso/KING && .venv/bin/python -m agents >> pipelines/state/agents_cron.log 2>&1
```

Su Mac serve una riga in più, la prima, perché cron trovi ffmpeg: `PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin`.

Senza cron, anche su Windows: `python3 -m pipelines.autoposter loop`. Due giri insieme non si pestano i piedi: il secondo aspetta il turno dopo.

**Gli script sono l'unica cosa che finisce.** Due video al giorno ne vogliono 14 a settimana: si chiede a Claude Code «scrivi i prossimi script del brief», oppure li scrive il modello con `ANTHROPIC_MODEL`. Se il passo è troppo, `python3 -m pipelines.build_calendar --ritmo 1` lascia un video al giorno da dopodomani e allunga le prove; `--ritmo 2` torna indietro.

### Con GitHub Actions

`.github/workflows/growth-autoposter.yml` produce e pubblica dai computer di GitHub, senza tenere acceso niente. È spento. Per accenderlo:

1. portare questo codice sul ramo principale, `master`: gli orari partono solo da lì;
2. in **Settings → Secrets and variables → Actions**, mettere fra i *Secrets* le chiavi di YouTube e Instagram con i nomi di `.env.example`;
3. fra le *Variables*, `AUTOPOSTER_ENABLED` = `true`. Così gira in prova; con `DRY_RUN` = `false` pubblica davvero.

Che cosa cambia rispetto a un computer proprio:

- **pubblica e basta**, su YouTube e Instagram. TikTok, commenti e metriche restano al computer: `python3 -m pipelines.community giro` e `python3 -m agents`;
- **si approva anche dal telefono:** con la variabile `REQUIRE_APPROVAL` = `true`, da *Actions → Run workflow* si scrive il giorno da far uscire;
- **un posto solo pubblica:** con il workflow acceso, sul computer `DRY_RUN` resta `true`, altrimenti i post escono due volte;
- **la coda vera è quella su GitHub.** Prima di lavorare sul computer: `git checkout pipelines/state/queue.json && git pull`. Dopo `fatti --ok` o `pubblicato` serve un commit, altrimenti GitHub non lo sa;
- **il giorno 1 si sceglie prima di accendere:** `python3 -m pipelines.launch domani`, poi un commit. Se intanto passa, lo sposta il primo giro vero e salva il piano nuovo insieme alla coda;
- **i Reel escono fino a un quarto d'ora dopo lo slot**, più i ritardi di GitHub. YouTube è puntuale, perché ha già l'orario;
- **le regole di GitHub** riservano questi computer alle attività legate al software del repository. Pubblicare video è una zona grigia: per questo la strada consigliata è l'altra;
- **i minuti** sono gratuiti per un repository pubblico; uno privato ne consuma circa 1.500 al mese.

## Commenti

`tick` li legge sotto i post usciti, sempre più di rado con il passare delle ore. Ogni commento riceve un'etichetta (domanda, critica/dibattito, complimento, richiesta di informazioni, spam); alle domande e alle critiche risponde con una frase dello script e, quando serve, una domanda che riapre la discussione.

- **Nasconde solo lo spam evidente** e non cancella mai niente. Le critiche restano tutte.
- **Tace** quando non ha una risposta seria, e lascia a una persona ciò che è delicato o contesta un dato: `python3 -m pipelines.community da-leggere`.
- `COMMUNITY_REPLIES=revisione` propone le risposte e aspetta; `off` le spegne.
- Le richieste ricorrenti finiscono in `growth/market_intel/comment_ideas.json`. Due famiglie diventano script da sole: lo stesso conto in un'altra città, e la conta dei voti sotto un dilemma.

Per vederlo al lavoro senza chiavi: `python3 -m pipelines.community giro --mock`.

## Le cartelle

| Dove | Che cosa fa |
|---|---|
| `video_factory/` | voce, sottotitoli, grafica, suono, controllo del file finito |
| `autoposter/` | coda, orari, storie, accessi, connettori di YouTube, Instagram e TikTok |
| `community/` | etichette, risposte, moderazione, idee dai commenti |
| `validate.py`, `build_calendar.py`, `launch.py`, `pages.py` | controllo degli script, calendario del mese, giorno di partenza, pagine leggibili |
| `diagnose.py`, `kill_switch.py`, `next_tests.py`, `rules.py` | cause dei flop, verdetti, prove successive, regole: [come funzionano](../growth/experiments/README.md) |
| `state/` | coda, registri, token: fuori da git, tranne la coda |
| `tests/` | `python3 -m pipelines.tests`: circa un minuto, nessuna richiesta esce dal computer |

## I limiti veri

- **I connettori non hanno mai parlato con le piattaforme vere:** senza chiavi si provano contro copie finte costruite sui documenti ufficiali. Il primo post di ogni piattaforma va guardato di persona.
- **TikTok** non dà ai programmi né i commenti né il tempo guardato: si fanno a mano, [ecco come](../growth/analytics/README.md#tiktok-a-mano). Nelle bozze la didascalia non passa: si copia dal `foglio`.
- **Storie Instagram:** gli adesivi interattivi non esistono nell'API. Il sondaggio si vota rispondendo alla storia, le idee si chiedono sotto l'ultimo Reel.
- **Etichette dei commenti:** su 59 commenti mai visti prima ne ha riconosciuti 45. Non ha mai nascosto una critica, ma una volta non ha capito che una persona stava male: `da-leggere` va aperto ogni giorno.
- **La voce** è stata controllata da un riconoscitore vocale: su 113 frasi lette da Adriatico, Sara e Thomas al passo di adesso ne ha trascritte 109 alla lettera. L'unica cifra sbagliata, «210» per 2.100, è un errore suo: rallentando l'audio la scrive giusta. Le altre 160 circa non sono ancora state lette: si pagano quando si produce il video.
