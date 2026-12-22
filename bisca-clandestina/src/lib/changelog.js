// Novità mostrate a tutti nel pop-up "Novità" alla prima apertura dopo un aggiornamento.
//
// QUANDO AGGIUNGI UNA FUNZIONE: metti una voce IN CIMA con `v` = ultimo + 1.
// Ogni voce ha un titolo e una o più righe { icon, title, text, action? }.
// `action` (facoltativa) aggiunge un pulsante: vedi ACTIONS qui sotto.

export const ACTIONS = {
  profile: 'Metti la tua foto',
  tickets: 'I tuoi biglietti',
  install: 'Come si fa',
  tutorial: 'Apri la guida',
  poker: 'Apri il poker',
  balance: 'Il tuo saldo',
  bar: 'Ordina da bere',
  online: 'Chi è online',
};

export const CHANGELOG = [
  {
    v: 23,
    title: 'Fammi vedere, ma veloce',
    items: [
      { icon: '👀', title: 'Carte mostrate: 2 secondi', text: 'Quando chi ha vinto mostra le carte che avevate chiesto di vedere, restano scoperte 2 secondi e poi la mano nuova parte da sola: niente più «Passa alla mano successiva» in quel momento.', action: 'poker' },
    ],
  },
  {
    v: 22,
    title: 'Le fiches le scegliete voi',
    items: [
      { icon: '🎚️', title: 'Con quante fiches si parte', text: 'Quando apri un tavolo scegli le fiches a testa: 2.000, 5.000, 10.000, 20.000 o il numero che volete. Più fiches, partita più lunga: decidete in base a quanti siete e a quanto tempo avete. Nella lista dei tavoli si vede con quante si parte.', action: 'poker' },
    ],
  },
  {
    v: 21,
    title: 'Fiches nuove',
    items: [
      { icon: '🎰', title: 'Le fiches come le vostre', text: 'Al tavolo le fiches sono quelle della vostra leggenda: bianca 100, rossa 500, blu 1.000, verde 5.000, nera 10.000. Per puntare tocchi quelle (una più grande di quello che ti resta mette tutto), sul panno le pile hanno gli stessi colori.', action: 'poker' },
    ],
  },
  {
    v: 20,
    title: 'Si parte da 5.000',
    items: [
      { icon: '🪙', title: 'Si parte con 5.000 fiches', text: 'Nei tavoli nuovi ognuno parte con 5.000 fiches invece di 10.000, e anche il rebuy ridà 5.000. I bui partono sempre da 50/100: si arriva prima al sodo. I tavoli già aperti restano come sono.', action: 'poker' },
    ],
  },
  {
    v: 19,
    title: 'Server di appoggio',
    items: [
      { icon: '🛟', title: 'Se la chiamata resta su «mi collego…»', text: 'Vuol dire che i due telefoni non trovano una strada diretta (ripetitori Wi-Fi, dati del telefono, reti che isolano i dispositivi, anche nella stessa casa). Ora la chiamata lo dice dopo pochi secondi e propone il server di appoggio.' },
      { icon: '🔧', title: 'Si attiva una volta per tutti', text: 'Dalla chiamata tocca «Server di appoggio»: crei un account gratis su expressturn.com, copi server, utente e password e tocchi «Salva e prova». Da lì la voce passa dal server quando serve, per tutto il gruppo, e resta cifrata da telefono a telefono.' },
      { icon: '🧭', title: 'Da dove passa la voce', text: 'Accanto a ogni persona in chiamata vedi «diretto» o «via server».' },
    ],
  },
  {
    v: 18,
    title: 'Telefonata al tavolo',
    items: [
      { icon: '📞', title: 'La chiamata del tavolo', text: 'Al tavolo da poker, in alto, c’è il telefono: tocca «Apri la chiamata» ed è come una telefonata di gruppo. Chi è allo stesso tavolo entra, parla e sente tutti, e intanto si gioca. Il telefono diventa verde col numero di chi è dentro.', action: 'poker' },
      { icon: '🎤', title: 'Muto e riattacca', text: 'Accanto al tuo nome c’è il microfono: un tocco e sei in muto. Chi parla si illumina di verde al tavolo, chi è in chiamata ha le cuffie accanto al nome. Se esci dal tavolo la chiamata resta accesa: la barra verde ti riporta dentro o ti fa riattaccare.' },
      { icon: '🎧', title: 'Per sentirsi bene', text: 'Con le cuffie niente eco, e col Wi-Fi va meglio. Su iPhone tieni l’app aperta: in secondo piano il microfono si ferma. Se con qualcuno non si collega, è colpa della rete del telefono: l’app riprova da sola.' },
    ],
  },
  {
    v: 17,
    title: 'Esci solo da qui',
    items: [{ icon: '🚪', title: 'Esci solo da questo telefono', text: '«Esci» ora chiude l’accesso solo sul telefono che hai in mano: gli altri tuoi telefoni restano dentro. E se il tuo account viene cancellato, l’app ti riporta all’accesso e ti dice come rientrare.' }],
  },
  {
    v: 16,
    title: 'Accesso più chiaro',
    items: [{ icon: '🧭', title: 'Se qualcosa blocca la registrazione', text: 'Se su Supabase è ancora accesa la conferma via email, la schermata d’accesso lo dice subito e spiega a chi gestisce il gruppo cosa spegnere. Chi era rimasto bloccato trova i passi per sistemare.' }],
  },
  {
    v: 15,
    title: 'Ognuno il suo account',
    items: [
      { icon: '🔐', title: 'Email e password', text: 'Appena chi gestisce il gruppo aggiorna Supabase, su ogni telefono si entra con email e password. Su quel telefono resti dentro finché non esci (dal tuo profilo).' },
      { icon: '🙋', title: 'Il tuo nome è solo tuo', text: 'La prima volta scegli chi sei: il nome resta legato al tuo account. Nessun altro può più sedersi al tavolo, pagare o scrivere in chat col tuo nome, e chi non è del gruppo non vede niente. Partite, serate e saldi restano.' },
    ],
  },
  {
    v: 14,
    title: 'Fammi vedere!',
    items: [
      { icon: '🃏', title: 'Carte più grandi', text: 'Le tue carte sono più grandi e non si coprono più; quelle degli avversari, quando si scoprono, si leggono bene sul tavolo.' },
      { icon: '🙏', title: 'Chiedi di mostrare le carte', text: 'Nei tavoli nuovi, quando una mano finisce senza showdown, hai 40 secondi per chiedere a chi ha vinto di mostrare le carte: sceglie lui se farle vedere (10 secondi per guardarle) o no, e si riparte. C’è sempre «Passa alla mano successiva».', action: 'poker' },
      { icon: '🔀', title: 'Mescolata da manuale', text: 'Il mazzo si mescola con l’algoritmo da manuale (Fisher–Yates) e numeri casuali sicuri: ogni ordine delle 52 carte è ugualmente probabile. Chi ha creato il gruppo su Supabase deve aggiornare il poker una volta: le istruzioni sono nella scheda Poker.' },
    ],
  },
  {
    v: 13,
    title: 'Raise!',
    items: [{ icon: '🃏', title: 'Il tasto si chiama Raise', text: 'Al tavolo il tasto veloce «2× buio» ora si chiama «Raise»: punta il doppio del buio grande e, se qualcuno ha già rilanciato di più, fa il rilancio minimo.' }],
  },
  {
    v: 12,
    title: 'Chi deve a chi e le fiches',
    items: [
      { icon: '💸', title: 'Chi deve a chi', text: 'A fine partita a soldi chi ha vinto vede quanto ha vinto e chi gli deve mandare quanto; chi ha perso vede chi ha vinto e quanto gli deve mandare. I soldi ve li passate voi, poi toccate «Li ho mandati» o «Ricevuti»: i conti aperti restano nella scheda Poker.', action: 'poker' },
      { icon: '🪙', title: 'Si punta con le fiches', text: 'Niente più barra: premi Punta o Rilancia e metti le fiches da 5, 10, 50, 100, 500 e 1000, ognuna col suo colore. Puntate e piatto sul tavolo ora si vedono in grande.' },
      { icon: '🔥', title: 'Tasti veloci', text: '«2× buio» punta il doppio del buio grande, «3-bet» tre volte il piatto, «All-in» tutto quello che hai, con l’effetto sonoro per tutto il tavolo.' },
    ],
  },
  {
    v: 11,
    title: 'La chat del tavolo',
    items: [
      { icon: '💬', title: 'Scrivi al tavolo', text: 'Al tavolo da poker, in alto, c’è il tasto 💬: scrivi agli altri o tocca una frase pronta («Muoviti!», «Che culo!»…). Se un messaggio arriva mentre giochi, compare l’avviso: toccalo e si apre la chat.', action: 'poker' },
      { icon: '🎤', title: 'I vocali', text: 'Nella chat tocca il microfono, parla (fino a 30 secondi) e premi invia. Gli altri lo ascoltano con un tocco, anche col telefono in silenzioso.' },
    ],
  },
  {
    v: 10,
    title: 'Il Bar e chi è online',
    items: [
      { icon: '🍺', title: 'Il Bar', text: 'Al tavolo da poker c’è il tasto Bar: birra, vino, coca, acqua o tè. La bibita compare disegnata al tuo posto e gli altri vedono cosa bevi (e tu cosa bevono loro).', action: 'bar' },
      { icon: '🟢', title: 'Chi è online', text: 'In alto, sotto «I Ludopatici», il pallino verde dice quanti del gruppo hanno l’app aperta adesso. Toccalo per vedere chi c’è e quando hai visto gli altri l’ultima volta. Il pallino c’è anche ai tavoli.', action: 'online' },
    ],
  },
  {
    v: 9,
    title: 'Check!',
    items: [{ icon: '✋', title: 'Il tasto si chiama Check', text: 'Al tavolo da poker, quando tocca a te e nessuno ha puntato, il tasto «Passa» ora si chiama «Check», come al poker vero.' }],
  },
  {
    v: 8,
    title: 'Regalo della casa',
    items: [
      { icon: '🎁', title: '20€ a tutti', text: 'Nel poker online ognuno parte con 20€ di saldo, anche chi non ha ancora giocato: l’ingresso si scala da lì e le vincite si aggiungono. Prima di sederti vedi quanto ti resta.', action: 'balance' },
    ],
  },
  {
    v: 7,
    title: 'Poker online',
    items: [
      { icon: '♠️', title: 'Texas Hold’em tra di voi', text: 'Nuova scheda Poker: apri un tavolo, decidi l’ingresso in euro e giocate ognuno dal suo telefono. Fiches, bui che salgono, rilanci, all-in e showdown: tutte le regole del Texas.', action: 'poker' },
      { icon: '📲', title: 'Invito al tavolo', text: 'Dalla sala d’attesa mandi il link su WhatsApp: chi lo apre si ritrova nella sala d’attesa e si siede con un tocco. Chi ha l’app aperta vede l’avviso.' },
      { icon: '💶', title: 'Partite e saldo nel profilo', text: 'Nel tuo profilo trovi le partite fatte, le vittorie e il saldo aggiornato: ingresso, rebuy e premi, con il saldo prima e dopo ogni movimento.', action: 'balance' },
    ],
  },
  {
    v: 6,
    title: 'Biglietto d’ingresso',
    items: [
      { icon: '🎟️', title: 'I biglietti della serata', text: 'Chi organizza manda il biglietto: arriva su WhatsApp con l’immagine e qui nell’app compare l’invito, con Ci sono / Pacco.' },
      { icon: '✂️', title: 'Strappalo all’ingresso', text: 'Quando arrivi alla serata apri il tuo biglietto nella scheda Serata e strappalo: tutti vedono chi è già lì.' },
      { icon: '🗂️', title: 'La tua collezione', text: 'Ogni biglietto strappato resta nel tuo profilo: tocca la tua faccina in alto a destra.', action: 'tickets' },
    ],
  },
  {
    v: 5,
    title: 'Registrazione e app sulla Home',
    items: [
      { icon: '🪪', title: 'Registrazione al primo avvio', text: 'Chi apre l’app per la prima volta sceglie il suo nome e mette la sua foto. A chi è già registrato senza foto la chiediamo una volta.' },
      { icon: '📲', title: 'Tasto «Mettila sulla Home»', text: 'In fondo alla scheda Serata: la guida passo passo, con le schermate, per iPhone e per Android.', action: 'install' },
    ],
  },
  {
    v: 4,
    title: 'Novità sempre in vista',
    items: [
      { icon: '🎉', title: 'Questo pop-up', text: 'Da oggi, quando aggiungiamo qualcosa, lo trovi qui appena apri l’app. Se l’app è già aperta compare il pulsante «Aggiorna».' },
      { icon: '📲', title: 'Mettila sulla Home', text: 'Su iPhone: Safari → Condividi → «Aggiungi alla schermata Home». Si apre come un’app vera, senza barre del browser.', action: 'install' },
    ],
  },
  {
    v: 3,
    title: 'Foto profilo',
    items: [
      { icon: '📸', title: 'La tua faccia, finalmente', text: 'Registrati con una foto presa dal telefono, oppure tocca la tua faccina in alto a destra per metterla o cambiarla.', action: 'profile' },
      { icon: '🖼️', title: 'Foto anche agli amici', text: 'Chi organizza può mettere la foto agli altri da ⚙️ → Giocatori, toccando la faccina.' },
    ],
  },
  {
    v: 2,
    title: 'Guida all’app',
    items: [{ icon: '📖', title: 'Come funziona', text: 'In fondo alla scheda Serata c’è «Come funziona l’app?»: la guida passo passo.', action: 'tutorial' }],
  },
  {
    v: 1,
    title: 'Titolo della serata',
    items: [{ icon: '🏷️', title: 'Dai un nome alla serata', text: 'Con la matita ✏️ chi organizza può scrivere un titolo, es. «Torneo di Natale».' }],
  },
];

export const LATEST = CHANGELOG[0].v;

// Chi ha già visto la guida (arrivata con la v2) conosce tutto fino a lì.
export const BASELINE = 2;

/** Le novità non ancora viste (dalla più recente), o null se non c'è niente di nuovo. */
export function unseenSince(seenRaw) {
  const seen = Number(seenRaw) > 0 ? Number(seenRaw) : BASELINE;
  const list = CHANGELOG.filter((r) => r.v > seen);
  return list.length ? list : null;
}
