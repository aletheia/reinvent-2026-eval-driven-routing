# Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy

Chalk talk, 60 minuti, livello 300. Da leggere ad alta voce.
Luca Bianchi, AWS AI Hero.
I numeri vengono da BENCHMARK.md, da RESULTS.md, RESULTS-arc.md e RESULTS-more-datasets.md, dalle lavagne già disegnate, e dal manifest di PR #19. Dove un numero non è sulla lavagna né in quelle fonti, c'è scritto [DA VERIFICARE].
La striscia metrica è in basso sulle lavagne 8, 9, 10 e 11, stesso posto. I confronti v1, v2 e v3 sono anche sulla lavagna del passo 12, presi da BENCHMARK.md.

Ordine delle lavagne: 1 misconception, 2 la curva, 3 il metodo, 4 ARC router v2, 5 plan D, 6 tre dataset router v3, 7 il giudice, 8 versioni dei modelli, 9 router v1, 10 router v2, 11 router v3, 12 la domanda aperta, 13 il bonus, 14 la chiusura.

---

## Apertura. Il problema. Circa 4 minuti.

[LAVAGNA: passo 1, Drawing 1, The misconception, b1-misconception]

Buonasera. Io sono Luca Bianchi, AWS AI Hero.

Il titolo resta questo. Eval-Driven LLM Routing: Cut Costs Without Losing Accuracy.

Partiamo da un'abitudine, non da un modello.

[LAVAGNA: a sinistra, FLAT PLAN]

Se pagate un canone fisso, Opus e Luna sembrano costare uguale. Chiedere sempre il modello più grande sembra gratis.

[LAVAGNA: a destra, PAY AS YOU GO]

Sull'API ogni token ha un prezzo. Opus costa di più. Luna costa di meno. Sempre il modello più grande smette di essere un'abitudine e diventa una spesa.

La domanda della sala è semplice. Chi paga a token, oggi? Chi se ne accorgerebbe se il conto raddoppiasse?

Tenete la risposta. Ci torniamo.

---

## La domanda. Una curva, non un numero. Circa 5 minuti.

[LAVAGNA: passo 2, Drawing 2, The question, b2-question]

Il problema non è un unico punteggio.

In orizzontale mettiamo costo e latenza. In verticale la qualità.

Il punto nero in alto a destra è sempre il modello più grande. Costa di più. Di solito è il più accurato.

Gli altri punti sono scelte. Meno qualità, per meno costo e meno latenza. Quanto meno, lo decidete voi.

Non c'è una risposta sola. Dipende dal compito. Dipende da chi paga.

Una persona sceglie il punto. Il router non lo sceglie al posto vostro. Lo mette sul tavolo.

Le percentuali sulla lavagna sono vuote di proposito. Sono le vostre. Le riprendiamo quando arriviamo ad ARC.

---

## Il metodo. Circa 5 minuti.

[LAVAGNA: passo 3, Drawing 3, The method, b3-method]

Il metodo è lo stesso per tutto il resto del talk.

Prendete un insieme di compiti etichettato, pubblico, fissato a una revisione.

Lo fate rispondere a tre celle. Piccolo è GPT-6 Luna. Medio è Sonnet 5.5. Grande è Opus 5.5, effort medium. Lo dice il footer della lavagna.

Misurate qualità, costo e latenza.

Poi separate. Il dev serve a scegliere la regola. Congelate la configurazione e l'hash prima del test. L'held-out non si tocca, e si legge una volta sola.

Stesso prompt generico per ogni modello. Nessun prompt ritoccato per compito. Ogni decisione resta nel log.

Il metodo non cambia. Cambia la regola. Prima v1, poi v2, poi v3. Non lo confrontiamo adesso. Lo raccontiamo dopo il giudice, lavagna per lavagna.

---

## ARC. Il router v2 mette il tradeoff sul tavolo. Circa 6 minuti.

[LAVAGNA: passo 4, Drawing 4, ARC, b4-arc. Router v2. Held-out, 300 item, una sola lettura.]

ARC è un esame a scelta multipla. Exact match. Nessun giudice.

Questa lavagna è il router v2. Non è il v3. Il v3 di ARC, se ve lo chiedono dopo, non sta su questo foglio.

Il routed è GPT-6 Luna, 300 su 300. Accuratezza 97,3 per cento. Zero virgola zero zero zero zero tre uno dollari a risposta. p50 zero virgola cinquantacinque secondi.

Sempre Opus 5.5 fa 99,7 per cento, a zero virgola zero zero quattro uno sette sei dollari, p50 due virgola due secondi.

Sempre Sonnet 5.5 fa 100 per cento, a zero virgola zero zero uno sette quattro sei dollari, p50 uno virgola cinque secondi. Sonnet qui è una baseline, non una scelta del router. Il v2 non chiama Sonnet.

Routed meno Opus: meno 2,33 punti. Intervallo meno 4,33, meno 0,67. Il segno è lo stesso sul punto e sull'intervallo. Il buco non è rumore.

Il costo è circa 135 volte più basso. La latenza circa 4 volte più bassa. Sono rapporti tra Opus e Luna, non un altro segno.

La regola è stata scelta su 40 item di dev, poi congelata.

Il caveat sta sulla lavagna. ARC è vicino al soffitto per i modelli forti. Sonnet 300 su 300. Opus 299 su 300.

Tornate alle risposte di prima. Avete detto una tolleranza. Due virgola trentatré punti in meno, con un intervallo che non include lo zero, a un costo molto più basso. Su un esame a crocette, vi sta bene?

Non ve lo chiudo io.

Da qui passiamo a un misto di tipi di richiesta. Non è lo stesso router.

---

## Compiti misti. Plan D, non v1 né v2 né v3. Circa 6 minuti.

[LAVAGNA: passo 5, Drawing 5, Mixed tasks, b5-mixed. Held-out fresco, 1.350 item, una sola lettura.]

Questo è il plan D. Il commit di freeze è 312db42, il 3 novembre 2026. Non è il router a nove dataset.

La regola è Sonnet 5.5 medium, con Opus 5.5 se l'estrazione non è sicura. Il target di qualità sul dev è 0,98 rispetto a sempre Opus. Non è una soglia di confidenza.

Il giudice su ogni risposta è Opus 5.5.

Routed: qualità 74,1 per cento, risposte 6,74 dollari, p50 3,2 secondi.
Sempre Opus: 72,9 per cento, 13,84 dollari, p50 5,1 secondi.
Sempre Sonnet: 72,7 per cento, 4,94 dollari, p50 2,7 secondi.

Routed contro Opus: più 1,26 punti, intervallo meno 0,15, più 2,59, a meno 51 per cento di costo delle risposte, e meno 36 per cento di p50.

L'intervallo sulla qualità include lo zero. Non è una vittoria. Non è nemmeno una perdita esclusa. È un pareggio sulla qualità, a circa metà costo delle risposte.

Contro Sonnet: più 1,4 punti, intervallo 0,00, più 2,89, a più 36 per cento di costo. Il piccolo scarto viene dall'estrazione, più 9,0 punti.

Il giudizio aggiunge circa 10,7 dollari per braccio, sopra il costo delle risposte. 254 item su 1.350 sono andati a Opus.

Stesso metodo. Non la stessa regola di ARC.

---

## Tre altri dataset. Router v3, oro. Circa 7 minuti.

[LAVAGNA: passo 6, Drawing 6, b6-pending. Router v3, fonte oro. Modelli: GPT-6 Luna, Sonnet 5.5, Opus 5.5.]

Qui la regola è il v3. Il lambda è una manopola scelta sul dev e congelata. L'held-out si legge una volta.

Le baseline di ogni riquadro sono i tre modelli da soli. La riga verde è il router.

SQuAD 2.0, 300 item. Luna 67,0. Sonnet 77,0. Opus 88,0.
Il v3, da L50 a L86, manda 295 item a Opus e 5 a Sonnet.
Routed 87,7 per cento, intervallo 83,5–90,9.
Cede 0,3 punti, intervallo 0,0–1,0. Risparmia lo 0,8 per cento del costo.
Su SQuAD il router quasi non si stacca da Opus.

IFEval, 300 item. Luna 85,0. Sonnet 87,7. Opus 94,0.
L50: 90,0 per cento, intervallo 86,1–92,9. Cede 4,0 punti, intervallo 1,0–7,3. Risparmia il 61,4 per cento del costo.
L80: 93,7 per cento, e solo il 3,2 per cento di costo risparmiato.
Su IFEval il risparmio dipende da quanto lambda siete disposti a pagare.

BigCodeBench, 297 item held-out, è un pass rate. Luna 49,2. Sonnet 66,7. Opus 92,9.
L50: 86,9 per cento, intervallo 82,6–90,2. Cede 6,1 punti, intervallo 3,4–9,1. Risparmia il 18,2 per cento.
Da L60 a L86 il pass rate è 92,9, e il costo risparmiato è zero. Siete tornati su Opus.

[LAVAGNA: in basso, il grafico. Punto verde, router v3 L50. Punto nero, sempre Opus 5.5.]

I cinque confronti del grafico, pass rate contro Opus 5.5. SQuAD 87,7 contro 88,0. IFEval 90,0 contro 94,0. BigCodeBench 86,9 contro 92,9. DROP 89,7 contro 89,7. ARC in v3, 97,7 contro 99,7.

ARC in v3 non è la lavagna di prima. Se ve lo chiedono in chiusura, la risposta sta qui, non sul foglio del v2.

Questi tre compiti usano la risposta di riferimento, non il solo giudice. L'audit del giudice, in BENCHMARK.md, segna POOR SQuAD, IFEval e BigCodeBench. Segna POOR anche DROP. Per questo il giudice-only non è il titolo di questa lavagna.

Dove il routing paga dipende dal compito, e da lambda.

---

## Chi giudica il giudice. Circa 5 minuti.

[LAVAGNA: passo 7, Drawing 7b, d7b-judge. Dev di 360 richieste. Non è il router v3.]

Due giudici leggono ogni risposta del dev da 360 item.

GPT-5.6 Sol. Opus 5.5.

Concordano all'86,3 per cento. Kappa 0,69.

Solo sull'out of scope: concordano al 63,4 per cento. Kappa 0,27.
Le risposte out of scope che passano: Sol 49,9 per cento, Opus 13,3 per cento.

Dove i due non sono d'accordo, lì stanno gli errori di routing.

Il costo del giudice entra nel totale. Totale uguale dollari delle risposte più dollari del giudizio.

Sul misto di prima, il giudizio aggiunge circa 10,7 dollari per braccio.

Se i due giudici non sono d'accordo sull'out of scope, il verdetto di chi mettereste in produzione?

Se giudicare costa quasi quanto rispondere, che cosa loggate?

Il router era l'if. La parte difficile è scegliere la regola dai dati senza ingannarvi. Per questo la regola ha tre versioni. Le guardiamo una alla volta.

---

## Le versioni dei modelli. Passo 8. Circa 2 minuti, dentro gli 8 del blocco.

[LAVAGNA: passo 8, Model versions, bm-models]

Dove siamo. Il metodo è fissato. Sulle lavagne di prima i modelli non avevano ancora il nome completo.

Le tre celle dell'held-out a nove dataset, da BENCHMARK.md.

Luna è GPT-6 Luna, effort none.
Sonnet è Sonnet 5.5 medium.
Opus è Opus 5.5 medium.
Tutti su Bedrock, us-east-1.

v1 e v2 possono chiamare solo Luna o Opus. Mai Sonnet.
v3 può chiamare Luna, Sonnet o Opus.

Il 2 novembre 2026, RESULTS.md, abbiamo misurato 26 celle su 360 item di dev. Altri effort, e altri modelli, stanno lì. Non hanno un braccio held-out a nove dataset su queste lavagne. Non misurato.

Questo ha portato al router v1. Una regola congelata, Luna o Opus, da 40 item di dev.

---

## Router v1. Passo 9. Circa 2 minuti.

[LAVAGNA: passo 9, Router v1, bv1-router]

Dove siamo. Una cella scelta a mano, o un mix scelto sugli stessi dati su cui lo misurate, vi può ingannare. RESULTS.md lo dice per i mix del 2 novembre.

16 novembre 2026. Freeze bfa56b9 e b7d1b9b. Held-out nel commit 140c1b7. Fonti: RESULTS-more-datasets.md e la sezione v1 di BENCHMARK.md.

Cosa ha provato. Una regola congelata, non una cella scelta a mano.
40 item di dev per dataset, congelati prima di ogni risposta routed sull'held-out.
Modelli: GPT-6 Luna none, oppure Opus 5.5 medium.
Mai Sonnet.
Opus solo se sul dev ha passato più di un item in più rispetto a Luna.
Held-out una volta, nove dataset.

I numeri del confronto, media sui nove dataset, stanno sulla striscia in basso, e anche al passo 12. Li leggiamo lì, tutti insieme, così il salto si vede.

Questo ha portato al v2. La stessa domanda, con più evidenza sul dev.

---

## Router v2. Passo 10. Circa 2 minuti.

[LAVAGNA: passo 10, Router v2, bv2-router]

Dove siamo. v1 ha lasciato accuratezza sul tavolo, e non ha mai chiamato Sonnet.

16 novembre 2026. Freeze a9d5b8e, prima dell'held-out. Held-out 87c66e6. Fonte: la sezione v2 di BENCHMARK.md.

Cosa è cambiato. 150 item di dev. I 40 del v1, più 110 nuovi. Nessuna sovrapposizione con l'held-out.
Le categorie, criteria v3, le deriva Sonnet 5.5 dai prompt e dall'esito sul dev.
Opus se batte Luna di più di max(1, il 5 per cento della categoria).
Ancora solo GPT-6 Luna o Opus 5.5 medium. Mai Sonnet.
Le risposte held-out routed sono quelle già in cache di sempre Luna o sempre Opus.
Le risposte routed del v1 erano estrazioni nuove, quindi una parte di ogni scarto è rumore.

v2 ha mandato molto di più a Opus. Il risparmio si è ristretto. I punti precisi stanno sulla striscia in basso, e al passo 12.

Questo ha portato al v3. Serviva Sonnet, e una manopola di costo per punto.

---

## Router v3. Passo 11. Circa 2 minuti.

[LAVAGNA: passo 11, Router v3, bv3-router]

Dove siamo. v2 ha usato Opus di più, e ancora non poteva scegliere Sonnet.

16 novembre 2026. Pre-registrazione 05c6181. Freeze 42b2f8f. Held-out ffe39d7. Fonte: la sezione v3 di BENCHMARK.md.

Cosa è cambiato. Nel pool entra Sonnet 5.5 medium.
Le categorie restano quelle del v2. Non si derivano di nuovo.
Lambda tiene il modello più economico, a meno che uno più caro compri punti a non più di lambda.
Lambda si congela solo sul dev, fonte oro, nove dataset insieme.
L'held-out è una sola lettura delle risposte già in cache di Luna, Sonnet e Opus.
L50, L60, L70, L80 e L86 sono obiettivi di costo sul dev, non un punteggio held-out.
Sull'oro, L86 è la stessa policy di L80.

Questo ha portato alla domanda aperta. Quanto dev vi fidate, e quale lambda congelate?

---

## La domanda aperta, con i numeri affiancati. Passo 12. Circa 2 minuti, a chiudere gli 8.

[LAVAGNA: passo 12, Drawing 8, b8-tuning]

I quattro numeri qui sotto sono la stessa held-out. Media non pesata sui nove dataset. Costo delle risposte sommato. Mix Luna, Sonnet, Opus. Sono già su questa lavagna. La stessa striscia, senza il mix, è in basso sulle lavagne 8, 9, 10 e 11.

v1, 40 di dev. 86,3 per cento. 13,20 dollari. Cede 6,8 punti a Opus, e risparmia il 50,2 per cento del costo. Mix 53,5 / 0 / 46,5.

v2, 150 di dev. 91,4 per cento. 22,84 dollari. Cede 1,7 punti, e risparmia il 13,8 per cento. Mix 24,0 / 0 / 76,0.

v3 L50, lambda 1 dollaro. 90,3 per cento. 14,93 dollari. Cede 2,8 punti, e risparmia il 43,7 per cento. Mix 24,5 / 34,0 / 41,5.

v3 L80, lambda 5,01 dollari. 92,5 per cento. 22,91 dollari. Cede 0,6 punti, e risparmia il 13,5 per cento. Mix 11,3 / 20,2 / 68,5.

In tre frasi. v1 ha chiesto se Opus era meglio sul dev, con 40 item, e ha risparmiato molto. v2 ha rifatto la domanda con più evidenza, ha mandato la maggior parte a Opus, e il risparmio si è ridotto. v3 aggiunge Sonnet e sostituisce il margine con lambda. Il più economico, a meno che un modello più caro compri punti a non più di lambda. La persona sceglie lambda sul dev. Poi si congela. Poi l'held-out, una volta.

La latenza mediana risparmiata contro Opus, in percentuale, è sulla striscia delle lavagne di versione. v1 più 42,8 per cento. v2 più 17,7 per cento. Oro L50 più 38,5 per cento. Oro L80 uguale L86 più 16,4 per cento. Non è un p50 in secondi del pool. Quel p50 in secondi, sul pool, non è in tabella: [DA VERIFICARE] se vi serve in secondi.

Cosa ha funzionato, con la data sulla lavagna. Il 2 novembre 2026, scegliere fuori dal fold. Il 31 ottobre 2026, freeze più hash. Lo stesso giorno, un solo prompt generico.

Cosa ha fatto male, senza mescolare le date. Il 31 ottobre, il pavimento al 90 per cento: nessuno ci è arrivato. Il 2 novembre, il mix precedente ha perso da 1,9 a 2,9 punti fuori dal fold. Non è il buco del v3. Il v3, sul fonte oro, in cross-validation sta da 1,329 a 2,316 punti sotto l'in-sample. Il 2 novembre, il giudice cambia la scelta. Su ARC v2, i concetti: 16 su 16 nel dev, 8 miss sull'held-out.

La domanda aperta resta. Quanto dev, prima di fidarvi di una regola? Si ritaratura quando cambia un modello, un prezzo, o il traffico.

Se doveste congelare un punto stasera, L50 o L80? Ripensate a IFEval e a BigCodeBench.

---

## Il dataset unificato, e il momento live. Circa 3 minuti, presi dal margine del blocco 6 e del blocco 8 se serve.

Il file non è su questo branch. Sta nella PR 19, branch data/mixed-unified, manifest demo/data/mixed_unified/manifest.json.

Undici fonti. 759 dev. 4347 held-out. Quattro item di BigCodeBench tolti perché il test d'oro ha bisogno della rete. Uno è dev, dbcb-hard-0018. Tre sono held-out, hobcb-hard-0010, hobcb-hard-0052, hobcb-hard-0094.

Le undici fonti nel manifest: mixed_v1, ARC, SQuAD, IFEval, BigCodeBench, MMLU-Pro, BBH, DROP, CLINC150, Banking77, HotpotQA.
mixed_v1 è 360 dev e 1350 held-out. BigCodeBench è 39 dev e 297 held-out. Le altre nove, tra ARC e HotpotQA, sono 40 dev e 300 held-out ciascuna.

Non è un risultato di routing. È l'insieme su cui un demo può camminare senza mischiare gli split.

Il demo v3 a costo zero, dalla PR 22, commit f0ded20:

```bash
cd demo && python3 cli.py run --no-color
```

L'intestazione è router=v3 source=gold mode=REPLAY cost_usd=0. Ripete l'oro L50 e L80. Con --router v2 resta il v2.

Quello che su main c'è, in demo/DEMO.md, è un altro router. Non chiamatelo v3.

```bash
cd demo
uv run python cli.py run --config headline --rule opus --speed 1.5
```

È il plan D. Sonnet 5.5 medium a 0,98. Replay, zero dollari. Se il demo di stasera deve essere il v3, questo comando non basta.

---

## Bonus. Si decide una volta, si continua a decidere, si resta su. Circa 4 minuti.

[LAVAGNA: passo 13, Bonus, b9-cascade. Un disegno. Nessun risultato.]

Tre modi di cambiare modello. Nessuno di questi ha una misura su questa lavagna.

Decidere una volta. Il router. Prima della chiamata, da una qualità già misurata. Una cella.

Continuare a decidere. Una cascata, come nelle cascate degli agenti di codice. Prima il piccolo. Un controllo indipendente. Se va bene, la risposta esce. Se no, si sale, dal medio al grande. Si sale solo. Il passaggio porta con sé il lavoro già fatto.

Restare su. Un fallback di gateway. Primario, poi backup, se c'è un errore o un timeout. È disponibilità, non qualità.

Ogni cambio deve passare da una eval. La domanda aperta è sulla lavagna. Quando controllare costa meno di quello che fa risparmiare?

Se nel vostro stack cascate già, o fate failover, quello switch è stato misurato come un modello?

---

## Chiusura. Circa 3 minuti.

[LAVAGNA: passo 14, Drawing 10, b10-close]

Un router è un if.

Sapere quale ramo è abbastanza buono, dentro la tolleranza che avete scelto, è un problema di eval.

Cinque righe.

Sempre il modello migliore è un'abitudine da piano fisso, non una decisione.

Misurate qualità, costo e latenza sui vostri compiti.

Si tara sul dev, si congela, si testa una volta sull'held-out.

Il router mette il tradeoff davanti a voi. Una persona sceglie il punto.

Router, cascata, fallback. Ogni cambio passa da una eval.

Lunedì. Accendete il log delle invocazioni. Campionate un tipo di richiesta. Etichettatelo. Validate un giudice.

Le foto, adesso.

Poi le domande.

---

## Domande. Circa 7 minuti.

Se chiedono una garanzia che il routing non perda accuratezza, tornate al titolo. Dipende dalla tolleranza, e dal compito.

Se chiedono di ARC più vicino a Opus, non è la lavagna 4. È il v3, sul grafico della lavagna 6. 97,7 contro 99,7. In BENCHMARK.md, contro Opus, l'oro di ARC a ogni lambda congelato cede 2,0 punti, intervallo più 0,3, più 4,0, e risparmia il 95,3 per cento del costo. Il pass rate è 97,7 per cento, intervallo 95,3–98,9. Non spostatelo sulla lavagna del v2.

Se chiedono la spesa, non inventate un totale a voce. Il ledger non si aggiorna in questo talk.

Se chiedono i numeri affiancati di v1, v2 e v3, la striscia è in basso sulle lavagne 8, 9, 10 e 11, e i numeri del pool sono anche al passo 12, e in BENCHMARK.md.
