-- Facoltativo: controlla che il mazzo sia mescolato bene (da eseguire nel SQL Editor dopo poker.sql).
-- Mescola 60.000 mazzi con poker__shuffle() e guarda:
--   * che ogni mazzo abbia 52 carte tutte diverse ("mazzi rotti" deve essere 0);
--   * che ogni carta finisca in ogni posizione con la stessa frequenza: con un mazzo perfetto il chi-quadro
--     delle posizioni sta intorno a 2601 (di solito tra 2450 e 2750). Un mescolamento sbagliato dà decine di migliaia;
--   * che tutte le 1326 coppie di carte in mano escano con la stessa frequenza: chi-quadro intorno a 1325
--     (di solito tra 1220 e 1430).
-- Ci mette una decina di secondi.
with d as (select g, public.poker__shuffle() as deck from generate_series(1, 60000) g),
bad as (select count(*) n from d where array_length(deck, 1) <> 52 or (select count(distinct x) from unnest(deck) x) <> 52),
pos as (select c, p, count(*) n from d, unnest(deck) with ordinality u(c, p) group by c, p),
hole as (select least(deck[1], deck[2]) a, greatest(deck[1], deck[2]) b, count(*) n from d group by 1, 2)
select
  (select n from bad) as mazzi_rotti,
  round((select sum((n - 60000 / 52.0) ^ 2 / (60000 / 52.0)) from pos)::numeric, 1) as chi2_posizioni_atteso_2601,
  round(((select sum((n - 60000 / 1326.0) ^ 2 / (60000 / 1326.0)) from hole) + (1326 - (select count(*) from hole)) * (60000 / 1326.0))::numeric, 1) as chi2_coppie_atteso_1325;
