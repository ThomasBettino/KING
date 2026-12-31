"""I sette agenti e l'orchestratore: contro piattaforme finte, un Claude finto e una copia dei contenuti."""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import os
import unittest
from collections import Counter
from datetime import timedelta
from unittest import mock

from agents import __main__ as command
from agents import architect, critic, cycle, distributor, monetization, scout, writer
from agents.base import Agent, Context, Kpi, Result
from growth.analytics import business, compare_median, import_metrics
from pipelines import build_calendar, claude, mock_metrics, validate
from pipelines import common as c
from pipelines.autoposter import post_queue, scheduler
from pipelines.tests.helpers import KEYS, LiveSandbox, Sandbox, claude_says
from tools import pacing


def quiet(*args, **kwargs):
    pass


def real_rows(until: str = "2027-01-07") -> None:
    """Dati veri ricavati dal generatore, con le stesse forme di un export."""
    raw = mock_metrics.generate(c.read_json(c.P.calendar / "2027-01.json"), c.load_scripts(), until)[0]
    import_metrics.add_real([import_metrics.normalise({**r, "dataset": "REAL"}) for r in raw])


class ScoutRadar(LiveSandbox):
    """YouTube, feed, CSV e segnali. Nessun dato degli altri deve finire nel repository."""

    def setUp(self):
        super().setUp()
        os.environ["YOUTUBE_API_KEY"] = "chiave-radar-0001"
        self.watch = {"days": 21, "queries": {"soldi_lavoro": ["stipendio"]}, "youtube_channels": [], "instagram_accounts": [], "music": {"region": "IT", "category": "10", "days": 60}}
        titles = {
            "V1": ("Quanto costa la badante al mese", "PT40S", 90_000, "PICCOLO"), "V2": ("La badante costa più dello stipendio", "PT35S", 60_000, "MEDIO"),
            "V3": ("My rent in London", "PT30S", 900_000, "PICCOLO"), "V4": ("Quanto guadagna un medico", "PT12M", 800_000, "PICCOLO"), "V5": ("Quanto spendi di affitto", "PT20S", 50_000, "NASCOSTO"),
        }  # fmt: skip
        self.api.on("GET", "/yt/search", {"items": [{"id": {"videoId": v}} for v in titles]})
        self.api.on("GET", "/yt/videos", lambda r: {"items": [{"id": v, "snippet": {"title": t[0], "channelId": t[3], "channelTitle": f"Canale {t[3]}", "publishedAt": "2026-12-28T10:00:00Z"}, "statistics": {"viewCount": str(t[2]), "commentCount": "12"}, "contentDetails": {"duration": t[1]}} for v, t in titles.items()]})
        self.api.on("GET", "/yt/channels", {"items": [{"id": "PICCOLO", "statistics": {"subscriberCount": "2000"}}, {"id": "MEDIO", "statistics": {"subscriberCount": "5000"}}, {"id": "NASCOSTO", "statistics": {"hiddenSubscriberCount": True}}]})

    def test_solo_shorts_italiani_misurati_sugli_iscritti(self):
        found = scout.collect(self.watch, quiet)
        self.assertEqual({v["id"]: v["lift"] for v in found["videos"]}, {"V1": 45.0, "V2": 12.0})
        call = self.api.calls("GET", "/yt/search")[0]
        self.assertEqual((call.headers["X-Goog-Api-Key"], "key" in call.query), ("chiave-radar-0001", False), "la chiave viaggia nell'intestazione, mai nell'indirizzo")

    def test_una_lettura_al_giorno(self):
        scout.collect(self.watch, quiet)
        n = len(self.api.seen)
        scout.collect(self.watch, quiet)
        self.assertEqual(len(self.api.seen), n)
        self.at("2027-01-03T12:00:00")
        scout.collect(self.watch, quiet)
        self.assertGreater(len(self.api.seen), n)

    def test_nel_repository_solo_le_nostre_conclusioni(self):
        c.write_json(c.P.intel / "watchlist.json", self.watch)
        result = scout.run(Context(say=quiet))
        page = (c.P.intel / "radar.md").read_text(encoding="utf-8")
        self.assertIn("badante", page, "una parola usata da due canali è un argomento che manca a noi")
        for secret in ("Quanto costa la badante", "PICCOLO", "90000", "90.000", "V1"):
            self.assertNotIn(secret, page)
        self.assertEqual({k.name: k.value for k in result.kpis}["video esplosi trovati in 21 giorni"], 2)

    def test_una_fonte_rotta_non_ferma_le_altre(self):
        self.api.on("GET", "/yt/search", (403, {"error": {"code": 403, "message": "quota finita per chiave-radar-0001", "errors": [{"reason": "quotaExceeded"}]}}))
        found = scout.collect(self.watch, quiet)
        self.assertTrue(found["sources"]["ricerche YouTube"].startswith("errore"))
        self.assertNotIn("chiave-radar-0001", str(found["sources"]))
        self.assertEqual((found["sources"]["musica in salita"], len(found["songs"])), ("attiva", 5))
        (c.P.state / "scout_cache.json").unlink()
        with mock.patch.object(scout, "from_searches", side_effect=ValueError("risposta strana con chiave-radar-0001 dentro")):
            self.assertIn("***", scout.collect(self.watch, quiet)["sources"]["ricerche YouTube"])

    def test_un_nome_che_somiglia_non_basta(self):
        self.api.on("GET", "/yt/search", {"items": [{"id": {"channelId": "UCsbagliato"}, "snippet": {"title": "Paolo Rossi"}}, {"id": {"channelId": "UCgiusto"}, "snippet": {"title": "Paolo Coletti Finanza"}}]})
        radar = scout.YouTubeRadar()
        self.assertEqual(radar.find_channel("Paolo Coletti"), "UCgiusto")
        self.assertEqual(radar.find_channel("Starting Finance"), "")

    def test_feed_pubblico_senza_chiave(self):
        entry = '<entry><yt:videoId>{0}</yt:videoId><title>Video {0}</title><published>2026-12-2{0}T10:00:00+00:00</published><media:group><media:community><media:statistics views="{1}"/></media:community></media:group></entry>'
        feed = '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">' + "".join(entry.format(n, v) for n, v in enumerate((100, 200, 200, 300, 2000))) + "</feed>"
        self.api.on("GET", "/feed", (200, feed.encode(), {"Content-Type": "application/xml"}))
        with mock.patch.object(scout, "FEED", f"{self.api.url}/feed"):
            found = scout.against_median(scout.feed("UC" + "a" * 22))
        self.assertEqual([v["lift"] for v in found], [0.5, 1.0, 1.0, 1.5, 10.0])

    def test_tiktok_a_mano(self):
        scout.trend_path().parent.mkdir(parents=True, exist_ok=True)
        scout.trend_path().write_text("platform,title,views,followers,date\ntiktok,La tredicesima sparisce,\"1.200.000\",3000,2026-12-20\ntiktok,Vecchio,900000,100,2026-10-01\ntiktok,Senza data,900000,100,\n", encoding="utf-8")
        self.assertEqual([(v["title"], v["lift"]) for v in scout.by_hand()], [("La tredicesima sparisce", 400.0)])

    def test_lingua_del_titolo(self):
        known = scout.vocabulary()
        for title in ("La badante costa più dello stipendio", "Affitto o mutuo?", "Stipendio netto: 1.500", "Come fare soldi"):
            self.assertTrue(scout.italian(title, "", known), title)
        for title in ("My rent in London", "No me digas que si", "Cuánto gana un médico en España", "Combien coûte la vie à Paris"):
            self.assertFalse(scout.italian(title, "", known), title)
        self.assertEqual([scout.italian("Affitto o mutuo?", lang, known) for lang in ("it-IT", "es")], [True, False])

    def test_apertura_riconosciuta_dal_titolo(self):
        for title, pattern in (("Chi ha ragione?", "CONFLITTO_DIRETTO"), ("Quanto costa vivere da soli?", "SFIDA_CHIUSA"), ("Stai buttando 300 euro", "ACCUSA_DIRETTA"), ("5 € al giorno in un anno", "CONTO_IN_CORSO"), ("Non è vero che l'affitto è buttato", "SMENTITA"), ("10.000 € fermi", "NUMERO_SHOCK"), ("Un gatto", "")):
            self.assertEqual(scout.pattern_of(title), pattern, title)


class Architect(Sandbox):
    def slots(self) -> list:
        return [(d["date"], s) for d in c.read_json(c.P.calendar / "2027-01.json")["days"] for s in d["slots"] if s.get("content_id")]

    def test_rifare_il_calcolo_non_sposta_niente(self):
        architect.place_topics({}, quiet)
        self.assertEqual(architect.place_topics({}, quiet), 0)
        self.assertEqual(architect.check_calendars(quiet), 0)

    def test_un_segnale_da_fuori_anticipa_un_argomento(self):
        before = self.slots()
        events = {t for e in scout.next_events(days=70) for t in e["topics"]}
        date, late = next((d, s) for d, s in reversed(before) if s["status"] == "TO_WRITE" and s["content_id"] not in events)
        self.assertGreater(architect.place_topics({late["content_id"]: 3}, quiet), 0)
        after = self.slots()
        self.assertLess(next(d for d, s in after if s["content_id"] == late["content_id"]), date)
        frame = [[(d, s["slot"], s["format"], s["test_id"], s["order"], {p: (x["time"], x["hook"]) for p, x in s["posts"].items()}) for d, s in rows] for rows in (before, after)]
        self.assertEqual(*frame)
        self.assertEqual(Counter(s["content_id"] for _, s in before), Counter(s["content_id"] for _, s in after), "gli argomenti cambiano posto, non spariscono")
        self.assertEqual(architect.check_calendars(quiet), 0)

    def test_prima_gli_eventi_con_meno_margine(self):
        slots = [({"date": f"2027-01-{d:02d}"}, {"content_id": t}) for d, t in ((10, "a"), (12, "z"), (14, "c"), (16, "b"))]
        wide = {"date": "2027-01-12", "first": "2027-01-05", "last": "2027-01-20", "topics": ["a"]}
        tight = {"date": "2027-01-12", "first": "2027-01-12", "last": "2027-01-12", "topics": ["c"]}
        self.assertEqual(architect.assign(slots, [wide, tight], {}, set()), {1: "c", 0: "a", 2: "z", 3: "b"}, "senza segnali resta l'ordine di prima")
        self.assertEqual(architect.assign(slots, [wide, tight], {"b": 2}, set()), {1: "c", 0: "a", 2: "b", 3: "z"})

    def test_aperture_scelte_dai_numeri(self):
        book = c.read_json(c.P.growth / "library" / "hooks.json")
        fresh = architect.choose_patterns("QR", Counter())
        self.assertEqual(len(set(fresh)), 3)
        book["patterns"]["SMENTITA"] = {"posts": 40, "strength": 1.6, "status": "VINCENTE"}
        book["patterns"]["NUMERO_SHOCK"] = {"posts": 40, "strength": 0.6, "status": "BOCCIATO"}
        c.write_json(c.P.growth / "library" / "hooks.json", book)
        self.assertEqual(architect.choose_patterns("SM", Counter())[0], "SMENTITA")
        worn = Counter({p: 30 for p in book["patterns"] if p != "NUMERO_SHOCK"})
        self.assertNotIn("NUMERO_SHOCK", architect.choose_patterns("SM", worn), "una bocciata non torna solo perché è la meno usata")

    def test_aperture_che_si_possono_scrivere(self):
        """Ogni format ha tre aperture valide per il validatore, e senza commenti veri nessuna finge di leggerne uno."""
        for fmt in c.FORMATS:
            used = Counter()
            for _ in range(6):
                chosen = architect.choose_patterns(fmt, used)
                self.assertEqual(len(set(chosen)), 3)
                self.assertTrue(all(validate.ONLY_IN.get(p, fmt) == fmt for p in chosen), chosen)
                self.assertNotIn("COMMENTO_IN_FACCIA", chosen)
        c.write_json(c.P.comment_ideas, {"dataset": "REAL", "ideas": [{"text": "E il condominio?", "count": 7}]})
        self.assertIn("COMMENTO_IN_FACCIA", architect.usable_patterns())

    def test_il_calendario_si_allunga_finche_ci_sono_argomenti(self):
        self.at("2027-01-20T04:00:00")
        self.assertEqual(architect.lengthen(), ([], []), "fino al 31 è coperto")
        self.at("2027-01-22T04:00:00")
        added, sequels = architect.lengthen()
        self.assertEqual(sequels, [], "senza numeri veri non si sa di quali video fare un seguito")
        self.assertEqual(added, [f"2027-02-{n:02d}" for n in range(1, len(added) + 1)])
        self.assertTrue(0 < len(added) < 28)
        self.assertEqual(architect.check_calendars(quiet), 0, "un mese che finisce con gli argomenti non è un errore")
        self.at(f"{added[-1]}T04:00:00")
        self.assertEqual(architect.lengthen(), ([], []))
        said = " ".join(architect.run(Context(say=quiet)).human)
        self.assertIn(f"Il calendario finisce {c.date_it(c.parse_day(added[-1]), prep='il')}: per andare avanti servono argomenti nuovi in growth/scripts/backlog.json", said)

        book = c.read_json(c.P.backlog)
        model = {fmt: next(t for t in book["topics"] if t["id"].startswith(fmt)) for fmt in c.FORMATS}
        book["topics"] += [{**model[fmt], "id": f"{fmt}-{n}"} for fmt in c.FORMATS for n in range(901, 910)]
        c.write_json(c.P.backlog, book)
        self.at("2027-02-15T04:00:00")  # dopo una pausa riprende da lì, senza riempire i giorni già passati
        more = architect.lengthen()[0]
        self.assertEqual((more[0], more), ("2027-02-17", [x.isoformat() for x in c.day_range(c.parse_day("2027-02-17"), len(more))]))
        self.at("2027-02-16T23:59:00")
        self.assertEqual([d["date"] for d in c.calendar_days() if d["date"] > added[-1]], more)

    def test_finiti_gli_argomenti_si_continua_con_i_seguiti_dei_migliori(self):
        real_rows()
        self.at("2027-01-22T04:00:00")
        last = c.parse_day(architect.lengthen()[0][-1])
        self.at(f"{last - timedelta(days=architect.AHEAD_DAYS - 1)}T04:00:00")
        more, sequels = architect.lengthen()
        self.assertEqual((more[0], len(more) >= architect.BRIEF_DAYS), ((last + timedelta(days=1)).isoformat(), True), "si riparte dal giorno dopo, per almeno una settimana")
        backlog, best = c.load_backlog(), {}
        for row in sorted((r for r in compare_median.prepare("REAL")[0] if r["index"] is not None), key=lambda r: -r["index"]):
            best.setdefault(row["content_id"][:2], []).append(row["content_id"].rstrip("T"))
        for ident in sequels:
            self.assertIn(backlog[ident]["sequel_of"], list(dict.fromkeys(best[ident[:2]]))[:3], "il seguito nasce da uno dei tre video più forti del format")
        for fmt in c.FORMATS:
            mine = [backlog[i]["sequel_of"] for i in sequels if i[:2] == fmt]
            self.assertEqual(max(map(mine.count, mine)) - min(map(mine.count, set(mine))) <= 1 and len(set(mine)), 3, f"{fmt}: i seguiti si dividono fra tre video, non sempre lo stesso")
        self.assertEqual({s["content_id"] for d in c.calendar_days() if d["date"] in more for s in d["slots"] if s.get("content_id")} - set(sequels), set())
        self.assertEqual(architect.check_calendars(quiet), 0)

    def test_chi_finisce_gli_argomenti_tiene_i_suoi_slot(self):
        real_rows()
        book = c.read_json(c.P.backlog)
        placed = {s["content_id"] for d in c.calendar_days() for s in d["slots"] if s.get("content_id")}
        book["topics"] = [t for t in book["topics"] if t["format"] != "SM" or t["id"] in placed]
        c.write_json(c.P.backlog, book)
        self.at("2027-01-22T04:00:00")
        added, sequels = architect.lengthen()
        slots = [s for d in c.calendar_days() if d["date"] in added for s in d["slots"] if s.get("content_id")]
        self.assertGreater(sum(i[:2] == "SM" for i in sequels), len(sequels) / 2, "gli altri due hanno ancora argomenti loro")
        self.assertGreaterEqual(sum(s["format"] == "SM" for s in slots), len(added) * 2 // 3 - 1, "la rotazione resta quella: due giorni su tre")

    def test_senza_memoria_non_si_crea_niente(self):
        (c.P.growth / "learnings.md").unlink()
        with self.assertRaises(FileNotFoundError):
            architect.run(Context(say=quiet))

    def test_brief(self):
        rows, memory = architect.assignments(), architect.lessons()
        text = architect.brief(rows, memory)
        self.assertEqual(len(rows), architect.BRIEF_DAYS * 2)
        for row in rows:
            self.assertIn(row["topic"]["title"], text)
            self.assertEqual(len(set(row["patterns"])), 3)
        for lesson in memory["fare"] + memory["evitare"]:
            self.assertIn(lesson, text)

    def test_ogni_script_rispetta_la_sua_ossatura(self):
        for sid, script in c.load_scripts().items():
            self.assertEqual(validate.structure_problems(script), [], sid)


@unittest.skipUnless(importlib.util.find_spec("anthropic"), "serve il pacchetto anthropic, facoltativo")
class Writer(LiveSandbox):
    """Gli script scritti da Claude: l'SDK è quello vero, il servizio è finto."""

    def setUp(self):
        super().setUp()
        import anthropic

        os.environ.update(ANTHROPIC_MODEL="modello-di-prova", ANTHROPIC_API_KEY="chiave-di-prova")
        self.client = anthropic.Anthropic(base_url=self.api.url, max_retries=0)
        self.source = c.load_scripts()["QR-001"]
        self.topic = {**c.load_backlog()["QR-006"], "id": "QR-099"}
        self.row = {"day": "2027-01-08", "slot": 1, "topic": self.topic, "event": None, "patterns": [h["pattern"] for h in self.source["hooks"].values()], "test": None}
        self.draft = writer.to_draft(self.source)
        self.facts = [{"claim": f["claim"], "source": f["source"], "url": f["url"], "as_of": f["as_of"], "confidence": f["confidence"], "note": ""} for f in self.source["facts"]]
        self.said = []

    def searched(self, facts: list, urls: list) -> list:
        found = [{"type": "web_search_result", "url": u, "title": "x", "encrypted_content": "x", "page_age": None} for u in urls]
        return [
            {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "x"}}, {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": found},
            {"type": "text", "text": writer.json.dumps({"facts": facts, "missing": ""})},
        ]  # fmt: skip

    def write(self) -> dict | None:
        return writer.write(self.row, architect.lessons(), self.said.append, self.client)

    def bodies(self) -> list:
        return [r.json for r in self.api.calls("POST", "/v1/messages")]

    def test_andata_e_ritorno_dallo_schema(self):
        good = 0
        for script in c.load_scripts().values():
            topic = {"id": script["id"], "format": script["format"], "niche": script["niche"]}
            again = writer.to_script(writer.to_draft(script), topic, script["facts"])
            with mock.patch.object(writer.safezone, "check_script", return_value=[]):  # le stesse righe le controlla test_video, una per una
                good += not writer.problems(again, [h["pattern"] for h in script["hooks"].values()])
        self.assertGreaterEqual(good, len(c.load_scripts()) - 2, "restano fuori solo gli script con limiti di piattaforma")

    def test_la_prova_della_settimana_vale_anche_per_claude(self):
        test = next(t for t in c.read_json(c.P.registry)["tests"] if t["id"] == "T-QR-2")
        self.assertIn("prova T-QR-2 non applicata", " ".join(writer.problems(self.source, self.row["patterns"], test)))

    def test_ricerca_stesura_e_correzione(self):
        invented = {**self.facts[0], "claim": "Un fatto mai visto", "url": "https://inventato.example/pagina"}
        broken = copy.deepcopy(self.draft)
        broken["hooks"][0]["voice"] = "Ciao a tutti, benvenuti nel mio canale, oggi parliamo di soldi e di conti."
        self.api.on("POST", "/v1/messages", [claude_says(self.searched([*self.facts, invented], [f["url"] + ("&" if "?" in f["url"] else "?") + "utm_source=x" for f in self.facts])), claude_says(broken), claude_says(self.draft)])
        script = self.write()
        self.assertEqual(script["id"], "QR-099")
        self.assertTrue(validate.check_script(script).ok)
        self.assertEqual([f["url"] for f in script["facts"]], [f["url"] for f in self.facts])
        self.assertTrue(all(f["recheck"] for f in script["facts"]), "un fatto trovato da Claude lo riapre sempre una persona")
        self.assertTrue(validate.facts_pending(script))
        search, first, second = self.bodies()
        self.assertEqual((search["tools"][0]["name"], search["tools"][0]["max_uses"], "tools" in first), ("web_search", writer.SEARCHES, False))
        self.assertEqual([m["role"] for m in second["messages"]], ["user", "assistant", "user"])
        self.assertIn("Correggi questi errori", second["messages"][-1]["content"])
        self.assertIn("scartati 1 fatti", " ".join(self.said))

    def test_senza_fonti_niente_script(self):
        self.api.on("POST", "/v1/messages", claude_says(self.searched(self.facts, ["https://altro.example"])))
        self.assertIsNone(self.write())
        self.assertEqual(len(self.bodies()), 1, "senza fatti la stesura non parte e non si paga")

    def test_ricerca_lunga_ripresa_nello_stesso_contenitore(self):
        pause = claude_says([{"type": "server_tool_use", "id": "srvtoolu_0", "name": "web_search", "input": {"query": "x"}}], "pause_turn", "cont-1")
        self.api.on("POST", "/v1/messages", [pause, claude_says(self.searched(self.facts, [f["url"] for f in self.facts]))])
        self.assertEqual(len(writer.research(self.topic, self.said.append, self.client)), len(self.facts))
        first, second = self.bodies()
        self.assertEqual((first.get("container"), second["container"]), (None, "cont-1"))
        self.assertEqual(second["messages"][1]["content"][0]["id"], "srvtoolu_0")
        writer.research(self.topic, self.said.append, self.client)
        self.assertEqual(len(self.bodies()), 2, "una ricerca già pagata si riusa")

    def test_schema_non_rispettato_si_riprova_una_volta(self):
        messages = [{"role": "user", "content": "x"}]
        self.api.on("POST", "/v1/messages", [claude_says({"a": "scarto"}, "schema_enforcement_failed"), claude_says({"a": "buona"})])
        data, _ = claude.ask([], messages, claude.closed(a=claude.TEXT), self.said.append, client=self.client)
        self.assertEqual((data, len(messages)), ({"a": "buona"}, 2), "la risposta scartata non resta nella conversazione")
        self.api.on("POST", "/v1/messages", claude_says({"a": "scarto"}, "schema_enforcement_failed"))
        self.assertEqual(claude.ask([], [{"role": "user", "content": "x"}], claude.closed(a=claude.TEXT), self.said.append, client=self.client), (None, []))

    def test_tetto_giornaliero(self):
        os.environ["SCRIPTS_PER_DAY"] = "1"
        rows = architect.assignments()
        with mock.patch.object(writer, "write", return_value=None) as tried:
            writer.write_next(rows, architect.lessons(), quiet)
            writer.write_next(rows, architect.lessons(), quiet)
            self.assertEqual(tried.call_count, 1, "anche un tentativo fallito conta")
            self.at("2027-01-03T12:00:00")
            writer.write_next(rows, architect.lessons(), quiet)
            self.assertEqual(tried.call_count, 2)
        os.environ["SCRIPTS_PER_DAY"] = "0"
        self.assertFalse(writer.enabled())

    def test_servizio_giu(self):
        self.api.on("POST", "/v1/messages", (529, {"type": "error", "error": {"type": "overloaded_error", "message": "pieno"}}))
        self.assertIsNone(self.write())
        self.assertIn("HTTP 529", " ".join(self.said))


class Critic(Sandbox):
    now = "2027-01-12T12:00:00"

    def rows(self, sid: str, hook: str, n: int, skip: float) -> list:
        return [{"platform": "tiktok", "content_id": sid, "hook": hook, "skip_rate_3s": skip, "index": 1.0, "eligibility_flags": []} for _ in range(n)]

    def test_libro_delle_aperture(self):
        scripts, medians = c.load_scripts(), {"tiktok": {"skip_rate_3s": 0.4}}
        rows = self.rows("QR-001", "A", 8, 0.25) + self.rows("QR-002", "A", 8, 0.25) + self.rows("QR-001", "B", 2, 0.8) + self.rows("SM-001", "C", 1, 0.2)
        book = critic.hook_book(rows, medians, scripts)
        pattern = scripts["QR-001"]["hooks"]["A"]["pattern"]
        self.assertEqual(book["patterns"][pattern], {"posts": 16, "strength": 1.6, "status": "VINCENTE"})
        lines = {(x["script"], x["hook"]): x["status"] for x in book["lines"]}
        self.assertEqual((lines["QR-001", "A"], lines["QR-001", "B"], lines["SM-001", "C"], lines["CR-001", "A"]), ("VINCENTE", "IN_PROVA", "DA_RIPROVARE", "NON_TESTATO"))
        flagged = [{**r, "eligibility_flags": ["is_repost"]} for r in rows]
        self.assertEqual(critic.hook_book(flagged, medians, scripts)["patterns"][pattern]["posts"], 0)

    def test_con_dati_finti_non_cambia_niente(self):
        watched = [c.P.registry, c.P.growth / "learnings.md", c.P.calendar / "2027-01.json"]
        before = [p.read_bytes() for p in watched]
        result = critic.run(Context("2027-01-12", False, quiet))
        self.assertTrue(result.mock)
        self.assertEqual([p.read_bytes() for p in watched], before)
        book = c.read_json(c.P.growth / "library" / "hooks.json")
        self.assertEqual({p["status"] for p in book["patterns"].values()}, {"NON_TESTATO"})

    def test_con_dati_veri_scrive_le_lezioni_senza_numeri_assoluti(self):
        real_rows()
        result = critic.run(Context("2027-01-12", False, quiet))
        self.assertFalse(result.mock)
        text = (c.P.growth / "learnings.md").read_text(encoding="utf-8")
        block = text.split("<!-- AUTO:verdetti -->")[1].split("<!-- /AUTO:verdetti -->")[0]
        self.assertIn("T-", block)
        for row in import_metrics.load("REAL")[:20]:
            self.assertNotIn(c.num_it(row["views"]), block, "il repository è pubblico: solo indici relativi")
        self.assertIn("## Da ripetere", text)
        self.assertFalse(critic.remember([x[2:] for x in block.strip().splitlines()]), "la stessa lezione non si riscrive")
        self.assertEqual({k.name: k.value for k in result.kpis}["test letti alla scadenza"], 1.0)

    def test_un_kill_con_un_buon_indice_dice_perche(self):
        test = {"id": "T-QR-9", "readout": "2027-02-09", "change": "Finale più corto.", "status": "KILL", "result": {"index": 1.02, "hypothesis": "smentita", "reason": "retention sotto il limite assoluto su TikTok, YouTube"}}
        other = {**test, "id": "T-QR-8", "result": {**test["result"], "index": 0.7, "reason": "indice 0,70: KILL sotto 0,85, WIN da 1,15"}}
        said = " ".join(critic.verdicts({**c.read_json(c.P.registry), "tests": [test, other]}, {"patterns": {}, "lines": []}, None))
        self.assertIn("KILL (1,02, retention sotto il limite assoluto su TikTok, YouTube)", said)
        self.assertIn("KILL (0,70)", said)

    def test_tutto_sotto_il_limite_non_e_colpa_di_un_format(self):
        limits = c.load_thresholds()
        good = {p: {"skip_rate_3s": limits["platforms"][p]["skip_rate_3s"]["limit"] - 0.05, "retention": limits["platforms"][p]["retention"]["limit"] + 0.05} for p in c.PLATFORMS}
        self.assertEqual(critic.alarm(good, limits), "")
        bad = {p: {**good[p], "skip_rate_3s": 0.95} for p in c.PLATFORMS}
        self.assertIn("la voce", critic.alarm(bad, limits))
        self.assertEqual(critic.alarm({**bad, "youtube": good["youtube"]}, limits), "", "su una piattaforma va: il difetto non è in quello che i video hanno in comune")
        self.assertEqual(critic.alarm({"tiktok": bad["tiktok"]}, limits), "", "una sola misurata non basta")

    def test_andamento_fra_due_settimane(self):
        limits = c.load_thresholds()
        base = {"platform": "tiktok", "audience": 1000, "eligibility_flags": [], "captured_at": "2027-01-14T12:00:00+01:00"}
        rows = [{**base, "published_at": f"2027-01-{d:02d}T12:00:00+01:00", "retention": 0.6 if d > 7 else 0.5, "shares": 10} for d in range(1, 15)]
        self.assertEqual(critic.trend(rows, limits), round(0.6 * 1.2 + 0.4 * 1.0, 2))
        self.assertIsNone(critic.trend(rows[:8], limits))


class Business(Sandbox):
    def test_registro(self):
        self.assertIsNone(business.totals())
        business.record("calcolatore", "2027-01-01", clicks=100, leads=8)
        business.record("calcolatore", "2027-01-01", clicks=20, leads=1)
        business.record("affiliazioni", "2026-11-01", sales=2, revenue_eur=52.5)
        self.assertEqual(business.totals(), {"clicks": 120, "leads": 9, "sales": 2, "revenue_eur": 52.5})
        self.assertEqual(business.totals(30), {"clicks": 120, "leads": 9, "sales": 0, "revenue_eur": 0})
        self.assertEqual(len(business.history()), 2)

    def test_una_offerta_si_apre_solo_con_tutti_i_cancelli(self):
        found = {"views_30d": 60_000, "leads_total": 90, "wins_QR": 0}
        state = {o["id"]: o["open"] for o in monetization.offers(found)}
        self.assertEqual((state["calcolatore"], state["affiliazioni"], state["foglio"], state["sponsor"]), (True, True, False, False))
        self.assertTrue({o["id"]: o["open"] for o in monetization.offers({**found, "wins_QR": 1})}["foglio"])

    def test_senza_dati_veri_resta_aperto_solo_il_calcolatore(self):
        result = monetization.run(Context(say=quiet))
        self.assertEqual([k.value for k in result.kpis], [None] * 4)
        self.assertTrue(result.done[0].startswith("offerte aperte, 1 su"))


class Distributor(LiveSandbox):
    def test_orari_migliori_solo_con_abbastanza_post(self):
        plan = build_calendar.load_plan()
        rows = [{"platform": "tiktok", "published_at": f"2027-01-{d:02d}T{clock}:00+01:00", "audience": reach} for d in range(1, 9) for clock, reach in (("12:45", 1000), ("19:18", 1500))]
        self.assertIn("alle 19:15 la reach mediana è 1,5 volte", distributor.best_times(rows, plan)[0])
        self.assertEqual(distributor.best_times(rows[:12], plan), [])

    def test_file_identici_su_due_piattaforme(self):
        self.ready_video("QR-001", "A")
        self.item(platform="youtube", hook="A")
        self.assertEqual(distributor.twins(post_queue.load()), [])
        self.item(platform="tiktok", hook="A")
        self.assertEqual(len(distributor.twins(post_queue.load())), 1)

    def test_che_cosa_manca(self):
        self.at("2026-12-31T12:00:00")  # il giorno 1 deve ancora arrivare: per il ritardo c'è test_launch
        os.environ["DRY_RUN"] = "true"
        self.assertIn("DRY_RUN=false", distributor.steps(post_queue.load())[0])
        os.environ.pop("IG_USER_ID")
        self.assertTrue(distributor.steps(post_queue.load())[0].startswith("Instagram Reels: mancano IG_USER_ID"))
        for key in ("TIKTOK_REFRESH_TOKEN", "YOUTUBE_REFRESH_TOKEN"):
            os.environ.pop(key)
        self.assertRegex(distributor.steps(post_queue.load())[0], "Nessun social è ancora collegato.*Buffer")

    def test_post_persi_da_poco(self):
        self.at("2027-01-12T09:00:00")
        self.item("published", sid="SM-001", when="2027-01-01T13:00:00", published_at="2027-01-01T13:00:00+01:00")
        self.item("failed", sid="QR-001", when="2027-01-02T12:00:00")
        self.assertNotIn("post non usciti", " ".join(distributor.steps(post_queue.load())), "dopo una settimana non è più una cosa da fare")
        self.item("failed", sid="CR-001", when="2027-01-10T12:00:00")
        self.assertIn("1 post non usciti negli ultimi 7 giorni", " ".join(distributor.steps(post_queue.load())))


    def test_slot_senza_script(self):
        self.at("2027-01-18T09:00:00")
        self.item("published", sid="SM-001", when="2027-01-01T13:00:00", published_at="2027-01-01T13:00:00+01:00")
        missing = next(i for i in c.load_backlog() if i not in c.load_scripts())
        self.item("failed", sid=missing, when="2027-01-17T12:00:00")
        said = " ".join(distributor.steps(post_queue.load()))
        self.assertIn("1 uscite saltate negli ultimi 7 giorni perché mancava lo script", said)
        self.assertIn("--ritmo 1", said)
        self.assertNotIn("riprova", said, "senza script non c'è niente da rimettere in fila")

    def test_puntualita_di_tiktok_alla_consegna_in_bozza(self):
        """Il tocco finale nell'app lo dà una persona, anche il giorno dopo: non è un ritardo nostro."""
        slot = "2027-01-02T12:00:00+01:00"
        self.item("published", "tiktok", when=slot[:19], published_at="2027-01-03T09:00:00+01:00", history=[{"at": "2027-01-02T12:03:00+01:00", "from": "ready", "to": "scheduled", "note": ""}])
        self.item("published", "youtube", when=slot[:19], published_at="2027-01-02T12:01:00+01:00")
        self.item("published", "instagram", when=slot[:19], published_at="2027-01-01T22:40:00+01:00")  # anticipato a mano la sera prima
        self.assertEqual(sorted(distributor.lateness(post_queue.load())), [1.0, 3.0])


class Cycle(LiveSandbox):
    """L'orchestratore: un agente rotto non ferma gli altri e il giro non pubblica mai."""

    def swap(self, ident: str, job) -> None:
        order = tuple(Agent(a.id, a.name, a.job, a.reads, a.writes, job) if a.id == ident else a for a in cycle.ORDER)
        patch = mock.patch.object(cycle, "ORDER", order)
        patch.start()
        self.addCleanup(patch.stop)

    def test_il_giro_non_pubblica_e_non_risponde(self):
        self.item("published", sid="SM-001", hook="C", when="2027-01-01T13:00:00", published_at="2027-01-01T13:00:00+01:00")  # il piano è già cominciato
        self.at("2027-01-02T13:16:00")  # i tre video del mattino sono in orario e pronti
        for hook in c.HOOKS:
            self.ready_video("CR-001", hook)
        with mock.patch.object(pacing, "analyse", return_value={"score": 90, "problems": []}):  # i file di prova non sono video veri
            state = cycle.run(None, "2027-01-02", False, quiet)
        self.assertEqual({row["outcome"] for row in state["agents"].values()}, {"ok"})
        page = (c.REPO_ROOT / "agents" / "README.md").read_text(encoding="utf-8")
        for name, body in cycle.tables(state).items():
            self.assertIn(body, page, f"agents/README.md è rimasto indietro: {name}")
        self.assertEqual({self.queued(f"2027-01-02_{p}_CR-001_{h}")["status"] for p, h in zip(c.PLATFORMS, "ABC")}, {"ready"})
        sent = [r for r in self.api.seen if r.method != "GET" and r.path != "/token"]  # il rinnovo dell'accesso serve anche a leggere
        self.assertEqual(sent, [], "anche con DRY_RUN=false gli agenti provano e basta")
        scheduler.tick(render=False, say=quiet)
        after = {self.queued(f"2027-01-02_{p}_CR-001_{h}")["status"] for p, h in zip(c.PLATFORMS, "ABC")}
        self.assertLessEqual(after, {"published", "scheduled"}, "gli stessi video partono solo con il comando di pubblicazione")

    def test_un_agente_rotto(self):
        def broken(ctx):
            raise RuntimeError("chiave meta-token-0001 rifiutata")

        self.swap("architect", broken)
        lines = []
        state = cycle.run(None, "2027-01-02", False, lines.append)
        self.assertEqual({k: v["outcome"] for k, v in state["agents"].items() if v["outcome"] != "ok"}, {"architect": "errore"})
        log = (c.P.state / "agents.log").read_text(encoding="utf-8")
        self.assertIn("RuntimeError", log)
        self.assertNotIn("meta-token-0001", log + "\n".join(lines), "le chiavi non finiscono nei registri")

    def test_coda_occupata(self):
        with post_queue.Lock():
            state = cycle.run(["factory", "critic"], "2027-01-02", False, quiet)
        self.assertEqual((state["agents"]["factory"]["outcome"], state["agents"]["critic"]["outcome"]), ("saltato", "ok"))

    def test_storia_dei_giri_e_cose_da_fare(self):
        def simple(ctx):
            return Result([Kpi("x", 1, 2)], ["fatto"], ["fai questo", "fai questo"])

        self.swap("scout", simple)
        with mock.patch.object(cycle, "KEEP_RUNS", 3):
            for _ in range(5):
                state = cycle.run(["scout"], "2027-01-02", False, quiet)
        self.assertEqual((len(state["runs"]), cycle.todo(state, ["scout"])), (3, ["fai questo"]))
        self.assertEqual(state["agents"]["scout"]["kpis"][0]["ok"], False)

    def test_comando(self):
        for key in KEYS:
            os.environ.pop(key, None)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = command.main(["--senza-video"])  # com'è scritto nella guida: senza altre opzioni
        text = out.getvalue()
        self.assertEqual(code, 0, text)
        self.assertIn("il 2027-01-02", text, "la prova generale è del primo giorno in calendario")
        self.assertLess(text.index("ScoutAgent"), text.index("ArchitectAgent"))
        self.assertLess(text.index("FactoryAgent"), text.index("CriticAgent"))
        for file in ("dashboard.html", "calcolatore.html"):
            self.assertTrue((self.root / "apps" / file).exists(), file)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            command.main(["--solo", "sconosciuto"])
        with contextlib.redirect_stdout(out):
            self.assertEqual(command.main(["--solo", "monetization", "--giorno", "domani"]), 0)


class Phases(Sandbox):
    now = "2027-01-12T12:00:00"

    def test_le_medie_vengono_solo_dai_dati_veri(self):
        self.assertIsNone(monetization.measures()["views_30d"])
        real_rows()
        found = monetization.measures()
        rows = compare_median.prepare("REAL")[0]
        recent = [r["views"] for r in rows if c.now() - c.parse_dt(r["published_at"]) <= timedelta(days=30)]
        self.assertEqual(found["views_30d"], sum(recent))
        self.assertIsNone(found["leads_total"], "senza registro degli incassi i contatti non sono zero, sono sconosciuti")
