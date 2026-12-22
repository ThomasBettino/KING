const e=`-- I Ludopatici: poker online (Texas Hold'em) tra amici, e gli account del gruppo.
-- Da eseguire nel SQL Editor di Supabase dopo schema.sql. Si può rieseguire senza perdere partite, serate e saldi.
--
-- Account (versione 3): ognuno entra con email e password (Supabase Auth) e lega il suo account a un giocatore
-- del gruppo, una volta sola. Da lì in poi il server sa chi sei: nessuno può sedersi, giocare, scrivere in chat
-- o segnare pagamenti col nome di un altro, e chi non è del gruppo non vede niente.
--
-- Come funziona:
--   * poker_log è il registro pubblico di ogni tavolo: una riga per mossa, numerate (seq) e mai modificate.
--     Tutti leggono il registro e ricalcolano la partita con le stesse regole (vedi src/lib/poker/engine.js).
--   * poker_deck tiene i mazzi mescolati: non si legge da fuori. Ognuno riceve solo le sue due carte
--     (poker_hole, con la chiave segreta che il suo telefono ha scelto sedendosi); le carte in tavola e
--     quelle mostrate allo showdown finiscono nel registro solo quando si scoprono.
--   * Si scrive solo con le funzioni qui sotto. Una mossa entra solo se ha il numero giusto (l'ultimo + 1):
--     due telefoni che scrivono insieme non si pestano i piedi.

create table if not exists public.poker_log (
  tid    text        not null,              -- id del tavolo
  seq    int         not null,              -- numero della mossa (0 = creazione del tavolo)
  room   text        not null,              -- stanza del gruppo
  kind   text        not null,              -- tipo di mossa
  action jsonb       not null,
  at     timestamptz not null default now(), -- ora del server
  primary key (tid, seq)
);
create index if not exists poker_log_room on public.poker_log (room, kind);

create table if not exists public.poker_deck (
  tid      text   not null,
  dseq     int    not null,                 -- seq della mossa "deal" (una mano)
  deck     text[] not null,
  revealed int    not null default 0,       -- carte del tavolo già scoperte: 0, 3, 4, 5
  primary key (tid, dseq)
);

alter table public.poker_log enable row level security;
alter table public.poker_deck enable row level security;
drop policy if exists "poker log read" on public.poker_log; -- (fino alla versione 2 lo leggeva chiunque: ora solo il gruppo, vedi in fondo)
-- nessuna policy di scrittura: si scrive con le funzioni. Il mazzo non si legge mai da fuori.
revoke all on public.poker_log from anon, authenticated;
revoke all on public.poker_deck from anon, authenticated;

-- ───────────── account: chi è chi nel gruppo ─────────────

-- un giocatore del gruppo (pid) ↔ un account (auth.users). Uno a uno dentro ogni gruppo.
-- Se si cancella un account (Authentication → Users), il suo giocatore torna libero.
create table if not exists public.members (
  room       text        not null,              -- codice del gruppo
  pid        text        not null,              -- id del giocatore nel gruppo
  user_id    uuid        not null references auth.users (id) on delete cascade,
  name       text        not null default '',   -- solo per riconoscerlo a colpo d'occhio
  created_at timestamptz not null default now(),
  primary key (room, pid),
  unique (room, user_id)
);
alter table public.members enable row level security;
revoke all on public.members from anon, authenticated; -- si legge e si scrive solo con le funzioni

-- il mio giocatore in quel gruppo (null se non sono del gruppo)
create or replace function public.bisca__me(p_room text) returns text
language sql stable security definer set search_path = public as $$
  select pid from members where room = p_room and user_id = auth.uid()
$$;

-- la riga di rooms è di un gruppo di cui faccio parte? (il gruppo stesso o una sua riga "<gruppo>~...")
create or replace function public.bisca__can_read(p_id text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from members m where m.user_id = auth.uid() and (p_id = m.room or starts_with(p_id, m.room || '~')))
$$;

-- posso scrivere questa riga? Quelle personali solo col mio nome:
--   <gruppo>~presenza~<io>, chat con pid = io, pagamenti segnati da me e dove pago o ricevo io
create or replace function public.bisca__can_write(p_id text, p_data jsonb) returns boolean
language plpgsql stable security definer set search_path = public as $$
declare
  m record;
  rest text;
begin
  for m in select room, pid from members where user_id = auth.uid() loop
    if p_id = m.room then return true; end if;
    if starts_with(p_id, m.room || '~') then
      rest := substr(p_id, length(m.room) + 2);
      if starts_with(rest, 'presenza~') then return rest = 'presenza~' || m.pid; end if;
      if starts_with(rest, 'chat~') then return p_data->>'pid' = m.pid; end if;
      if starts_with(rest, 'pagato~') then
        return p_data->>'by' = m.pid and m.pid in (split_part(rest, '~', 3), split_part(rest, '~', 4));
      end if;
      return true;
    end if;
  end loop;
  return false;
end $$;

-- ───────────── funzioni interne ─────────────

create or replace function public.poker__hash(p_secret text) returns text
language sql immutable set search_path = public as $$
  select encode(sha256(convert_to(coalesce(p_secret, ''), 'UTF8')), 'hex')
$$;

-- chi è seduto con questa chiave: l'ultima chiave registrata da quel giocatore (create, join o rekey)
create or replace function public.poker__who(p_tid text, p_secret text) returns text
language sql stable security definer set search_path = public as $$
  select l.action->>'pid' from poker_log l
  where l.tid = p_tid and l.kind in ('create', 'join', 'rekey')
    and l.action->>'hash' = poker__hash(p_secret)
    and not exists (
      select 1 from poker_log m
      where m.tid = p_tid and m.kind in ('create', 'join', 'rekey')
        and m.action->>'pid' = l.action->>'pid' and m.seq > l.seq
    )
  order by l.seq desc
  limit 1
$$;

-- aggiunge una mossa: entra solo se p_seq è esattamente l'ultima + 1 (altrimenti 409 e si riprova)
create or replace function public.poker__put(p_tid text, p_seq int, p_kind text, p_action jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_room text;
  v_last int;
  r poker_log;
begin
  select room into v_room from poker_log where tid = p_tid and seq = 0;
  if v_room is null then raise exception 'tavolo inesistente'; end if;
  select max(seq) into v_last from poker_log where tid = p_tid;
  if p_seq is distinct from v_last + 1 then
    raise exception 'mossa fuori sequenza (attesa %)', v_last + 1 using errcode = 'unique_violation';
  end if;
  insert into poker_log (tid, seq, room, kind, action)
  values (p_tid, p_seq, v_room, p_kind, (coalesce(p_action, '{}'::jsonb) - 'type') || jsonb_build_object('type', p_kind))
  returning * into r;
  return jsonb_build_object('seq', r.seq, 'action', r.action, 'at', r.at);
end $$;

-- posizione di un giocatore nella mano (0, 1, ...) secondo la mossa "deal"
create or replace function public.poker__slot(p_tid text, p_dseq int, p_pid text) returns int
language sql stable security definer set search_path = public as $$
  select (t.ord - 1)::int
  from poker_log l, jsonb_array_elements_text(l.action->'pids') with ordinality as t(pid, ord)
  where l.tid = p_tid and l.seq = p_dseq and l.kind = 'deal' and t.pid = p_pid
$$;

-- il mio giocatore nel gruppo del tavolo (null se non sono del gruppo)
create or replace function public.poker__me(p_tid text) returns text
language sql stable security definer set search_path = public as $$
  select m.pid from poker_log l join members m on m.room = l.room
  where l.tid = p_tid and l.seq = 0 and m.user_id = auth.uid()
$$;

-- un mazzo mescolato "da manuale": Fisher–Yates (dall'ultima carta alla seconda, ognuna si scambia con una
-- scelta a caso tra quelle rimaste, lei compresa), come pescare una carta alla volta da un mazzo vero.
-- I numeri casuali sono quelli sicuri del server (gen_random_uuid usa il generatore crittografico):
-- 32 bit alla volta, e quelli che cadrebbero nella coda corta si scartano e si ripescano, così ogni
-- carta ha esattamente la stessa probabilità. Risultato: ognuno dei 52! ordini possibili è ugualmente probabile.
create or replace function public.poker__shuffle() returns text[]
language plpgsql volatile set search_path = public as $$
declare
  v_deck text[];
  i int;
  j int;
  r bigint;
  lim bigint;
  t text;
begin
  select array_agg(rk || st order by si, ri) into v_deck
  from unnest(array['2','3','4','5','6','7','8','9','T','J','Q','K','A']) with ordinality as a(rk, ri),
       unnest(array['s','h','d','c']) with ordinality as b(st, si);
  for i in reverse 52..2 loop
    lim := 4294967296 - (4294967296 % i); -- il più grande multiplo di i che sta in 32 bit
    loop
      r := ('x' || left(replace(gen_random_uuid()::text, '-', ''), 8))::bit(32)::bigint; -- i primi 32 bit sono tutti casuali
      exit when r < lim;
    end loop;
    j := (r % i)::int + 1;
    t := v_deck[i];
    v_deck[i] := v_deck[j];
    v_deck[j] := t;
  end loop;
  return v_deck;
end $$;

-- ───────────── funzioni per l'app ─────────────

-- 2: mazzo mescolato con Fisher–Yates (poker__shuffle) e mosse "ask" / "pass" (chiedi di mostrare le carte)
-- 3: account con email e password; il server sa chi sei (members) e lo controlla in ogni funzione
create or replace function public.poker_version() returns int
language sql immutable as $$ select 3 $$;

create or replace function public.poker_now() returns timestamptz
language sql stable as $$ select now() $$;

-- crea un tavolo (seq 0). p_action: { pid, name, hash, cfg }
create or replace function public.poker_create(p_room text, p_tid text, p_action jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  r poker_log;
  v_pid text;
begin
  if coalesce(p_room, '') = '' or coalesce(p_tid, '') = '' or length(coalesce(p_action->>'hash', '')) <> 64 then
    raise exception 'dati mancanti';
  end if;
  v_pid := bisca__me(p_room); -- il tavolo lo apre il mio giocatore, non quello scritto dal telefono
  if v_pid is null then raise exception 'non sei del gruppo: accedi col tuo account'; end if;
  insert into poker_log (tid, seq, room, kind, action)
  values (p_tid, 0, p_room, 'create', (p_action - 'type' - 'pid') || jsonb_build_object('type', 'create', 'pid', v_pid))
  returning * into r;
  return jsonb_build_object('seq', r.seq, 'action', r.action, 'at', r.at);
end $$;

-- si siede al tavolo con l'impronta (sha256) della sua chiave segreta
create or replace function public.poker_join(p_tid text, p_seq int, p_pid text, p_name text, p_hash text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_pid text;
begin
  if length(coalesce(p_hash, '')) <> 64 then raise exception 'dati mancanti'; end if;
  v_pid := poker__me(p_tid);
  if v_pid is null then raise exception 'non sei del gruppo: accedi col tuo account'; end if;
  if coalesce(p_pid, v_pid) <> v_pid then raise exception 'ti siedi solo col tuo nome'; end if;
  if (select kind from poker_log
      where tid = p_tid and kind in ('join', 'leave') and action->>'pid' = v_pid
      order by seq desc limit 1) = 'join' then
    raise exception 'sei già seduto a questo tavolo';
  end if;
  return poker__put(p_tid, p_seq, 'join', jsonb_build_object('pid', v_pid, 'name', left(coalesce(p_name, ''), 40), 'hash', p_hash));
end $$;

-- mossa di un giocatore, firmata con la sua chiave segreta (il server ci mette il suo id)
create or replace function public.poker_act(p_tid text, p_seq int, p_secret text, p_action jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_kind text := p_action->>'type';
  v_pid text;
begin
  if v_kind is null or v_kind not in ('act', 'leave', 'start', 'cancel', 'back', 'away', 'rebuy', 'norebuy', 'ask', 'pass') then
    raise exception 'mossa non valida';
  end if;
  v_pid := poker__who(p_tid, p_secret);
  if v_pid is null then raise exception 'non sei seduto a questo tavolo'; end if;
  if v_pid is distinct from poker__me(p_tid) then raise exception 'questo posto non è tuo: accedi col tuo account'; end if;
  return poker__put(p_tid, p_seq, v_kind,
    (p_action - 'pid') || jsonb_build_object('pid', v_pid, 'r', floor(random() * 1000000000)::int));
end $$;

-- mosse "di servizio" che chiunque al tavolo può scrivere (tempo scaduto, fine partita):
-- le regole le controllano tutti i telefoni, una mossa non valida viene ignorata
create or replace function public.poker_sys(p_tid text, p_seq int, p_action jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_kind text := p_action->>'type';
begin
  if v_kind is null or v_kind not in ('timeout', 'end') then raise exception 'mossa non valida'; end if;
  if poker__me(p_tid) is null then raise exception 'non sei del gruppo: accedi col tuo account'; end if;
  return poker__put(p_tid, p_seq, v_kind, p_action);
end $$;

-- nuova mano: il server mescola un mazzo nuovo e lo tiene per sé
create or replace function public.poker_deal(p_tid text, p_seq int, p_hand int, p_pids text[]) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_n int := coalesce(array_length(p_pids, 1), 0);
  v_deck text[];
  v_res jsonb;
begin
  if poker__me(p_tid) is null then raise exception 'non sei del gruppo: accedi col tuo account'; end if;
  if v_n < 2 or v_n > 10 then raise exception 'giocatori non validi'; end if;
  if (select count(distinct x) from unnest(p_pids) x) <> v_n then raise exception 'giocatori doppi'; end if;
  if exists (
    select 1 from unnest(p_pids) x
    where not exists (select 1 from poker_log where tid = p_tid and kind = 'join' and action->>'pid' = x)
  ) then
    raise exception 'giocatore non seduto';
  end if;
  v_deck := poker__shuffle();
  v_res := poker__put(p_tid, p_seq, 'deal', jsonb_build_object('hand', p_hand, 'pids', to_jsonb(p_pids)));
  insert into poker_deck (tid, dseq, deck) values (p_tid, p_seq, v_deck);
  return v_res;
end $$;

-- le tue due carte (solo con la tua chiave). null se non sei in questa mano
create or replace function public.poker_hole(p_tid text, p_dseq int, p_secret text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_pid text;
  v_deck text[];
  i int;
begin
  v_pid := poker__who(p_tid, p_secret);
  if v_pid is null then raise exception 'non sei seduto a questo tavolo'; end if;
  if v_pid is distinct from poker__me(p_tid) then raise exception 'queste carte non sono tue'; end if;
  select deck into v_deck from poker_deck where tid = p_tid and dseq = p_dseq;
  if v_deck is null then raise exception 'mano inesistente'; end if;
  i := poker__slot(p_tid, p_dseq, v_pid);
  if i is null then return 'null'::jsonb; end if;
  return jsonb_build_array(v_deck[2 * i + 1], v_deck[2 * i + 2]);
end $$;

-- scopre le carte in tavola: flop (3), turn (4), river (5), sempre in quest'ordine e una volta sola
create or replace function public.poker_board(p_tid text, p_seq int, p_dseq int, p_n int) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  d poker_deck;
  v_all text[];
begin
  if poker__me(p_tid) is null then raise exception 'non sei del gruppo: accedi col tuo account'; end if;
  select * into d from poker_deck where tid = p_tid and dseq = p_dseq for update;
  if not found then raise exception 'mano inesistente'; end if;
  if p_n is distinct from (case d.revealed when 0 then 3 when 3 then 4 when 4 then 5 end) then
    raise exception 'carte già scoperte' using errcode = 'unique_violation';
  end if;
  v_all := (array[d.deck[52], d.deck[51], d.deck[50], d.deck[49], d.deck[48]])[1:p_n];
  update poker_deck set revealed = p_n where tid = p_tid and dseq = p_dseq;
  return poker__put(p_tid, p_seq, 'board', jsonb_build_object(
    'dseq', p_dseq, 'n', p_n, 'cards', to_jsonb(v_all[(d.revealed + 1):p_n]), 'board', to_jsonb(v_all)));
end $$;

-- showdown: mostra a tutti le carte dei giocatori rimasti in mano
create or replace function public.poker_show(p_tid text, p_seq int, p_dseq int, p_pids text[]) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_deck text[];
  v_cards jsonb := '{}'::jsonb;
  v_pid text;
  i int;
begin
  if poker__me(p_tid) is null then raise exception 'non sei del gruppo: accedi col tuo account'; end if;
  select deck into v_deck from poker_deck where tid = p_tid and dseq = p_dseq;
  if v_deck is null then raise exception 'mano inesistente'; end if;
  if coalesce(array_length(p_pids, 1), 0) = 0 then raise exception 'nessun giocatore'; end if;
  foreach v_pid in array p_pids loop
    i := poker__slot(p_tid, p_dseq, v_pid);
    if i is null then raise exception 'giocatore non in mano'; end if;
    v_cards := v_cards || jsonb_build_object(v_pid, jsonb_build_array(v_deck[2 * i + 1], v_deck[2 * i + 2]));
  end loop;
  return poker__put(p_tid, p_seq, 'show', jsonb_build_object('dseq', p_dseq, 'cards', v_cards));
end $$;

-- mostra le proprie carte per scelta (es. dopo aver vinto senza showdown)
create or replace function public.poker_mine(p_tid text, p_seq int, p_dseq int, p_secret text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_pid text;
  v_deck text[];
  i int;
begin
  v_pid := poker__who(p_tid, p_secret);
  if v_pid is null then raise exception 'non sei seduto a questo tavolo'; end if;
  if v_pid is distinct from poker__me(p_tid) then raise exception 'queste carte non sono tue'; end if;
  select deck into v_deck from poker_deck where tid = p_tid and dseq = p_dseq;
  if v_deck is null then raise exception 'mano inesistente'; end if;
  i := poker__slot(p_tid, p_dseq, v_pid);
  if i is null then raise exception 'non eri in questa mano'; end if;
  return poker__put(p_tid, p_seq, 'show', jsonb_build_object(
    'dseq', p_dseq, 'own', true, 'cards', jsonb_build_object(v_pid, jsonb_build_array(v_deck[2 * i + 1], v_deck[2 * i + 2]))));
end $$;

-- nuovo telefono: il giocatore registra una chiave nuova (tutti al tavolo lo vedono)
create or replace function public.poker_rekey(p_tid text, p_seq int, p_pid text, p_hash text) returns jsonb
language plpgsql security definer set search_path = public as $$
begin
  if length(coalesce(p_hash, '')) <> 64 then raise exception 'dati mancanti'; end if;
  if p_pid is distinct from poker__me(p_tid) then raise exception 'puoi cambiare telefono solo per te'; end if;
  if not exists (select 1 from poker_log where tid = p_tid and kind in ('create', 'join') and action->>'pid' = p_pid) then
    raise exception 'giocatore non al tavolo';
  end if;
  return poker__put(p_tid, p_seq, 'rekey', jsonb_build_object('pid', p_pid, 'hash', p_hash));
end $$;

-- ───────────── il gruppo: chi sono e "questo sono io" ─────────────

-- chi sono in questo gruppo, quali giocatori hanno già un account e i giocatori del gruppo (per scegliere il proprio nome).
-- Basta conoscere il codice del gruppo (sta nel link d'invito), come prima.
create or replace function public.bisca_status(p_room text) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v_doc jsonb;
begin
  if auth.uid() is null then raise exception 'accedi prima col tuo account'; end if;
  select data into v_doc from rooms where id = p_room;
  return jsonb_build_object(
    'me', bisca__me(p_room),
    'exists', v_doc is not null,
    'claimed', coalesce((select jsonb_agg(pid) from members where room = p_room), '[]'::jsonb),
    'players', coalesce((
      select jsonb_agg(jsonb_build_object('id', p->>'id', 'name', p->>'name', 'emoji', p->>'emoji', 'photo', p->>'photo'))
      from jsonb_array_elements(coalesce(v_doc->'players', '[]'::jsonb)) p
      where coalesce(p->>'del', 'false') <> 'true'
    ), '[]'::jsonb)
  );
end $$;

-- "questo sono io": lega il mio account a un giocatore del gruppo. Una volta sola, e solo se nessun altro l'ha già preso.
-- Chi è già del gruppo resta quello che è (non si cambia nome-giocatore).
create or replace function public.bisca_claim(p_room text, p_pid text, p_name text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_me text;
begin
  if auth.uid() is null then raise exception 'accedi prima col tuo account'; end if;
  if coalesce(p_room, '') = '' or coalesce(p_pid, '') = '' or position('~' in p_pid) > 0 or length(p_pid) > 40 then
    raise exception 'dati mancanti';
  end if;
  v_me := bisca__me(p_room);
  if v_me is not null then return jsonb_build_object('me', v_me); end if;
  begin
    insert into members (room, pid, user_id, name) values (p_room, p_pid, auth.uid(), left(coalesce(p_name, ''), 40));
  exception when unique_violation then
    raise exception 'questo nome ha già un account: se sei tu, entra con la tua email';
  end;
  return jsonb_build_object('me', p_pid);
end $$;

-- rooms (serate, presenza, chat, pagamenti): solo chi è del gruppo. Per un gruppo nuovo prima si fa "questo sono io"
-- (bisca_claim funziona anche se il gruppo non c'è ancora), poi si salva il gruppo.
drop policy if exists "rooms read" on public.rooms;
drop policy if exists "rooms insert" on public.rooms;
drop policy if exists "rooms update" on public.rooms;
drop policy if exists "rooms: legge chi è del gruppo" on public.rooms;
drop policy if exists "rooms: scrive chi è del gruppo" on public.rooms;
drop policy if exists "rooms: aggiorna chi è del gruppo" on public.rooms;
create policy "rooms: legge chi è del gruppo" on public.rooms for select to authenticated
  using (public.bisca__can_read(id));
create policy "rooms: scrive chi è del gruppo" on public.rooms for insert to authenticated
  with check (public.bisca__can_write(id, data));
create policy "rooms: aggiorna chi è del gruppo" on public.rooms for update to authenticated
  using (public.bisca__can_read(id)) with check (public.bisca__can_write(id, data));
revoke all on public.rooms from anon;
grant select, insert, update on public.rooms to authenticated;

-- il registro dei tavoli: lo legge solo chi è del gruppo
drop policy if exists "poker log: legge chi è del gruppo" on public.poker_log;
create policy "poker log: legge chi è del gruppo" on public.poker_log for select to authenticated
  using (public.bisca__me(room) is not null);
grant select on public.poker_log to authenticated;

-- permessi: le funzioni interne no, quelle delle regole e dell'app solo a chi ha un account
revoke all on function public.poker__hash(text) from public, anon, authenticated;
revoke all on function public.poker__who(text, text) from public, anon, authenticated;
revoke all on function public.poker__put(text, int, text, jsonb) from public, anon, authenticated;
revoke all on function public.poker__slot(text, int, text) from public, anon, authenticated;
revoke all on function public.poker__shuffle() from public, anon, authenticated;
revoke all on function public.poker__me(text) from public, anon, authenticated;
revoke all on function
  public.bisca__me(text), public.bisca__can_read(text), public.bisca__can_write(text, jsonb),
  public.bisca_status(text), public.bisca_claim(text, text, text),
  public.poker_create(text, text, jsonb), public.poker_join(text, int, text, text, text),
  public.poker_act(text, int, text, jsonb), public.poker_sys(text, int, jsonb),
  public.poker_deal(text, int, int, text[]), public.poker_hole(text, int, text),
  public.poker_board(text, int, int, int), public.poker_show(text, int, int, text[]),
  public.poker_mine(text, int, int, text), public.poker_rekey(text, int, text, text)
from public, anon;
grant execute on function
  public.bisca__me(text), public.bisca__can_read(text), public.bisca__can_write(text, jsonb),
  public.bisca_status(text), public.bisca_claim(text, text, text),
  public.poker_create(text, text, jsonb), public.poker_join(text, int, text, text, text),
  public.poker_act(text, int, text, jsonb), public.poker_sys(text, int, jsonb),
  public.poker_deal(text, int, int, text[]), public.poker_hole(text, int, text),
  public.poker_board(text, int, int, int), public.poker_show(text, int, int, text[]),
  public.poker_mine(text, int, int, text), public.poker_rekey(text, int, text, text)
to authenticated;
-- la versione dello script e l'ora del server servono anche prima di entrare
grant execute on function public.poker_version(), public.poker_now() to anon, authenticated;

-- l'API vede subito le funzioni nuove
notify pgrst, 'reload schema';
`;export{e as default};
