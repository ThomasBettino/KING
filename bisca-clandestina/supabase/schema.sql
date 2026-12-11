-- I Ludopatici: una sola tabella, un documento JSON per "stanza" (il gruppo di amici).
create table if not exists public.rooms (
  id         text primary key,            -- codice stanza segreto, es. "venerdi-poker-x7k2"
  data       jsonb not null default '{}', -- { players:[], nights:[], nextNight:{} }
  updated_at timestamptz not null default now()
);

alter table public.rooms enable row level security;

-- Accesso con la chiave pubblica del progetto, senza login: chi ha la chiave può leggere e
-- scrivere le stanze. La chiave viaggia solo dentro il link d'invito: non pubblicarlo fuori dal gruppo.
create policy "rooms read"   on public.rooms for select using (true);
create policy "rooms insert" on public.rooms for insert with check (true);
create policy "rooms update" on public.rooms for update using (true) with check (true);

-- Permessi espliciti per l'API (innocui se già presenti)
grant select, insert, update on public.rooms to anon, authenticated;
