# Fonti

Lette il 29 dicembre 2026. Dove non è scritto altro ho letto solo il riassunto del motore di ricerca: da qui le pagine non si aprono. Prima di appoggiare una decisione a una riga segnata *debole* va aperta la pagina.

Le fonti dei numeri nei video stanno accanto a ogni numero, nei file di `growth/scripts/` e in [LOTTO-01.md](../scripts/LOTTO-01.md). Quelle dei prezzi per città sono in [cities.json](cities.json).

## Quante views fa un video normale

- [short-form-video-benchmark-2026](https://github.com/Synthenova/short-form-video-benchmark-2026), ContHunt / Synthenova, licenza CC BY 4.0. **Dati scaricati e ricalcolati da noi.** Rilevazione del 23 novembre 2026, 1.500 video con testo in inglese, 5 nicchie, nessuna sui soldi. È la base di mediane, condivisioni, commenti e della proiezione.
- [Virlo, quante views senza follower](https://virlo.ai/blog/how-to-go-viral-on-tiktok-with-no-followers) e [Shorts contro TikTok](https://virlo.ai/data/youtube-shorts-vs-tiktok). *Debole:* le due pagine danno numeri diversi fra loro. Serve solo a stimare quanto le views crescono con i follower.
- [OverseerOS, video per arrivare a 100.000 iscritti](https://www.overseeros.com/blog/how-many-videos-to-get-100000-youtube-subscribers) e [a un milione](https://www.overseeros.com/blog/how-many-videos-to-get-1-million-youtube-subscribers).
- Follower ogni 1.000 views: [quattro canali Shorts pubblici](https://note.com/kumanomin/n/ne9d51c12a9c4?hl=en), [ClipForge](https://clip-forge.io/blog/youtube-shorts-distribution-playbook-2026). *Debole:* nessun riferimento autorevole.

## Soglie

- Scorrimento su Instagram: [Retensis su dati Socialinsider](https://retensis.com/blog/instagram-reels-skip-rate-benchmarks-2026).
- «Visto» contro «scorso via» su YouTube: [Metricool](https://metricool.com/youtube-shorts-algorithm/), [Everpop](https://everpop.app/blog/youtube-shorts-viewed-vs-swiped-away-fix).
- Condivisioni e commenti su TikTok: [TTCalculator](https://ttcalculator.net/data/engagement/tiktok-share-rate-benchmarks/), [Revid](https://www.revid.ai/case-studies/tiktok-engagement-benchmarks).
- Hashtag e orari: [Metricool, hashtag](https://metricool.com/blog/how-many-hashtags-to-use/), [Metricool, orari](https://metricool.com/it/quando-pubblicare-sui-social/).
- Quota guardata e completamento: *debole*, le fonti si contraddicono. Le nostre soglie sono ipotesi.

## Che cosa pagano le piattaforme

- TikTok non paga le views in Italia: [Dsottile](https://www.dsottile.it/quanto-si-guadagna-con-tiktok/), [elenco dei Paesi](https://monetizednow.com/creator-rewards-countries).
- YouTube, requisiti dal 1° febbraio 2027: [annuncio](https://support.google.com/youtube/blog/451804019/updates-to-the-youtube-partner-program-new-earning-opportunities-changes-to-eligibility), [requisiti di oggi](https://support.google.com/youtube/answer/12843009?hl=en).
- Quanto rendono gli Shorts: [AIR](https://air.io/en/air-data-findings/what-is-youtube-shorts-rpm-in-your-niche-in-2026); per la finanza [Virvid](https://virvid.ai/blog/most-profitable-ai-youtube-shorts-niches-2026-rpm-data), *debole*.
- Facebook, solo su invito: [ClipShort](https://www.clip-short.com/guides/facebook-content-monetization).

## Che cosa si può vendere

- Valore di un contatto: [Acquisto Media](https://acquistomedia.com/blog/affiliate-marketing-italia-come-funziona-quanto-rende-2026/). *Debole:* una fonte sola, ed è di chi vende il servizio.
- Sponsor: [Open](https://www.open.online/2026/07/02/quanto-guadagna-influencer-100-euro-post-35mila-euro/), [Investire Oggi](https://www.investireoggi.it/?p=201737).

## Regole che decidono che cosa non fare

- Giochi e lotterie su TikTok: [linee guida](https://www.tiktok.com/community-guidelines/en/regulated-commercial-activities?cgversion=2024H1update).
- Pubblicità delle scommesse in Italia: [AGCOM, delibera 132/19](https://www.agcom.it/sites/default/files/migration/delibera/Delibera%20132-19-CONS.pdf).
- Consigli finanziari sui social: [scheda ESMA e Consob](https://www.esma.europa.eu/sites/default/files/2026-01/IT_Italy_it_-_Finfluencers_factsheet.pdf).
- Commenti chiesti apertamente: [Meta](https://transparency.meta.com/it-it/features/approach-to-ranking/content-distribution-guidelines/engagement-bait).
- Contenuti non autentici su YouTube, il rischio maggiore per una fabbrica automatica: [regole di monetizzazione](https://support.google.com/youtube/answer/1311392?hl=en-GB), [TechCrunch, luglio 2026](https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/).
- Voci e testi generati, obbligo di dirlo: [AI Act, articolo 50](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force).

## Concorrenti

- Creator italiani di finanza: [StartupItalia](https://startupitalia.eu/social/content-creator-da-seguire-per-finanza/), [Investire ETF](https://www.investire-etf.it/influencer-finanziari-chi-sono-quanti-sono/), [Feedspot](https://podcast.feedspot.com/italy_finance_podcasts/). I nomi da seguire stanno in [watchlist.json](watchlist.json); profili e video non li ho potuti guardare, li misura il radar quando c'è la chiave.

## Limiti delle API

- YouTube: [costi in quota](https://developers.google.com/youtube/v3/determine_quota_cost), [che cosa si può fare con i dati](https://developers.google.com/youtube/terms/developer-policies). I dati degli altri si tengono al massimo 30 giorni e non si mescolano con altre fonti: per questo il radar li lascia fuori dal repository.
- Instagram: [pubblicazione](https://developers.facebook.com/documentation/instagram-platform/content-publishing), [account pubblici degli altri](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-facebook-login/business-discovery).
- TikTok: [pubblicazione](https://developers.tiktok.com/docs/en/content-posting-api-get-started). Finché l'app non passa la revisione i video restano privati, quindi si parte dalla bozza nell'app.

## Zone sicure e strumenti

- [Modelli delle zone coperte dalle app](https://github.com/dearxiao1008/tiktok-reels-shorts-safe-zone-templates), licenza MIT. **File letti.** Nessuna delle tre piattaforme pubblica misure ufficiali per i post normali: teniamo il lato più severo.
- Voce: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), Apache 2.0; [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), **codice letto**, MIT.
- Caratteri: Anton e Inter, licenza OFL, testi in `pipelines/assets/fonts/`.
