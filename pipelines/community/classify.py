"""Etichetta un commento: domanda, critica/dibattito, complimento, spam/bot, richiesta_info.

Regole leggibili, nessun servizio esterno. Lo spam si nasconde solo se è evidente
(più indizi insieme); un dubbio si segnala e basta. Le critiche non si toccano mai.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

QUESTION, DEBATE, PRAISE, SPAM, INFO = LABELS = ("domanda", "critica/dibattito", "complimento", "spam/bot", "richiesta_info")
EVIDENT = 3  # punteggio da cui lo spam si nasconde; a 2 si segnala soltanto

SPAM_SIGNALS = [
    ("link di contatto", 3, r"(t\.me|wa\.me|telegram\.me|chat\.whatsapp\.com|bit\.ly|tinyurl\.com|cutt\.ly|shorturl\.at)/"),
    ("invito su Telegram o WhatsApp", 3, r"\b(contatt\w+|scriv(imi|etemi|i|ete)|aggiung\w+|text|message|dm|msg|write)\b.{0,40}\b(telegram|whats ?app)|\b(telegram|whats ?app)\b.{0,20}(@|\+?\d{6,})|\bwhats ?app me\b"),
    ("credito facile", 2, r"credito immediato|cattivi pagatori|senza busta paga|prestit\w (veloc|rapid|immediat)\w"),
    ("offerta di prestiti", 3, r"\b(offr\w+|conced\w+|eroghiamo|per un|ottieni)\b.{0,20}prestit\w+.{0,90}(garanzi|tasso|24 ?ore|48 ?ore|veloc|rapid)"),
    ("scambio di follow", 3, r"\b(f4f|l4l|sub4sub|s4s|follow (for|x|4) follow|i follow back|follow me|segui\w* .{0,15}ricambi\w|ricambio (subito|tutti|il follow))\b"),
    ("promozione o follower in vendita", 3, r"\b(promote (it|this|your)|dm (for|x|per) (promo|collab)|send (it|this) (to|on) @|want to be featured)|\b(vend\w+|compra\w*|buy|sell\w*|aumenta)\b.{0,30}\b(account|follower\w*|visualizzazioni|like|views)\b"),
    ("recupero fondi, magia, cure", 3, r"\b(recuper\w+ (fondi|i (miei|tuoi) (soldi|bitcoin|fondi))|recovery (expert|agent)|ritorno dell'amat\w|legamento d'amore|maestro .{0,25}(amore|amat))|\b(guarit\w|curat\w|cured)\b.{0,80}(contatt|whats|@)"),
    ("guadagni facili", 2, r"\b(guadagn\w+|profitt\w+|earn\w*|made)\b.{0,50}(grazie a(l|lla|i)? (signor\w*|sig|mr|mrs|miss|coach|trader|espert\w)|\bda casa\b|trading|forex|crypto|cripto)|\b(investi|invest)\b.{0,20}\d.{0,40}\b(ricevi|ottieni|get|ore|hours)\b"),
    ("segnali di trading", 2, r"segnali (forex|trading|crypto|cripto|vip|gratis)|\b(weekly|daily) (profit|trading)|(bitcoin|crypto|forex) invest"),
    ("invito al profilo", 2, r"\b(guard\w+|visit\w+|pass\w+|vieni|venite|check|clicc\w+|see|segui\w*|iscriv\w+)\b.{0,15}\b(il mio|la mia|dal mio|sul mio|al mio|my) (profilo|canale|pagina|bio|profile|channel|page)|link in bio|pass\w+ a trovarmi"),
    ("contatto privato", 2, r"\b(scriv\w+|contatt\w+|info|rispondo) in (privato|dm|direct)|\b(chiedimi come|contattatemi|contattami|dm me)\b|\bdm$|[\w.]+@\w+\.\w+"),
    ("premio da cliccare", 2, r"\b(clicca|click) (qui|here|sul link)|\bvinc\w+ (un|una|subito) (iphone|buono|premio|macchina)"),
    ("contenuti per adulti", 2, r"\b(onlyfans|nudes?|foto calde|hot pics|sexy? chat|incontri (caldi|hot))\b|🔞"),
    ("numero di telefono", 2, r"\+\d{1,3}[ .-]?\d{3,4}[ .-]?\d{3,6}|\b3\d{2}[ .-]?\d{3}[ .-]?\d{3,4}\b"),
    ("promessa di guadagno", 1, r"\bguadagna\w*\b.{0,20}\d.{0,60}\b(giorno|mese|settimana|ore)\b|\d ?(€|euro)\b.{0,20}\b(al giorno|al mese|a settimana|in \d+ (ore|giorni))|cambiare vita|lavor\w+ (da casa|online)"),
    ("complimento da bot", 1, r"\b(hey|hello|hi) (dear|pretty|beautiful)|you look (nice|beautiful|great)"),
    ("link", 1, r"https?://|www\.|\b[\w-]+\.(com|net|xyz|shop|online|site|club|info|biz)\b"),
]
INFO_RE = (
    r"\b(font[ei]|link|info|source|tutorial)\b|dove (trovo|si (trova|legge|scarica)|hai (preso|trovato|letto)|avete (preso|trovato)|posso (trovare|leggere|vedere)|(l'|li |le |lo |la )(hai|avete) (pres|trovat|lett)\w|(e|sono) (stat\w )?(pres|trovat)\w)|da dove (arriv|vien|hai|avete|prend|salt|esc)"
    r"|(che|quale|qual e l[oa']?) ?(studio|sito|legge|articolo|ricerca|indice|calcolator\w|app|programma|software)|(in base a|basat\w su) (cosa|quali|che)"
    r"|come (hai|avete|si|lo|fai a) .{0,12}(calcol|fatto il conto|ottien|arriv)|(passi|mandi|mandate|giri|condividi) .{0,20}(file|excel|foglio|tabella)|file da scaricare|si puo scaricare"
    r"|non ho capito|(puoi|potete|mi|ci) spieg|calcolatore|chi lo dice|(di|da) che anno|titolo\?|articolo (esatto|d(el|i) (codice|legge))|\b(sito|tabella|font|approfondire|studio|ricerca|campione|sondaggio)\b.{0,25}\?|posso approfondire|non (mi )?e chiar\w"
)
QUESTION_RE = (
    r"\?|^(ma |e |scusa,? |scusate,? |quindi )*(come|quanto|quanti|quante|quanta|perche|cosa|che cosa|dove (posso|si)|chi (paga|e|ha ragione|decide)|qual|quale|quali|si puo|posso|conviene|esiste|vale)\b"
    r"|\b(come|che) si fa\b|\bo no$|\bchi (la |lo |li )?paga$|\bcome funziona\b|^(ma |e |scusa,? )*perche\b"
)
RHETORICAL_RE = r"\bma (che|cosa) (dic|sta|fa)|scherz(i|iamo|ate|o)\b|sei seri\w|ma dove viv|ma quando mai|ma va\b|vi rendete conto|che senso ha|ma per favore|ci credi davvero"
PRAISE_RE = (  # parole che bastano da sole
    r"\b(brav[oiae]|bravissim\w|ben fatto|spiegat\w (bene|benissimo|meglio)|complimenti|grazie|genial\w*|geni[oa]|ador\w+|chapeau"
    r"|mi (e )?piac\w+|bel (lavoro|video|canale)|tanta roba|numer[oi] uno|seguo (dal|sempre|da)|continuate|continua\w* cosi|vi seguo|mi (hai|avete) aperto)\b|[❤♥👏😍💪🙌💯🔝🫶🥰🔥]"
)
# parole che valgono come complimento solo in una frase corta o riferite alla pagina
SOFT_PRAISE_RE = r"\b(bell\w+|ottim\w+|util\w+|grand[ei]|top|fantastic\w*|spettacol\w*|stupend\w*|miglior\w*|benissimo|perfett\w*|interessant\w*|super|chiar(o|a|issim\w)|finalmente|amo)\b"
ABOUT_US_RE = r"\b(video|canale|pagina|contenut\w|idea|post|grafica|profilo)\b"
AGAINST_RE = (
    r"\b(non e vero|fals\w|sbagliat\w*|errat\w|cazzat\w*|ball[ae]|stronzat\w*|ridicol\w*|vergogn\w*|assurd\w*|non (sono|son|concord\w*)( d'accordo)?|disinform\w*|clickbait|propaganda|fake"
    r"|bugi\w*|minchiat\w*|inutil\w*|populis\w*|boiat\w*|non (ha|hanno) senso|non torna\w*|manca\w*|dimentic\w*|facile parlare|peccato|al contrario|invece|insopportabil\w*|solit[oaie]|bella roba|ma|pero|eppure|e l[ea])\b|🤡"
)
FAN_RE = r"quanto (sei|siete|e) (brav|bell|fort)"  # «ma quanto siete bravi» non è una domanda né una critica
HUMAN = [
    ("sofferenza personale", r"suicid|farla finita|togliermi la vita|voglio (morire|sparire)|via d'uscita|non ce la faccio|non dormo|autolesion|ansia|panico|depress|disperat|disperazion|mi viene da piangere|sono rovinat\w|(pien\w|sommers\w) (di|dai) debiti|ho perso (il lavoro|tutto|casa)|licenziat\w|sfratt|usura|strozzin"),
    ("lutto, o figli che non arrivano", r"\b(pers[oa]|mort[oa]|mancat[oa]) (il |la |un |una )?(mi[oa] |nostr[oa] )?(bambin\w|bimb\w|figli[oa]|gravidanza|marito|moglie|padre|madre|mamma|papa|fratello|sorella|compagn[oa])\b|\b(mi[oa]|nostr[oa]) \w+ (e|ci e) (mort|mancat)[oa]|steril\w*|infertil\w*|\babort\w+|fecondazione|\bpma\b|\bfivet\b|non (poss\w+|riusc\w+|riesc\w+|abbiamo potuto|ho potuto|siamo riuscit\w) (ad? )?(averne|(avere|fare) (un )?(figli\w?|bambin\w)|restare incinta)|(figli|bambini) (che )?non arrivano|(figlio|bambino) che non arriva\b"),
    ("minaccia o questione legale", r"\b(vi|ti) (denunci|querel|segnal|ammazz|spacc|trov)\w+|guardia di finanza|so dove (abit|viv)|diffamazion|mio avvocato|vie legali"),
    ("insulto a un gruppo di persone", r"\b(negr\w+|froci\w*|zingar\w+|ricchion\w*|mongoloid\w*|terron\w*)\b"),
]


@dataclass
class Verdict:
    label: str
    score: int = 0  # punti di spam
    signals: list = field(default_factory=list)
    human: str = ""  # motivo per cui deve rispondere una persona
    against: bool = False
    side: str = ""  # nei dilemmi, con chi dice di stare: lo riempie reply.judge, che sa sotto quale video sta il commento

    @property
    def evident_spam(self) -> bool:
        return self.label == SPAM and self.score >= EVIDENT


SHORT = {"xke": "perche", "xche": "perche", "xk": "perche", "perke": "perche", "pk": "perche", "nn": "non", "cmq": "comunque", "scs": "scusa", "scusami": "scusa", "qnt": "quanto", "x": "per", "ke": "che", "gg": "giorni"}


def clean(text: str) -> str:
    """Minuscolo, senza accenti né lettere allungate, abbreviazioni sciolte: «Xkééé» diventa «perche»."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = re.sub(r"([a-z!?])\1{2,}", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[a-z]+", lambda m: SHORT.get(m.group(), m.group()), text)).strip()


def spam_signals(text: str, copies: int = 1) -> list:
    """Indizi di spam con il loro peso. `copies`: quante volte lo stesso testo è comparso."""
    found = [(name, weight) for name, weight, pattern in SPAM_SIGNALS if re.search(pattern, clean(text))]
    if sum(0x1D400 <= ord(ch) <= 0x1D7FF for ch in text) >= 5:
        found.append(("caratteri decorati", 1))
    if copies >= 3 and len(text) >= 25:
        found.append((f"copiato {copies} volte", 2))
    return found


def _praises(t: str) -> bool:
    return bool(re.search(PRAISE_RE, t) or re.search(SOFT_PRAISE_RE, t) and (len(t.split()) <= 5 or re.search(ABOUT_US_RE, t)))


def classify(text: str, copies: int = 1) -> Verdict:
    t, signals = clean(text), spam_signals(text, copies)
    score = sum(weight for _, weight in signals)
    against, asks = bool(re.search(AGAINST_RE, t)), bool(re.search(QUESTION_RE, t))
    human = next((why for why, pattern in HUMAN if re.search(pattern, t)), "")
    if score >= 2 and not human:
        label = SPAM
    elif re.search(INFO_RE, t):
        label = INFO
    elif asks and not re.search(f"{RHETORICAL_RE}|{FAN_RE}|^brav", t):
        label = QUESTION
    elif _praises(t) and (not against or re.search(FAN_RE, t)):
        label = PRAISE
    else:
        label = DEBATE
    return Verdict(label, score, [name for name, _ in signals], human, against)
