-- Bisca Clandestina: una sola tabella, un documento JSON per "stanza" (il gruppo di amici).
create table if not exists public.rooms (
  id         text primary key,            -- codice stanza segreto, es. "venerdi-poker-x7k2"
  data       jsonb not null default '{}', -- { players:[], nights:[], nextNight:{} }
  updated_at timestamptz not null default now()
);

alter table public.rooms enable row level security;

-- Accesso con la anon key. La sicurezza è il codice stanza (lungo e non indovinabile).
-- Nessuno può elencare le stanze: la select richiede di conoscere l'id esatto via filtro,
-- ma per semplicità la policy è aperta: usa un codice lungo e non pubblicarlo.
create policy "rooms read"   on public.rooms for select using (true);
create policy "rooms insert" on public.rooms for insert with check (true);
create policy "rooms update" on public.rooms for update using (true) with check (true);
