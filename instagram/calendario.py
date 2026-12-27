#!/usr/bin/env python3
"""Scrive calendario.csv: 30 giorni. Le date partono da INIZIO."""
import csv
from datetime import date, timedelta
from pathlib import Path

INIZIO = date(2027, 1, 4)
CASI = ["Ultima fetta senza chiedere", "«Sto arrivando» dal divano", "Puntata vista senza di te", "Vocale di 6 minuti",
        "Conto alla romana con aragosta", "Rotolo finito e non cambiato", "«Scegli tu» e poi boccia tutto",
        "Termostato alzato di nascosto", "Bottiglia vuota rimessa in frigo", "Visualizzato e non risposto",
        "Ha parcheggiato su due posti", "«5 minuti» di sonno, un'ora", "Regalo riciclato", "Caricatore sparito",
        "Spoiler «involontario»", "Piatti lasciati «in ammollo» da tre giorni", "Posto finestrino rubato",
        "Ha detto «non ho fame» e mangia il tuo", "Compleanno ricordato da Facebook", "Gruppo muto per un anno",
        "Riunione che poteva essere un messaggio", "Ananas sulla pizza ordinata per tutti", "Volume del video in treno",
        "Ha invitato gente senza avvisare"]
ALTRI = {6: "CAROSELLO Codice penale dell'amicizia", 13: "CAROSELLO Mandati di comparizione",
         20: "CAROSELLO Le sentenze della settimana (solo voti veri)", 27: "CAROSELLO Il Codice scritto dai follower",
         10: "REEL Appello del caso più diviso", 24: "REEL Le 3 pene più votate"}

casi = iter(CASI)
with open(Path(__file__).parent / "calendario.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["data", "giorno", "ora_test", "contenuto", "storie"])
    for g in range(1, 31):
        d = INIZIO + timedelta(g - 1)
        contenuto = ALTRI.get(g) or f"REEL Caso: {next(casi)}"
        storie = ["denuncia dal pubblico", "sondaggio sul caso", "sentenza con percentuali vere"][g % 3]
        ora = ["13:00", "19:00", "21:30"][(g - 1) % 3]
        w.writerow([d.isoformat(), g, ora, contenuto, storie])
