"""Script, calendario e validatore: gli script pronti passano, gli errori tipici vengono fermati."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import re

from pipelines import build_calendar, validate
from pipelines import common as c
from pipelines.tests.helpers import Sandbox


class Scripts(Sandbox):
    def setUp(self):
        super().setUp()
        self.scripts = c.load_scripts()

    def test_tutti_validi(self):
        self.assertEqual(set(self.scripts), {p.stem for p in c.P.scripts.glob("??-*.json")}, "nessun file saltato in silenzio")
        self.assertGreaterEqual(len(self.scripts), 29)
        for sid, script in self.scripts.items():
            self.assertEqual((sid, validate.check_script(script).errors), (sid, []))

    def test_frasi_legate_a_un_giorno(self):
        def warned(caption: str) -> bool:
            script = copy.deepcopy(self.scripts["QR-001"])
            script["platforms"]["tiktok"]["caption"] = caption
            return any("vale solo nel giorno previsto" in w for w in validate.check_script(script).warnings)

        for text in ("Domani partono i saldi", "Da oggi cambia tutto", "Oggi inizia il Black Friday", "E il mese è appena iniziato.", "Se ne parla da ieri", "Questa settimana i conti", "Il mese prossimo si paga"):
            self.assertTrue(warned(text), text)
        for text in ("Quanto valgono oggi 100 euro?", "«Da domani paghi tu»", "Quello che paghi oggi", "Per chi ha appena firmato"):
            self.assertFalse(warned(text), text)
        found = {sid: [w for w in validate.check_script(s).warnings if "giorno previsto" in w] for sid, s in self.scripts.items()}
        self.assertEqual({sid: w for sid, w in found.items() if w}, {}, "gli script già scritti devono valere anche se il piano parte più tardi")

    def broken(self, sid: str, change) -> str:
        script = copy.deepcopy(self.scripts[sid])
        change(script)
        return " | ".join(validate.check_script(script).errors)

    def test_errori_fermati(self):
        def put(path, value):
            def change(script):
                node = script
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = value

            return change

        cases = [
            ("QR-001", put(["body", 1, "amount"], -1), "contatore arriva a"),
            ("SM-001", put(["data", "end"], 41), "puntini finiscono a"),
            ("QR-001", put(["hooks", "A", "voice"], "Ciao ragazzi, oggi parliamo di 100 euro"), "apertura lenta"),
            ("QR-001", put(["hooks", "A", "voice"], "1.500 euro al mese a Firenze. Guarda quanto resta."), "hook A: 4,1 s, massimo 4,0"),
            ("QR-001", put(["hooks", "B", "pattern"], self.scripts["QR-001"]["hooks"]["A"]["pattern"]), "stesso pattern"),
            ("QR-001", put(["cta", "voice"], "Tagga un amico che spende troppo?"), "richiesta esplicita di interazione"),
            ("QR-001", put(["cta"], {"voice": "Ecco fatto.", "screen": ["ECCO FATTO"]}), "non fa una domanda"),
            ("CR-001", put(["replies", "sides", "b"], "si divide in proporzione allo stipendio"), "da una a quattro parole"),
            ("QR-001", put(["payoff", "voice"], "Ti restano 7.777 euro, forse."), "numero senza origine"),
            ("QR-001", put(["platforms", "youtube", "title"], "x" * 101), "titolo di 101"),
            ("QR-001", put(["platforms", "tiktok", "hashtags"], ["#a"] * 6), "6 hashtag"),
            ("QR-001", put(["platforms", "tiktok", "caption"], "Compra azioni adesso"), "consiglio d'investimento"),
            ("QR-001", put(["niche"], "cucina"), "topic_mismatch"),
            ("QR-001", put(["share_trigger"], {}), "motivo di condivisione"),
            ("QR-001", put(["facts"], []), "nessuna fonte|numero senza origine"),
            ("CR-002", put(["blocked_platforms"], []), "gioco o lotterie|mancano i testi"),
            ("SM-001", put(["clear", "about"], "puntini"), "serve una parola precisa, non «puntini»"),
            ("QR-001", put(["clear"], {"about": "conto"}), "clear.why: serve una parola precisa"),
            ("QR-001", put(["topic"], "10.000 EURO FERMI DAL 2021"), "topic: serve la domanda del video"),
            ("QR-001", put(["topic"], "QUANTO VALGONO " * 4 + "?"), "al massimo 58 caratteri"),
            ("QR-001", put(["data", "label"], ""), "data.label: serve"),
            ("CR-001", put(["stake"], ""), "stake: serve"),
            ("CR-001", put(["cast", "a", "wants"], ""), "cast.a.wants: serve che cosa vuole GIULIA"),
            ("QR-001", put(["cta", "example"], "Sì"), "cta.example: serve un commento d'esempio"),
            ("QR-001", put(["poll", "question"], "I soldi sul conto?"), "chi guarda la storia non ha visto il video"),
            ("QR-001", put(["poll", "question"], "Diecimila euro fermi sul conto: li lasci lì oppure li usi per qualcosa?"), "una domanda intera fino a 60 caratteri"),
            ("QR-001", put(["poll", "b"], "LI LASCIO LÌ"), "due risposte diverse"),
            ("QR-001", put(["poll", "question"], "Ne restano 8.065 €: li lasci lì, o li usi?"), "sondaggio della storia: svela il numero del payoff"),
            ("SM-001", put(["body", 0, "voice"], "Su 1.000 iscritti, 630 smettono e 370 restano."), "3 cifre in una frase, massimo 2"),
        ]
        for sid, change, expected in cases:
            self.assertRegex(self.broken(sid, change), expected)

    def test_si_capisce_vedendolo_una_volta_sola(self):
        """La prima versione di QR-001: i soldi calavano e nessuno diceva che era colpa dei prezzi. Chi l'ha vista non l'ha capita."""
        def first_version(script):
            script["body"][0]["voice"] = "Gennaio 2021. Li lasci lì e non li tocchi."

        found = self.broken("QR-001", first_version)
        self.assertRegex(found, "nessuno dice perché: «prezzi»")
        self.assertRegex(found, "hook C: nelle prime due frasi non si sente «conto»")
        self.assertNotRegex(found, "hook [AB]:", "queste due aperture il conto lo nominano")

        def late(script):  # il motivo arriva quando la cifra è già scesa
            script["body"][0]["voice"], script["body"][2]["voice"] = "Li lasci sul conto nel 2021.", "Colpa dei prezzi: altri 983."

        self.assertRegex(self.broken("QR-001", late), "va detto entro il primo calo")
        self.assertEqual(self.broken("CR-001", lambda s: s.update(clear={"about": "AFFÌTTO"})), "", "maiuscole e accenti non contano, e un dilemma non ha un perché")

    def test_la_domanda_finale_basta_da_sola(self):
        """Chi ha visto la prima versione non ha capito «cosa paghi di più oggi?». La domanda dice di che cosa si parla, e dove rispondere."""
        def ending(voice):
            return lambda s: s["cta"].update(voice=voice)

        cases = [
            ("QR-001", "Cosa paghi di più oggi? Scrivilo nei commenti.", "non si capisce da sola"),
            ("QR-001", "E tu che ne pensi? Scrivilo nei commenti.", "non si capisce da sola"),
            ("QR-001", "Che cosa paghi il doppio rispetto al 2021, per colpa dell'inflazione?", "non dice dove rispondere"),
            ("QR-001", "Che cosa paghi il doppio rispetto al 2021, per colpa dell'inflazione? Scrivilo nei commenti.", ""),
            ("CR-001", "Affitto a metà, o in base allo stipendio? Scrivi nei commenti.", "chiede «Chi ha ragione"),
            ("CR-001", "Chi ha ragione, Giulia o lui? Scrivi nei commenti con chi stai, e perché.", "non nomina tutti e due"),
        ]
        for sid, voice, expected in cases:
            found = self.broken(sid, ending(voice))
            self.assertRegex(found, expected) if expected else self.assertEqual(found, "", voice)

    def test_nessun_compito_a_chi_guarda(self):
        """I conti li facciamo noi: chi guarda commenta. Vale per la voce e per lo schermo."""
        for text in ("Calcola quanto hai perso.", "Fai la somma dei tuoi abbonamenti.", "Moltiplicate per dodici.", "Fai così: guarda lo scontrino."):
            self.assertIn("compito a chi guarda", self.broken("QR-001", lambda s, text=text: s["body"][0].update(voice=text)), text)
            self.assertIn("compito a chi guarda", self.broken("QR-001", lambda s, text=text: s["payoff"]["screen"].append(text.upper())), text)
        for text in ("La somma la facciamo noi", "Così fan tutti"):
            self.assertNotIn("compito", self.broken("QR-001", lambda s, text=text: s["payoff"]["screen"].append(text.upper())), text)
        for sid, script in self.scripts.items():
            said = " ".join([script["cta"]["voice"], *script["cta"]["screen"]]).lower()
            self.assertIn("nei commenti", said, sid)
            self.assertNotIn("fai così", said, sid)

    def test_aperture_con_la_loro_immagine(self):
        """SMENTITA, CONTO_IN_CORSO e CONFLITTO_DIRETTO disegnano ciò che la frase dice: se manca, il video non avrebbe senso."""
        def hook(pattern, voice, screen):
            return lambda s: s["hooks"].update(A={**s["hooks"]["A"], "pattern": pattern, "voice": voice, "screen": screen})

        drops = [-b["amount"] for b in self.scripts["QR-002"]["body"] if b["role"] == "drop"]
        quarrel = ["«TOCCA A TE»", "«E PERCHÉ?»"]
        cases = [
            ("SM-001", hook("SMENTITA", "«Uno su due ce la fa.» Non è così.", ["UNO SU DUE", "NON È COSÌ"]), "frase fatta"),
            ("SM-001", hook("SMENTITA", "«Uno su due ce la fa.» Non è così.", ["«UNO SU DUE»", "NON È COSÌ"]), ""),
            ("QR-001", hook("SMENTITA", "«Uno su due ce la fa.» Non è così.", ["«UNO SU DUE»", "NON È COSÌ"]), "solo nel format SM"),
            ("QR-002", hook("CONTO_IN_CORSO", f"Via {drops[0]} euro. Di già.", ["DI GIÀ"]), ""),
            ("QR-002", hook("CONTO_IN_CORSO", "I tuoi soldi se ne vanno.", ["SE NE VANNO"]), "cali veri del conto"),
            ("QR-002", hook("CONTO_IN_CORSO", " ".join(f"{d}." for d in drops), ["TUTTI"]), "mai tutti"),
            ("CR-001", hook("CONFLITTO_DIRETTO", "«Tocca a te.» «E perché?»", quarrel), ""),
            ("CR-001", hook("CONFLITTO_DIRETTO", "Lei dice: «Tocca a te.» «E perché?»", quarrel), "due battute"),
            ("CR-001", hook("CONFLITTO_DIRETTO", "«Tocca a te. E perché?»", quarrel), "due battute"),
        ]
        for sid, change, expected in cases:
            found = self.broken(sid, change)
            self.assertRegex(found, expected) if expected else self.assertEqual(found, "", (sid, expected))

    def test_ogni_script_applica_la_prova_della_sua_settimana(self):
        tests = c.tests_by_content()
        self.assertGreaterEqual(len([sid for sid in self.scripts if "rule" in tests.get(sid, {})]), 12)
        for sid, script in self.scripts.items():
            self.assertEqual(validate.off_test(script, tests.get(sid)), [], sid)

    def test_prova_non_applicata(self):
        """Ogni regola del registro ferma uno script che non la rispetta, e chi la rispetta passa."""
        rules = {t["id"]: t for t in c.read_json(c.P.registry)["tests"] if "rule" in t}
        quoted, missing = copy.deepcopy(self.scripts["CR-001"]), copy.deepcopy(self.scripts["QR-004"])
        quoted["payoff"]["voice"] = "Il giudice direbbe: «la differenza la metti tu»."
        missing["comment_trigger"]["pattern"] = "COSA_MANCA"
        cases = [
            ("T-QR-2", "QR-001", r"drop: dura \d,\d s, massimo 2,5", "QR-010"), ("T-QR-3", "QR-004", "dal più grande al più piccolo", "QR-012"),
            ("T-QR-4", "QR-001", "di tipo STIMA_PERSONALE, serve COSA_MANCA", missing), ("T-QR-5", "QR-001", r"dura 3\d,\d s, serve fra 21 e 25", None),
            ("T-SM-2", "SM-001", "hook A: i puntini non si spengono", "SM-008"), ("T-SM-5", "SM-001", "stage: 2 volte, ne servono da 4 a 5", None),
            ("T-CR-2", "CR-001", r"twist: comincia al secondo 2\d,\d, serve fra 12 e 15", "CR-005"), ("T-CR-4", "CR-001", "manca la frase da dire", quoted),
        ]  # fmt: skip
        self.assertEqual(sorted(rules), sorted(row[0] for row in cases), "ogni regola ha il suo caso")
        for tid, wrong, expected, right in cases:
            self.assertRegex(" | ".join(validate.off_test(self.scripts[wrong], rules[tid])), expected)
            if right:
                self.assertEqual(validate.off_test(self.scripts.get(right, right) if isinstance(right, str) else right, rules[tid]), [])

    def test_tempi_veri_con_un_po_di_tolleranza(self):
        script, rule = self.scripts["QR-010"], {"part": "drop", "max_seconds": 2.5}
        beats = c.timeline(script, "A")
        drop = next(b for b in beats if b["role"] == "drop")
        for length, problems in ((2.6, 0), (2.8, 1)):
            drop["end"] = drop["start"] + length
            self.assertEqual(len(validate.test_problems(script, "A", rule, beats)), problems)

    def test_puntini_gia_in_moto_nell_apertura(self):
        """Con remain in ogni hook il primo passaggio è l'apertura stessa: basta un altro stage."""
        script = copy.deepcopy(self.scripts["SM-001"])
        stages = [b for b in script["body"] if b["role"] == "stage"]
        script["body"] = [b for b in script["body"] if b["role"] != "stage" or b is stages[-1]]
        self.assertIn("stage: 1 volte", " ".join(validate.structure_problems(script)))
        for hook in script["hooks"].values():
            hook["remain"] = script["body"][0]["remain"]
        self.assertNotIn("stage", " ".join(validate.structure_problems(script)))
        script["hooks"]["B"]["remain"] = script["data"]["end"] - 1
        self.assertIn("puntini a", " ".join(validate.check_script(script).errors))

    def test_non_svela_il_finale(self):
        script = copy.deepcopy(self.scripts["QR-001"])
        script["platforms"]["tiktok"]["caption"] = f"Alla fine restano {c.num_it(script['data']['end'])} euro"
        self.assertIn("svela il numero", " | ".join(validate.check_script(script).errors))

    def test_cambio_di_fonte_richiede_nuova_conferma(self):
        script = self.scripts["QR-004"]
        fact = next(f for f in script["facts"] if "39" in f["claim"])
        fact["recheck"] = True
        self.assertTrue(validate.facts_pending(script))
        validate.confirm_facts(script)
        self.assertEqual(validate.facts_pending(script), [])
        fact["claim"] = fact["claim"].replace("39", "42")
        self.assertEqual(len(validate.facts_pending(script)), 1)

    def test_tre_hook_diversi_e_catalogo(self):
        known = {p["id"] for p in c.read_json(c.P.intel / "hook_patterns.json")["patterns"]}
        for script in self.scripts.values():
            used = [h["pattern"] for h in script["hooks"].values()]
            self.assertEqual(len(set(used)), 3)
            self.assertLessEqual(set(used), known)

    def test_calcoli_sicuri(self):
        self.assertAlmostEqual(c.safe_eval("compleanno(23)"), 0.507, places=3)
        self.assertAlmostEqual(c.safe_eval("rata(150000, 0.0367, 25)"), 765, delta=2)
        self.assertAlmostEqual(c.safe_eval("taeg(1200, 20, 102, 12)"), 0.0703, places=4)
        self.assertAlmostEqual(c.safe_eval("taeg(1000, 0, 100, 10)"), 0, places=6)
        for bad in ("__import__('os')", "(1).__class__", "open('x')", "round(1, ndigits=2)", "'a'*3"):
            with self.assertRaises((ValueError, SyntaxError), msg=bad):
                c.safe_eval(bad)

    def test_comando(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(validate.main([]), 0)
            self.assertEqual(validate.main(["QR-999"]), 2)
            self.assertEqual(validate.main(["--json", "QR-001"]), 0)
        self.assertIn(f"{len(self.scripts)} validi su {len(self.scripts)}", out.getvalue())


class Calendar(Sandbox):
    def setUp(self):
        super().setUp()
        self.calendar = c.read_json(c.P.calendar / "2027-01.json")

    def test_gennaio(self):
        self.assertEqual(build_calendar.check(self.calendar, c.load_scripts(), c.load_backlog()), [])
        posts = list(c.iter_posts(self.calendar))
        self.assertEqual((len(self.calendar["days"]), len(posts)), (31, 186))
        self.assertEqual({(d["date"], p): 2 for d, _, p, _ in posts}, {(d["date"], p): sum(1 for a, _, b, _ in posts if a["date"] == d["date"] and b == p) for d, _, p, _ in posts})
        self.assertTrue(all(len(d["stories"]) == 3 for d in self.calendar["days"]))

    def test_le_prime_due_settimane_sono_pronte(self):
        self.assertEqual([s["status"] for d in self.calendar["days"][:14] for s in d["slots"]], ["SCRIPTED"] * 28)

    def test_ogni_hook_passa_su_ogni_piattaforma(self):
        for fmt in c.FORMATS:
            seen = {(platform, post["hook"]) for _, slot, platform, post in c.iter_posts(self.calendar) if slot["format"] == fmt}
            self.assertEqual(len(seen), 9, fmt)

    def test_rifare_il_mese(self):
        """Test, orari e hook escono uguali; i giorni già scritti restano com'erano, anche se l'ordine è stato cambiato."""
        def frame(calendar):
            return [[{k: v for k, v in s.items() if k not in ("content_id", "title")} for s in d["slots"]] for d in calendar["days"]]

        def again():
            return build_calendar.build("2027-01", build_calendar.load_plan(), build_calendar.load_registry(), c.load_scripts(), c.load_backlog())

        done = [n for n, d in enumerate(self.calendar["days"]) if any(s["status"] == "SCRIPTED" for s in d["slots"])]
        self.assertGreaterEqual(len(done), 14)
        made = again()
        self.assertEqual(frame(made), frame(self.calendar))
        self.assertEqual([made["days"][n] for n in done], [self.calendar["days"][n] for n in done])
        self.assertEqual(build_calendar.check(made, c.load_scripts(), c.load_backlog()), [])
        (c.P.calendar / "2027-01.json").unlink()
        fresh = again()
        self.assertEqual([[s["posts"] for s in d["slots"]] for d in fresh["days"]], [[s["posts"] for s in d["slots"]] for d in self.calendar["days"]], "anche da zero gli orari e la rotazione degli hook sono quelli")
        self.assertEqual(build_calendar.check(fresh, c.load_scripts(), c.load_backlog()), [])

    def test_titoli_e_sondaggi_seguono_gli_script(self):
        """Riscritto uno script, il calendario prende il titolo nuovo. Il sondaggio solo da oggi in poi: quelli di prima sono già usciti così."""
        scripts = c.load_scripts()
        self.assertEqual(build_calendar.align(self.calendar, scripts), 0, "rilanciare python3 -m agents --senza-video")
        polls = {d["date"]: next(s for s in d["stories"] if s["type"] == "poll") for d in self.calendar["days"]}
        titles = {s["content_id"]: s for d in self.calendar["days"] for s in d["slots"] if s.get("content_id")}
        before, after = polls["2027-01-04"], polls["2027-01-11"]
        for story in (before, after):
            scripts[story["content_id"]].update(title="Titolo nuovo", poll={"question": "Domanda nuova, scritta per intero?", "a": "SÌ", "b": "NO"})
        self.at("2027-01-08T09:00:00")
        self.assertEqual(build_calendar.align(self.calendar, scripts), 3, "due titoli e un sondaggio")
        self.assertEqual(build_calendar.align(self.calendar, scripts), 0)
        self.assertEqual({titles[story["content_id"]]["title"] for story in (before, after)}, {"Titolo nuovo"})
        self.assertNotIn("Domanda nuova", before["question"])
        self.assertEqual((after["type"], after["question"], after["b"]), ("poll", "Domanda nuova, scritta per intero?", "NO"))

    def test_errori_trovati(self):
        def broken(change):
            data = copy.deepcopy(self.calendar)
            change(data["days"])
            return " | ".join(build_calendar.check(data, c.load_scripts(), c.load_backlog()))

        self.assertIn("giorni mancanti", broken(lambda d: d.pop(5)))
        self.assertIn("giorni mancanti", broken(lambda d: d.reverse()))
        self.assertEqual(broken(lambda d: d.pop()), "", "l'ultimo mese può finire prima")
        c.write_json(c.P.calendar / "2027-02.json", {"month": "2027-02", "days": []})
        self.assertIn("giorni mancanti", broken(lambda d: d.pop()), "ma non se ne segue un altro")
        self.assertIn("già usato", broken(lambda d: d[1]["slots"][0].update(content_id=d[0]["slots"][0]["content_id"])))
        self.assertIn("non esiste", broken(lambda d: d[1]["slots"][0].update(content_id="QR-999")))
        self.assertIn("troppo vicini", broken(lambda d: d[0]["slots"][1]["posts"]["tiktok"].update(time="13:00")))
        self.assertIn("tre storie", broken(lambda d: d[0]["stories"].pop()))
        self.assertIn("lo script esiste", broken(lambda d: d[0]["slots"][0].update(status="TO_WRITE")))
        self.assertIn("varianti sbilanciate", broken(lambda d: [s["posts"]["tiktok"].update(hook="A") for x in d for s in x["slots"] if s.get("format") == "QR"]))

    def test_script_nuovo_anticipato(self):
        script = {**c.load_scripts()["QR-001"], "id": "QR-013"}
        c.write_json(c.P.scripts / "QR-013.json", script)
        where = lambda cal, ident: next(d["date"] for d in cal["days"] for s in d["slots"] if s.get("content_id") == ident)  # noqa: E731
        old = where(self.calendar, "QR-013")
        day = build_calendar.bring_forward("QR-013", "2027-01-09")
        after = c.read_json(c.P.calendar / "2027-01.json")
        self.assertEqual(day, where(after, "QR-013"))
        self.assertTrue("2027-01-09" <= day < old)
        self.assertEqual(build_calendar.check(after, c.load_scripts(), c.load_backlog()), [])
        ids = lambda cal: sorted(s["content_id"] for d in cal["days"] for s in d["slots"] if s.get("content_id"))  # noqa: E731
        self.assertEqual(ids(after), ids(self.calendar), "si scambiano, nessun argomento si perde")
        self.assertEqual(build_calendar.bring_forward("QR-013", "2027-01-20"), day, "non torna mai indietro")

    def test_mese_senza_argomenti_si_ferma(self):
        def february(backlog):
            return build_calendar.build("2027-02", build_calendar.load_plan(), build_calendar.load_registry(), c.load_scripts(), backlog)["days"]

        used = {s["content_id"] for d in self.calendar["days"] for s in d["slots"] if s.get("content_id")}
        free = len([i for i, t in c.load_backlog().items() if i not in used and i not in c.load_scripts() and t["niche"] != "ai_tool"])  # la riserva aspetta fuori
        self.assertEqual(len(february(c.load_backlog())), free // 2, "due video al giorno, poi basta: mai una giornata a metà")
        with self.assertRaisesRegex(ValueError, "argomenti finiti"):
            february({i: t for i, t in c.load_backlog().items() if i in used})
        with self.assertRaisesRegex(ValueError, "il piano comincia il 1° gennaio 2027"):
            build_calendar.build("2026-12", build_calendar.load_plan(), build_calendar.load_registry(), c.load_scripts(), c.load_backlog())


class Intelligence(Sandbox):
    def test_json_leggibili_e_senza_segnaposto(self):
        for path in [*c.P.growth.rglob("*.json"), *(c.REPO_ROOT / "pipelines").glob("*.json")]:
            text = path.read_text(encoding="utf-8")
            json.loads(text)
            self.assertIsNone(re.search(r"\b(TODO|FIXME|lorem ipsum|xxx+)\b", text, re.I), path)

    def test_backlog_completo(self):
        need = ("title", "angle", "hook_seed", "comment_question", "send_to", "data_needed", "poll")
        for ident, topic in c.load_backlog().items():
            self.assertTrue(all(topic.get(k) for k in need), ident)
            self.assertIn(topic["niche"], c.NICHES)
