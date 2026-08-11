# capitaneria

**Gli agenti sono le navi. Tu sei il porto.**

La pagina della suite: **[nerln.github.io/porto](https://nerln.github.io/porto/)**

Nove strumenti, nati in nove sessioni diverse nel giro di due settimane, e nessuno di
loro sapeva degli altri. Presi uno per uno sembrano nove utilità. Messi in fila non lo
sono.

```
capitaneria
```

## Cosa sono davvero

Ogni volta che più agenti lavorano sulla stessa macchina, c'è una risorsa che nessuno
sta contando. Ognuno di questi strumenti è nato la volta in cui una di quelle risorse è
finita.

| | | |
|---|---|---|
| **quello che entra** | `vedetta` | internet per gli agenti, senza dargli modo di ricevere ordini |
| | `dogana` | le skill di sconosciuti, prima che entrino |
| **quello che si tiene** | `paratia` | i file che un agente non può leggere, e non perché glielo si chiede |
| | `varo` | cosa un agente può scrivere fuori: l'auditor tenuto in sola lettura dall'harness |
| **quello che si spende** | `rada` | la memoria: quale lavoro pesante passa e quale aspetta |
| | `faro` | i processi: tutto quello che gira in background, in sei strati |
| **quello che si dice** | `boa` | la lavagna fra sessioni, su cui scrivono i modelli di proposito |
| | `plancia` | il registro del lavoro con l'IA, che sopravvive alle sessioni |
| **quello che si sposta** | `agent-switch` | una conversazione da Claude a Codex, senza riassumerla |

Nessuno dei nove è un assistente. **Sono tutti piano di controllo**: contano, limitano,
mostrano. Il lavoro lo fanno gli agenti, e nessuno di questi strumenti prova a farlo al
posto loro.

Questa è la differenza con quasi tutto quello che si trova in giro, che aggiunge un
agente in più. Qui non si aggiunge una nave: si costruisce il porto in cui le navi che
hai già smettono di speronarsi.

## Cosa fa capitaneria

Una riga per strumento: se è raggiungibile dal PATH, se ha qualcosa in esecuzione
adesso, a che commit sta, e se ha lavoro non committato.

```bash
capitaneria              # chi c'è, chi gira, chi è sporco
capitaneria apri faro    # apre la faccia di chi ce l'ha
capitaneria chiudi plancia
capitaneria json         # per un altro programma
capitaneria menubar      # la riga per SwiftBar o xbar
```

Non installa niente, non tiene un demone, e non copia lo stato di nessuno. Chiede, e
mostra. Lo stato di esecuzione non lo chiede allo strumento ma alla tavola dei processi:
uno strumento che dovesse sbagliarsi sul proprio stato è l'unico posto da cui non vuoi
prendere quel dato.

## Nella barra dei menu

`capitaneria menubar` stampa quello che SwiftBar e xbar si aspettano di leggere. Un
collegamento nella loro cartella dei plugin e il porto sta nella barra:

```bash
ln -s ~/.local/bin/capitaneria ~/Library/Application\ Support/SwiftBar/capitaneria.30s.sh
```

Se SwiftBar non ce l'hai, quel comando stampa testo e non hai perso niente: non installo
niente al posto tuo.

## Il primo giro ha trovato un difetto suo

Alla prima esecuzione capitaneria dichiarava `vedetta` **non raggiungibile**. Vedetta è
installata da pip dentro miniforge e si digita benissimo: era capitaneria che guardava
solo `~/.local/bin`, cioè una cartella scelta da lei invece del PATH.

Un inventario che sbaglia così è peggio di nessun inventario, perché manda a
reinstallare una cosa che c'è già. Adesso raggiungibile vuol dire quello che vuol dire
per te: `shutil.which`.
