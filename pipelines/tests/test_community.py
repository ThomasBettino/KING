"""Community: etichette, risposte, moderazione, idee che diventano script. Tutto contro piattaforme finte."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import re
import unittest
from unittest import mock

from pipelines import build_calendar, validate
from pipelines import common as c
from pipelines.autoposter import post_queue, scheduler
from pipelines.community import followups, ideas, llm, worker
from pipelines.community.classify import DEBATE, LABELS, QUESTION, SPAM, classify, clean
from pipelines.community.reply import Memory, choose, judge, stance
from pipelines.tests.helpers import DROP, LiveSandbox, Sandbox, claude_says


def quiet(*args, **kwargs):
    pass


def labelled() -> list:
    return c.read_json(c.REPO_ROOT / "pipelines" / "tests" / "comments_labeled.json")["comments"]


class Classifier(unittest.TestCase):
    """243 commenti inventati ed etichettati a mano. Le regole sono state tarate su questi: qui si controlla
    che non peggiorino, non quanto valgono su commenti nuovi (quello è scritto in pipelines/README.md)."""

    def test_etichette(self):
        wrong = [(r["label"], classify(r["text"]).label, r["text"]) for r in labelled() if classify(r["text"]).label != r["label"]]
        self.assertLessEqual(len(wrong), 3, wrong)
        self.assertEqual({r["label"] for r in labelled()}, set(LABELS))

    def test_mai_nascosta_una_critica(self):
        hidden = [r["text"] for r in labelled() if classify(r["text"]).evident_spam and r["label"] != SPAM]
        self.assertEqual(hidden, [])
        for text in ("Siete ridicoli, dati falsi e grafica orrenda", "CLICKBAIT!!! vergognatevi", "Non capite niente di soldi, smettete", "Ennesima pagina che dice cavolate", "ma chi vi paga per dire queste cose"):
            self.assertNotEqual(classify(text).label, SPAM, text)

    def test_spam_evidente_e_casi_per_una_persona(self):
        for row in labelled():
            verdict = classify(row["text"])
            self.assertEqual(verdict.evident_spam, bool(row.get("hide")), row["text"])
            self.assertEqual(bool(verdict.human), bool(row.get("human")), row["text"])

    def test_i_dolori_li_legge_una_persona(self):
        """Sotto un video sui figli o sui nonni una frase pronta fa male: niente risposte automatiche."""
        for text in ("Non possiamo averne, purtroppo", "Ho perso il mio bambino a marzo", "È morta mia madre a novembre", "Mio marito è mancato l'anno scorso", "I figli non arrivano, altro che passeggino", "Dopo due aborti ho smesso di contare", "Siamo in PMA da tre anni"):
            self.assertEqual(classify(text).human, "lutto, o figli che non arrivano", text)
        for text in ("Ho perso il treno e 40 euro", "Mio figlio non arriva a fine mese", "Non riesco a far quadrare i conti", "Mia madre è rimasta a casa", "Non possiamo avere lo sconto?"):
            self.assertEqual(classify(text).human, "", text)

    def test_chi_chiede_da_dove_viene_il_dato(self):
        for text in ("Dove l'hai preso?", "Dove sono presi questi dati?", "Dove li avete trovati", "Qual è la fonte?"):
            self.assertEqual(classify(text).label, "richiesta_info", text)
        self.assertNotEqual(classify("Dove sono andati a finire i soldi?").label, "richiesta_info")

    def test_copia_incolla_ripetuto(self):
        text = "Bel video, date un'occhiata anche al nostro sito per capire meglio"
        self.assertLess(classify(text).score, classify(text, copies=5).score)


class Replies(unittest.TestCase):
    def setUp(self):
        self.scripts = c.load_scripts()
        self.cities = worker.load_cities(self.scripts)

    def answer(self, sid, text, memory=None):
        return choose(judge(text, self.scripts[sid]), text, self.scripts[sid], memory or Memory(), self.cities)

    def test_ogni_risposta_rispetta_le_regole(self):
        """I 243 commenti di prova sotto ogni video: mai un numero inventato, un link, una frase troppo lunga."""
        sent = 0
        for sid, script in self.scripts.items():
            known, memory = validate.known_numbers(script), Memory()
            for row in labelled():
                reply = self.answer(sid, row["text"], memory)
                if reply.text:
                    sent += 1
                    allowed = known | set(c.numbers_in(row["text"])) | set(c.numbers_in(clean(row["text"]))) | set(c.numbers_in(reply.text) if "{r}" in reply.key or "{t}" in reply.key else [])
                    self.assertEqual(validate.reply_problem(reply.text, allowed), "", (sid, row["text"], reply.text))
                    self.assertNotIn("{", reply.text)
                if row["label"] == SPAM or row.get("human"):
                    self.assertEqual(reply.text, "", (sid, row["text"]))
        self.assertGreater(sent, 1000)

    def test_i_conti_sulla_cifra_di_chi_scrive(self):
        self.assertIn("738", self.answer("QR-004", "E se guadagno 2.000?").text)
        self.assertIn("73", self.answer("SM-004", "siamo in 31 in ufficio e nessuno").text)

    def test_dibattito_finisce_con_una_domanda(self):
        for sid, text in (("CR-001", "in proporzione, punto."), ("CR-003", "ognuno paga il suo"), ("QR-005", "l'affitto sono soldi buttati"), ("SM-002", "io ne ho mandati 300 e niente")):
            self.assertTrue(self.answer(sid, text).text.endswith("?"), text)

    def test_schieramento(self):
        self.assertEqual(self.answer("CR-001", "50 e 50 sempre").side, "a")
        self.assertEqual(self.answer("CR-001", "in proporzione allo stipendio").side, "b")

    def test_con_chi_sta(self):
        """Il video chiede «Scrivi nei commenti con chi stai»: vale il nome, il pronome e il torto dell'altro, non il nome buttato lì."""
        cases = {
            "CR-002": {
                "a": ("Sto con Sara", "sto con sara ❤️", "ha ragione lei", "Luca ha torto", "Sto con Sara, non con Luca", "Do ragione a Sara", "Sara", "Sara perché il biglietto è suo", "team Sara"),
                "b": ("Io sto con Luca, l'ha promesso", "Luca ha pienamente ragione", "Per me Luca, perché l'ha promesso", "Sto dalla parte di Luca", "Ha torto Sara", "ragione a Luca", "ha ragione lui, ma lei è stata furba"),
                "": ("non sto con Luca", "Ha ragione Luca?", "chi ha ragione Sara o Luca?", "Sara, sei una tirchia", "Sara e Luca hanno torto tutti e due", "Sara non ha ragione", "se Sara ha ragione allora anche io", "Dipende", "quelli che stanno con Luca sono matti"),
            },
            "CR-003": {"a": ("sto con Chiara", "Gli amici hanno torto"), "b": ("sto con gli amici", "hanno ragione loro"), "": ("sono a cena con gli amici", "io con gli amici faccio alla romana")},
            "CR-005": {"a": ("ha ragione la mamma",), "b": ("sto col figlio",), "": ("mio figlio paga", "Io sono una madre e ho fatto uguale")},
            "CR-006": {"a": ("sto con la sposa",), "b": ("Sto con l'invitato", "ha ragione l'invitato"), "": ("la sposa è venale",)},
        }  # fmt: skip
        for sid, sides in cases.items():
            for side, texts in sides.items():
                for text in texts:
                    self.assertEqual(stance(clean(text), self.scripts[sid]), side, (sid, text))
        self.assertEqual({stance(clean("sto con Sara"), self.scripts[sid]) for sid in ("QR-001", "SM-001")}, {""}, "vale solo nei dilemmi")

    def test_chi_dice_con_chi_sta_discute(self):
        """«Sto con Sara ❤️» è un voto, non un complimento: riceve una risposta sulla sua posizione e si conta."""
        verdict = judge("Sto con Sara ❤️", self.scripts["CR-002"])
        self.assertEqual((verdict.label, verdict.side), (DEBATE, "a"))
        self.assertEqual((judge("Ha ragione Luca?", self.scripts["CR-002"]).label, judge("Contattami su WhatsApp +39 351 234 5678, sto con Sara", self.scripts["CR-002"]).side), (QUESTION, ""))
        for sid in (i for i in self.scripts if i.startswith("CR")):
            for side, person in self.scripts[sid]["cast"].items():
                reply = self.answer(sid, f"ha ragione {person['name'].lower()}")
                ready = [say for rule in self.scripts[sid]["replies"]["when"] if rule.get("side") == side for say in rule["say"]]
                self.assertEqual(reply.side, side, (sid, person["name"]))
                self.assertIn(reply.text, ready, (sid, person["name"]))

    def test_non_ripete_e_non_finge(self):
        memory, seen = Memory(), []
        for _ in range(6):
            reply = self.answer("CR-001", "in proporzione, punto.", memory)
            memory.used[reply.key] = memory.used.get(reply.key, 0) + 1
            seen.append(reply.text)
        said = [x for x in seen if x]
        self.assertEqual(len(said), len(set(said)))
        self.assertIn("risposta è automatica", self.answer("QR-001", "ma sei un bot?").text)
        self.assertEqual(self.answer("QR-004", "e in Svizzera gli stipendi come sono?").text, "", "senza una risposta seria tace")


class Live(LiveSandbox):
    """Commenti veri su YouTube e Instagram (finti), con risposte che partono."""

    now = "2027-01-06T19:00:00"

    def setUp(self):
        super().setUp()
        for method, path in (("POST", "/yt/comments"), ("POST", "/ig/c\\d+/replies")):
            self.api.on(method, path, {"id": "risposta"})
        self.api.on("POST", "/yt/comments/setModerationStatus", (204, {}))
        self.api.on("POST", "/ig/c\\d+", {"success": True})
        self.post = self.item(status="published", sid="QR-004", when="2027-01-06T17:30:00", remote_id="VIDEO1", published_at=c.parse_dt("2027-01-06T17:30:00").isoformat(), url="https://www.youtube.com/shorts/VIDEO1")
        self.comments = []
        self.api.on("GET", "/yt/commentThreads", lambda r: {"items": [self.thread(*x) for x in self.comments]})

    def thread(self, ident, text, likes=0, replies=0, at="2027-01-06T18:00:00Z"):
        top = {"id": ident, "snippet": {"authorChannelId": {"value": f"utente{ident}"}, "textOriginal": text, "likeCount": likes, "publishedAt": at}}
        return {"snippet": {"topLevelComment": top, "totalReplyCount": replies}}

    def go(self, moment=None):
        if moment:
            self.at(moment)
        said = []
        worker.run(say=said.append, sleep=quiet)
        return "\n".join(said)

    def sent(self):
        return [r.json["snippet"] for r in self.api.calls("POST", "/yt/comments")]

    def test_risponde_modera_e_non_si_ripete(self):
        self.comments = [("c1", "E se guadagno 2.000?"), ("c2", "Contattami su WhatsApp +39 351 234 5678 per un prestito veloce"), ("c3", "Dati sbagliati, nessuno spende 344 di spesa"), ("c4", "passa dal mio canale")]
        log = self.go()
        self.assertEqual({x["parentId"] for x in self.sent()}, {"c1", "c3"})
        self.assertIn("738", next(x["textOriginal"] for x in self.sent() if x["parentId"] == "c1"))
        self.assertEqual([r.query["id"] for r in self.api.calls("POST", "/yt/comments/setModerationStatus")], ["c2"], "nasconde solo lo spam evidente")
        self.assertNotIn("WhatsApp", log, "i testi non finiscono nei log")
        self.go("2027-01-06T19:30:00")
        self.assertEqual(len(self.sent()), 2, "un secondo giro non risponde di nuovo")
        state = worker.load_state()
        why = {row["why"] for row in state["human"]}
        self.assertIn("contesta un dato: ricontrollare la fonte", why)
        saved = worker.state_path().read_text(encoding="utf-8")
        self.assertNotIn("utente", saved)
        self.assertNotIn("351", saved)
        self.assertFalse(re.search(r'"c[1-4]"', saved), "gli id dei commenti sono cifrati")

    def test_dry_run_legge_e_basta(self):
        os.environ["DRY_RUN"] = "true"
        self.comments = [("c1", "E se guadagno 2.000?"), ("c2", "Scrivimi su telegram t.me/abc")]
        self.assertIn("nessuna risposta inviata", self.go())
        self.assertEqual({r.method for r in self.api.seen if r.path != "/token"}, {"GET"})
        self.assertFalse(worker.state_path().exists())

    def test_solo_pubblicazione_non_tocca_i_commenti(self):
        self.comments = [("c1", "E se guadagno 2.000?")]
        for args, reads in ((["--senza-commenti"], 0), ([], 1)):
            with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(worker, "PAUSE", (0, 0)):
                self.assertEqual(scheduler.main(["tick", "--senza-video", *args]), 0)
            self.assertEqual(len(self.api.calls("GET", "/yt/commentThreads")), reads)

    def test_revisione_poi_approva(self):
        os.environ["COMMUNITY_REPLIES"] = "revisione"
        self.comments = [("c1", "E se guadagno 2.000?"), ("c3", "in che zona di Milano? a Lambrate pago 850")]
        self.go()
        self.assertEqual(self.sent(), [])
        self.assertEqual(len(worker.load_state()["pending"]), 2)
        with contextlib.redirect_stdout(io.StringIO()):
            worker.approve(["1"], sleep=quiet)
        self.assertEqual(len(self.sent()), 1)
        self.assertEqual(len(worker.load_state()["pending"]), 1)

    def test_risposte_spente(self):
        os.environ["COMMUNITY_REPLIES"] = "off"
        self.comments = [("c1", "E se guadagno 2.000?")]
        self.go()
        self.assertEqual(self.sent(), [])

    def test_limite_per_giro(self):
        self.comments = [("c1", "E se guadagno 2.000?"), ("c2", "la caparra è il vero problema"), ("c3", "E se guadagno 1.800?"), ("c4", "a Lambrate pago 850"), ("c5", "io vivo con i miei")]
        with mock.patch.object(worker, "RUN_LIMIT", 2):
            self.go()
            self.assertEqual(len(self.sent()), 2)
            self.go("2027-01-06T19:30:00")
        self.assertEqual(len({x["parentId"] for x in self.sent()}), 4, "gli altri ricevono risposta al giro dopo")
        self.assertLessEqual((worker.RUN_LIMIT, worker.POST_LIMIT), (15, 30))

    def test_limite_al_giorno(self):
        self.comments = [("c1", "E se guadagno 2.000?"), ("c2", "Contattami su WhatsApp +39 351 234 5678 per un prestito veloce"), ("c3", "la caparra è il vero problema")]
        with mock.patch.dict(worker.DAY_LIMIT, {"youtube": {"reply": 1, "hide": 0}}):
            self.go()
        self.assertEqual((len(self.sent()), len(self.api.calls("POST", "/yt/comments/setModerationStatus"))), (1, 0))
        self.go("2027-01-07T08:00:00")
        self.assertEqual((len(self.sent()), len(self.api.calls("POST", "/yt/comments/setModerationStatus"))), (2, 1), "il giorno dopo riprende da lì")

    def test_quota_finita_non_consuma_le_frasi(self):
        self.comments = [("c1", "E se guadagno 2.000?"), ("c2", "la caparra è il vero problema")]
        self.api.on("POST", "/yt/comments", (403, {"error": {"message": "quota", "errors": [{"reason": "quotaExceeded"}]}}))
        self.go()
        post = worker.load_state()["posts"][self.post["id"]]
        self.assertEqual((post["used"], post["seen"]), ({}, {}))
        self.api.on("POST", "/yt/comments", {"id": "risposta"})
        before = len(self.sent())
        self.go("2027-01-06T20:30:00")
        self.assertEqual(len(self.sent()) - before, 2, "al giro dopo riparte da dove era rimasto")

    def test_risposta_forse_inviata_non_si_rimanda(self):
        self.comments = [("c1", "E se guadagno 2.000?")]
        self.api.on("POST", "/yt/comments", DROP)
        self.go()
        self.api.on("POST", "/yt/comments", {"id": "risposta"})
        self.go("2027-01-06T19:30:00")
        self.assertEqual(len(self.sent()), 1)

    def test_commento_vecchio_o_gia_risposto(self):
        self.comments = [("c1", "E se guadagno 2.000?", 0, 0, "2027-01-02T10:00:00Z"), ("c2", "E se guadagno 1.800?", 0, 1)]
        self.go()
        self.assertEqual(self.sent(), [])

    def test_cadenza_di_lettura(self):
        self.comments = [("c1", "ok")]
        reads = lambda: len(self.api.calls("GET", "/yt/commentThreads"))  # noqa: E731
        self.go("2027-01-06T19:00:00")
        self.go("2027-01-06T19:02:00")
        self.assertEqual(reads(), 1, "nelle prime 3 ore ogni 5 minuti")
        self.go("2027-01-06T19:05:00")
        self.go("2027-01-07T12:00:00")
        self.go("2027-01-07T12:30:00")
        self.assertEqual(reads(), 3, "nel primo giorno ogni ora")
        self.go("2027-01-14T18:00:00")
        self.assertEqual(reads(), 3, "dopo 7 giorni basta")

    def test_instagram(self):
        rows = [{"id": "c1", "username": "a", "text": "in proporzione, punto.", "timestamp": "2027-01-06T18:10:00+0000"}, {"id": "c2", "username": "b", "text": "scambio di follow? ricambio subito", "timestamp": "2027-01-06T18:20:00+0000"}]
        self.api.on("GET", "/ig/MEDIA1/comments", {"data": rows})
        self.item(status="published", platform="instagram", sid="CR-001", when="2027-01-06T18:00:00", remote_id="MEDIA1", published_at=c.parse_dt("2027-01-06T18:00:00").isoformat())
        self.go()
        self.assertEqual(len(self.api.calls("POST", "/ig/c1/replies")), 1)
        self.assertEqual(self.api.calls("POST", "/ig/c2")[0].form, {"hide": "true"})

    def test_i_voti_si_contano(self):
        self.comments = [("c1", "Sto con Giulia ❤️"), ("c2", "ha ragione lui"), ("c3", "Giulia o Marco?"), ("c4", "bel video")]
        self.item(status="published", sid="CR-001", when="2027-01-06T18:00:00", remote_id="VIDEO2", published_at=c.parse_dt("2027-01-06T18:00:00").isoformat(), url="https://www.youtube.com/shorts/VIDEO2")
        self.api.on("GET", "/yt/commentThreads", lambda r: {"items": [self.thread(*x) for x in self.comments] if r.query["videoId"] == "VIDEO2" else []})
        self.go()
        idea = next(x for x in c.read_json(c.P.comment_ideas)["ideas"] if x.get("base") == "CR-001")
        self.assertEqual((idea["votes"]["a"], idea["votes"]["b"]), (1, 1))

    def test_cinque_richieste_diventano_uno_script_in_calendario(self):
        asks = ("fate Roma", "e a Roma?", "Roma per favore, con lo stesso stipendio", "prossima Roma!", "a roma come si vive con 1500?")
        before = set(c.load_scripts())
        self.comments = [(f"c{n}", text, n) for n, text in enumerate(asks)]
        self.go()
        script = c.load_scripts()["QR-013"]
        self.assertIn("Roma", script["title"])
        self.assertTrue(validate.check_script(script).ok)
        self.assertTrue(validate.facts_pending(script), "resta fermo finché le fonti non sono confermate")
        calendar = c.read_json(c.P.calendar / "2027-01.json")
        days = [d["date"] for d in calendar["days"] for s in d["slots"] if s.get("content_id") == "QR-013"]
        self.assertEqual(len(days), 1)
        self.assertGreaterEqual(days[0], "2027-01-09")
        self.assertLess(days[0], "2027-01-19", "anticipato rispetto allo slot di partenza")
        self.assertEqual(build_calendar.check(calendar, c.load_scripts(), c.load_backlog()), [])
        doc = c.read_json(c.P.comment_ideas)
        self.assertEqual((doc["dataset"], doc["ideas"][0]["script_id"]), ("REAL", "QR-013"))
        self.assertIn("Roma", worker.load_cities(c.load_scripts())["done"])
        self.comments = [(f"d{n}", text, n) for n, text in enumerate(asks)]
        self.go("2027-01-06T20:30:00")
        self.assertEqual(set(c.load_scripts()) - before, {"QR-013"}, "non lo genera due volte")


class Growth(Sandbox):
    """Dalle idee agli script, senza rete."""

    def voices(self, *rows):
        base = {"label": "critica/dibattito", "likes": 0, "replies": 0, "side": "", "city": "", "about": "", "answered_by_rule": False, "at": c.now().isoformat()}
        return [{**base, **row} for row in rows]

    def test_cento_commenti_schierati_diventano_puntini(self):
        sides = ["a"] * 45 + ["b"] * 48 + [""] * 12
        found = ideas.collect(self.voices(*({"text": f"commento {n}", "script": "CR-001", "side": s, "about": "x"} for n, s in enumerate(sides))), c.load_scripts(), "REAL")
        made = ideas.grow(found, {"CR-001": "https://www.youtube.com/shorts/x"}, quiet)
        self.assertEqual(len(made), 1)
        script = c.load_scripts()[made[0]]
        self.assertEqual((script["format"], script["data"]["end"]), ("SM", 1000 - round(12 / 105 * 1000) - round(45 / 105 * 1000)))
        self.assertTrue(validate.check_script(script).ok)
        base = c.load_scripts()["CR-001"]
        self.assertEqual((script["topic"], script["body"][0]["voice"]), (base["topic"], base["body"][0]["voice"]), "chi non ha visto il dilemma se lo sente raccontare")
        self.assertIn("tu da che parte stai?", script["cta"]["voice"])

    def test_senza_una_vera_lite_niente_conteggio(self):
        for a, b, expected in ((95, 5, "risultato scontato"), (30, 20, "mancano 50")):
            rows = [{"text": f"c{n}", "script": "CR-003", "side": "a" if n < a else "b", "about": "x"} for n in range(a + b)]
            found = ideas.collect(self.voices(*rows), c.load_scripts(), "REAL")
            self.assertIn(expected, found["ideas"][0]["next"])

    def test_i_dati_finti_non_generano_script(self):
        before = sorted(p.name for p in c.P.scripts.iterdir()), (c.P.calendar / "2027-01.json").read_bytes(), c.P.backlog.read_bytes()
        shown = []
        found = worker.run_mock(shown.append)
        self.assertEqual(found["ideas"]["dataset"], "MOCK_ONLY")
        self.assertIn("script di prova QR-013: valido", "\n".join(shown))
        self.assertEqual(before, (sorted(p.name for p in c.P.scripts.iterdir()), (c.P.calendar / "2027-01.json").read_bytes(), c.P.backlog.read_bytes()))
        with self.assertRaises(ValueError):
            ideas.grow(found["ideas"], {}, quiet)
        c.write_json(c.P.comment_ideas, {"dataset": "REAL", "ideas": []})
        worker.run_mock(quiet)
        self.assertEqual(c.read_json(c.P.comment_ideas)["dataset"], "REAL", "i dati finti non coprono quelli veri")

    def test_argomenti_nuovi_senza_doppioni_e_senza_valanghe(self):
        words = "lampada tavolo gatto treno barca chiave penna libro sedia porta finestra orologio bicicletta zaino valigia ombrello scarpa cappello guanto sciarpa cintura occhiali telefono radio".split()
        rows = [{"text": f"Il prezzo {w} mi fa impazzire", "script": "SM-002", "likes": 30} for w in words]
        found = ideas.collect(self.voices(*rows), c.load_scripts(), "REAL")
        ideas.grow(found, {}, quiet)
        added = [t for t in c.load_backlog().values() if t.get("from_comment")]
        self.assertTrue(0 < len(added) <= ideas.MAX_OPEN_TOPICS)
        self.assertTrue(all(t["title"] and t["data_needed"] and t["poll"] for t in added))
        ideas.grow(ideas.collect(self.voices(*rows), c.load_scripts(), "REAL"), {}, quiet)
        self.assertEqual(len([t for t in c.load_backlog().values() if t.get("from_comment")]), len(added))

    def test_script_generati_validi_per_ogni_citta_e_dilemma(self):
        scripts, book = c.load_scripts(), c.read_json(c.P.intel / "cities.json")
        for city, data in book["cities"].items():
            report = validate.check_script(followups.city_script("QR-013", city, data, scripts["QR-004"]))
            self.assertEqual((city, report.errors, report.warnings), (city, [], []))
        for sid in [i for i in scripts if i.startswith("CR")]:
            for votes in ({"a": 118, "b": 160, "altro": 34}, {"a": 80, "b": 75, "altro": 0}):
                script = followups.count_script("SM-024", scripts[sid], votes, "https://x.invalid", "2027-01-12")
                report = validate.check_script(script)
                self.assertEqual((sid, report.errors), (sid, []))
                self.assertEqual(validate.script_platforms(script), validate.script_platforms(scripts[sid]) if scripts[sid].get("blocked_platforms") else list(c.PLATFORMS), "se il caso non può stare su una piattaforma, nemmeno il suo conteggio")

    def test_niente_dati_personali(self):
        text = ideas.anonymise("ciao @mario.rossi scrivimi a tizio@mail.it o al 347 123 4567 https://x.y/z grazie")
        for part in ("mario", "tizio", "347", "https"):
            self.assertNotIn(part, text)


@unittest.skipUnless(importlib.util.find_spec("anthropic"), "SDK anthropic non installato")
class Claude(LiveSandbox):
    """Le risposte facoltative di Claude, con l'SDK vero puntato sul server locale."""

    def setUp(self):
        super().setUp()
        import anthropic

        os.environ.update(ANTHROPIC_MODEL="modello-di-prova", ANTHROPIC_API_KEY="chiave-di-prova")
        self.client = anthropic.Anthropic(base_url=self.api.url, max_retries=0)
        self.script = c.load_scripts()["QR-004"]
        self.rows = [("E se guadagno 2.000?", "Con 2.000 te ne restano 738."), ("e il cane?", "")]

    def reply(self, texts, stop="end_turn"):
        self.api.on("POST", "/v1/messages", claude_says({"replies": [{"n": n, "text": t} for n, t in enumerate(texts)]}, stop))
        return llm.write_replies(self.script, self.rows, quiet, self.client)

    def test_richiesta_e_risposta(self):
        self.assertEqual(self.reply(["Con 2.000 ne restano 738. Dove li metteresti?", ""]), ["Con 2.000 ne restano 738. Dove li metteresti?", ""])
        body = self.api.calls("POST", "/v1/messages")[0].json
        self.assertEqual((body["model"], body["output_config"]["format"]["type"], body["fallbacks"]), ("modello-di-prova", "json_schema", "default"))
        self.assertNotIn("temperature", body)
        self.assertIn("E se guadagno 2.000?", body["messages"][0]["content"])

    def test_se_qualcosa_va_storto_restano_le_frasi_pronte(self):
        self.assertEqual(self.reply(["x", "y"], stop="refusal"), ["", ""])
        self.api.on("POST", "/v1/messages", (401, {"type": "error", "error": {"type": "authentication_error", "message": "no"}}))
        self.assertEqual(llm.write_replies(self.script, self.rows, quiet, self.client), ["", ""])

    def test_testo_fuori_regola_scartato(self):
        verdict = classify("E se guadagno 2.000?")
        ready = choose(verdict, "E se guadagno 2.000?", self.script, Memory(), worker.load_cities(c.load_scripts()))
        decision = worker.Decision({"id": "1", "text": "E se guadagno 2.000?"}, verdict, "rispondi", ready)
        before = ready.text
        for bad in ("Guarda qui https://truffa.example", "Restano 9.999 euro, vero?", "x" * 300):
            with mock.patch.object(llm, "write_replies", return_value=[bad]):
                worker.improve([decision], self.script, quiet)
            self.assertEqual(decision.reply.text, before)
        with mock.patch.object(llm, "write_replies", return_value=["Restano 738: e la pizza dove la metti?"]):
            worker.improve([decision], self.script, quiet)
        self.assertEqual(decision.reply.text, "Restano 738: e la pizza dove la metti?")


class Commands(Sandbox):
    def test_senza_chiavi_spiega_e_non_si_rompe(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(worker.main(["giro"]), 0)
            self.assertEqual(worker.main(["da-leggere", "--fatto"]), 0)
            self.assertEqual(worker.main(["risposte"]), 0)
            os.environ["COMMUNITY_REPLIES"] = "sempre"
            self.item(status="published", sid="QR-004", remote_id="V", published_at=c.now().isoformat())
            self.assertEqual(worker.main(["approva", "1"]), 1)
        self.assertIn("nessuna chiave YouTube o Instagram", out.getvalue())
        self.assertTrue(post_queue.load()["items"])
