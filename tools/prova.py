#!/usr/bin/env python3
"""I test di capitaneria. Si lanciano con `python3 tools/prova.py`.

Tutto gira dentro una casa finta e un PATH finto: gli strumenti che capitaneria
vede qui sono script di due righe in una cartella temporanea, e cosi' sono anche
il `ps` e il `git` che le rispondono. Un test che guardasse la macchina vera
passerebbe o fallirebbe a seconda di cosa hai aperto adesso, e capitaneria e'
proprio il programma che non deve dipendere da quello.

Niente qui apre o chiude niente. Di `apri` e `chiudi` si prova la decisione, mai
l'esecuzione: ogni strumento finto lascia scritto su una spia quando viene
eseguito, e l'ultimo test controlla che la spia sia rimasta vuota.
"""
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="capitaneria-test-")
CASA = os.path.join(TMP, "casa")
BIN = os.path.join(TMP, "bin")
SPIA = os.path.join(TMP, "spia")

# La cartella del difetto: esiste, e resta vuota per tutto il file. E' il punto.
os.makedirs(os.path.join(CASA, ".local", "bin"))
os.makedirs(BIN)

# Prima dell'import, perche' flotta si calcola CASA e DEV una volta sola.
os.environ["HOME"] = CASA
os.environ["PATH"] = BIN
os.environ["CAPITANERIA_SPIA"] = SPIA
os.environ["PYTHONIOENCODING"] = "utf-8"

from capitaneria import flotta  # noqa: E402

# Il comando sta in bin/ e non ha estensione: si carica per percorso, con un nome
# suo, perche' `capitaneria` e' gia' il pacchetto.
COMANDO = os.path.join(ROOT, "bin", "capitaneria")
_spec = importlib.util.spec_from_loader(
    "capitaneria_comando",
    importlib.machinery.SourceFileLoader("capitaneria_comando", COMANDO))
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'ok  ' if cond else 'FAIL'} {name}" + (f"   {detail}" if detail and not cond else ""))


def section(t):
    print(f"\n{t}")


def script(nome, corpo):
    """Un eseguibile finto nel PATH finto. Solo builtin di sh: fuori da BIN non c'e' niente."""
    p = os.path.join(BIN, nome)
    with open(p, "w") as f:
        f.write("#!/bin/sh\n" + corpo)
    os.chmod(p, 0o755)
    return p


def comando(*argv):
    return subprocess.run([sys.executable, COMANDO, *argv],
                          capture_output=True, text=True, env=dict(os.environ))


# La tavola dei processi che vedra' capitaneria: una sola cosa sua in esecuzione.
PROCESSI = [
    "/usr/bin/python3 /Users/tale/.local/bin/plancia serve --port 7773",
    "node /qualche/altra/cosa/index.js",
    "/bin/zsh -l",
]
script("ps", "".join(f'echo "{r}"\n' for r in PROCESSI))
script("git", 'case "$*" in\n'
              '  *rev-parse*) echo abc1234 ;;\n'
              '  *status*) echo " M uno.txt" ; echo "?? due.txt" ;;\n'
              'esac\nexit 0\n')

# Gli strumenti finti non fanno niente e lasciano detto che qualcuno li ha eseguiti.
SPIONE = 'echo "$(basename "$0") $*" >> "$CAPITANERIA_SPIA"\nexit 0\n'
RAGGIUNGIBILI = ("plancia", "faro", "vedetta")
for nome in RAGGIUNGIBILI:
    script(nome, SPIONE)

# Due repo dei nove esistono, gli altri no: cosi' si vede la differenza fra
# "non ho trovato il repo" e "il repo e' pulito".
CON_REPO = ("faro", "plancia")
for nome in CON_REPO:
    os.makedirs(os.path.join(CASA, "dev", nome, ".git"))


# ------------------------------------ 1. il difetto che c'e' gia' stato, il 11/08/2026

section("1. raggiungibile vuol dire nel PATH, non in una cartella scelta da capitaneria")

# Il primo giro di capitaneria dichiaro' `vedetta` non raggiungibile. Vedetta e'
# installata da pip dentro miniforge e si digita benissimo: era capitaneria che
# guardava solo ~/.local/bin. Qui lo strumento sta nel PATH e quella cartella e'
# vuota, quindi se il difetto torna questo e' il primo test a cadere.
script("strumento-solo-nel-path", SPIONE)
percorso, dove = flotta._dove("strumento-solo-nel-path", "un-repo-che-non-esiste")
check("uno strumento nel PATH ma non in ~/.local/bin risulta raggiungibile",
      dove == "nel PATH", dove)
check("e il percorso riportato e' quello del PATH",
      percorso == os.path.join(BIN, "strumento-solo-nel-path"), str(percorso))
check("la cartella che aveva causato il difetto e' rimasta vuota davvero",
      os.listdir(os.path.join(CASA, ".local", "bin")) == [],
      str(os.listdir(os.path.join(CASA, ".local", "bin"))))

percorso, dove = flotta._dove("strumento-che-non-esiste-da-nessuna-parte", "nemmeno-il-repo")
check("uno strumento che non c'e' da nessuna parte risulta non raggiungibile",
      (percorso, dove) == (None, "non raggiungibile"), f"{percorso} {dove}")

# Chi gira solo dal repo funziona ma non e' un comando, ed e' una differenza che
# capitaneria dice invece di appiattire.
os.makedirs(os.path.join(CASA, "dev", "repo-finto", "bin"))
nel_repo = os.path.join(CASA, "dev", "repo-finto", "bin", "attrezzo-del-repo")
with open(nel_repo, "w") as f:
    f.write("#!/bin/sh\nexit 0\n")
os.chmod(nel_repo, 0o755)
percorso, dove = flotta._dove("attrezzo-del-repo", "repo-finto")
check("uno strumento che gira solo dal repo si vede, e si vede che e' diverso",
      (percorso, dove) == (nel_repo, "solo nel repo"), f"{percorso} {dove}")

script("attrezzo-del-repo", SPIONE)
percorso, dove = flotta._dove("attrezzo-del-repo", "repo-finto")
check("se sta in tutti e due vince il PATH, che e' quello che digiti",
      (percorso, dove) == (os.path.join(BIN, "attrezzo-del-repo"), "nel PATH"),
      f"{percorso} {dove}")


# ------------------------------------------- 2. lo stato di esecuzione, e da dove viene

section("2. chi gira si guarda nella tavola dei processi, non lo si chiede allo strumento")

tavola = "\n".join(PROCESSI) + "\n"
check("un processo che combacia risulta in esecuzione",
      flotta._gira("plancia", tavola) == 1, str(flotta._gira("plancia", tavola)))
check("uno strumento raggiungibile ma fermo non risulta in esecuzione",
      flotta._gira("faro", tavola) == 0, str(flotta._gira("faro", tavola)))
check("con la tavola vuota non gira nessuno",
      all(flotta._gira(v[0], "") == 0 for v in flotta.FLOTTA))
check("non basta il nome: serve la marca del processo che quello strumento lascia",
      flotta._gira("plancia", "plancia projects\nplancia json\n") == 0,
      str(flotta._gira("plancia", "plancia projects\n")))
check("le due marche di plancia valgono l'una quanto l'altra",
      flotta._gira("plancia", "python -m plancia-mcp\n") == 1)
check("la gui di faro si riconosce",
      flotta._gira("faro", "/usr/bin/python3 /Users/tale/.local/bin/faro gui\n") == 1)
check("uno strumento senza niente di persistente non risulta mai in esecuzione",
      flotta._gira("vedetta", "vedetta cerca qualcosa\nvedetta serve\n") == 0)


# --------------------------------------------------- 3. la riga che il comando poi legge

section("3. una riga per strumento, e dentro c'e' tutto quello che il comando legge")

righe = flotta.stato()
per_nome = {r["nome"]: r for r in righe}
check("una riga per strumento, nell'ordine del manifesto",
      [r["nome"] for r in righe] == [v[0] for v in flotta.FLOTTA],
      str([r["nome"] for r in righe]))

# Il manifesto sta in flotta.py e chi lo stampa sta nel comando: sono due file, e
# se uno dei due comincia a leggere un campo che l'altro non scrive piu' non se ne
# accorge nessuno finche' non salta in faccia a chi lancia il comando.
sorgente = open(cli.__file__).read()
lette = set(re.findall(r"""r\[["'](\w+)["']\]""", sorgente))
check("il comando legge davvero i campi che contano",
      {"nome", "cosa", "dove", "gira", "sporchi", "commit", "gui"} <= lette,
      str(sorted(lette)))
mancanti = sorted({k for k in lette for r in righe if k not in r})
check("e ogni campo che il comando legge esiste in ogni riga", not mancanti, str(mancanti))

# Il comando decide cosa stampare confrontando `dove` con due frasi scritte a mano
# in un altro file. Se una cambia da una parte sola, gli strumenti che mancano
# smettono di essere segnalati e la riga resta li' come se fosse tutto a posto.
prodotte = {r["dove"] for r in righe}
for frase in ("non raggiungibile", "e' un plugin, non un comando"):
    check(f"il comando confronta con una frase che flotta produce davvero: {frase}",
          frase in sorgente and frase in prodotte, str(sorted(prodotte)))

check("in esecuzione risulta solo chi sta nella tavola dei processi",
      [r["nome"] for r in righe if r["gira"]] == ["plancia"],
      str([r["nome"] for r in righe if r["gira"]]))
check("faro e' raggiungibile e fermo, e le due cose non si confondono",
      per_nome["faro"]["dove"] == "nel PATH" and per_nome["faro"]["gira"] == 0,
      f"{per_nome['faro']['dove']} {per_nome['faro']['gira']}")
check("chi non e' nel PATH e non e' nel repo risulta non raggiungibile",
      per_nome["boa"]["dove"] == "non raggiungibile", per_nome["boa"]["dove"])
check("chi non e' un comando non viene contato fra quelli che mancano",
      per_nome["varo"]["dove"] == "e' un plugin, non un comando",
      per_nome["varo"]["dove"])
check("di un repo che c'e' si leggono commit e lavoro non committato",
      per_nome["faro"]["commit"] == "abc1234" and per_nome["faro"]["sporchi"] == 2,
      f"{per_nome['faro']['commit']} {per_nome['faro']['sporchi']}")
check("di un repo che non c'e' non si inventa un commit",
      per_nome["boa"]["commit"] is None and per_nome["boa"]["sporchi"] == 0,
      f"{per_nome['boa']['commit']} {per_nome['boa']['sporchi']}")
check("fare l'inventario non esegue nessuno degli strumenti inventariati",
      not os.path.exists(SPIA),
      open(SPIA).read()[:200] if os.path.exists(SPIA) else "")


# ------------------------------------------------ 4. il manifesto e le tabelle d'accordo

section("4. il manifesto, e le due tabelle che devono restare d'accordo fra loro")

check("il manifesto ha i nove strumenti di cui parla il file",
      len(flotta.FLOTTA) == 9, str(len(flotta.FLOTTA)))
check("ogni voce ha i sei campi che stato() spacchetta",
      all(len(v) == 6 for v in flotta.FLOTTA),
      str([v[0] for v in flotta.FLOTTA if len(v) != 6]))
check("nessuno strumento compare due volte",
      len({v[0] for v in flotta.FLOTTA}) == len(flotta.FLOTTA))
check("ogni strumento dice a cosa serve, che e' l'unica riga che leggera' un umano",
      all(isinstance(v[1], str) and v[1].strip() for v in flotta.FLOTTA))
check("ogni strumento dichiara il repo in cui sta",
      all(isinstance(v[2], str) and v[2].strip() for v in flotta.FLOTTA))
check("comando e verbo o sono stringhe o non ci sono",
      all(v[3] is None or (isinstance(v[3], str) and v[3].strip()) for v in flotta.FLOTTA)
      and all(v[4] is None or (isinstance(v[4], str) and v[4].strip()) for v in flotta.FLOTTA))
check("avere una faccia grafica e' un si' o un no, non un forse",
      all(isinstance(v[5], bool) for v in flotta.FLOTTA))
check("il file racconta gli stessi strumenti che poi elenca",
      all(v[0] in flotta.__doc__ for v in flotta.FLOTTA),
      str([v[0] for v in flotta.FLOTTA if v[0] not in flotta.__doc__]))

# APRIBILI sta nel comando, la colonna gui sta nel manifesto. Sono la stessa cosa
# detta in due file: se si separano, capitaneria promette una finestra che non sa
# aprire, o sa aprirne una che non dichiara.
con_faccia = {v[0] for v in flotta.FLOTTA if v[5]}
check("si apre tutto e solo quello che il manifesto dichiara con una faccia",
      set(cli.APRIBILI) == con_faccia, f"{sorted(cli.APRIBILI)} contro {sorted(con_faccia)}")
check("ogni ricetta dice come si apre",
      all(r.get("apri") for r in cli.APRIBILI.values()))
check("ogni ricetta dice cosa fa, perche' e' l'unica parte che fa qualcosa",
      all(r.get("nota") for r in cli.APRIBILI.values()))


# ------------------------------------------------- 5. i due formati per un altro programma

section("5. json e menubar sono contratti verso fuori, non stampe libere")

p = comando("json")
check("json esce bene", p.returncode == 0, p.stderr[:300])
try:
    dati = json.loads(p.stdout)
except ValueError:
    dati = None
check("json stampa json e basta", isinstance(dati, list), repr(p.stdout[:200]))
check("json ha una voce per strumento",
      dati is not None and len(dati) == len(flotta.FLOTTA), str(dati and len(dati)))
check("le chiavi del json sono quelle della riga, senza scorciatoie",
      dati is not None and set(dati[0]) == set(righe[0]),
      str(dati and sorted(dati[0])))
check("json non ci mette dentro i colori del terminale", "\x1b" not in p.stdout)

p = comando("menubar")
linee = p.stdout.splitlines()
su = sum(1 for r in righe if r["gira"])
guasti = sum(1 for r in righe if r["dove"] == "non raggiungibile")
check("menubar esce bene", p.returncode == 0, p.stderr[:300])
check("la prima riga e' il titolo della barra, ed e' una riga sola",
      len(linee) > 2 and linee[0].strip() and linee[0] != "---", repr(linee[:1]))
check("subito dopo il titolo c'e' il separatore che SwiftBar e xbar si aspettano",
      len(linee) > 1 and linee[1] == "---", repr(linee[1:2]))
check("nel titolo c'e' quanti ne girano", linee and linee[0].startswith(f"⚓︎ {su}"),
      repr(linee[0] if linee else ""))
check("e quanti non si raggiungono", linee and f"⚠︎{guasti}" in linee[0],
      repr(linee[0] if linee else ""))
check("il conto nel titolo non e' zero contro zero, se no non prova niente",
      su == 1 and guasti > 0, f"{su} {guasti}")
check("sotto il separatore c'e' una voce per ogni strumento",
      all(any(r["nome"] in riga for riga in linee[2:]) for r in righe),
      str([r["nome"] for r in righe if not any(r["nome"] in x for x in linee[2:])]))

p = comando("--version")
check("--version dice la versione del pacchetto",
      p.stdout.strip() == f"capitaneria {cli.__version__}", repr(p.stdout[:120]))

p = comando()
check("senza verbo si vede il porto invece di un errore",
      p.returncode == 0 and "capitaneria" in p.stdout, p.stdout[:200] + p.stderr[:200])
check("e ci sono dentro tutti gli strumenti",
      all(r["nome"] in p.stdout for r in righe),
      str([r["nome"] for r in righe if r["nome"] not in p.stdout]))
check("chi manca viene detto in fondo, con il nome",
      all(r["nome"] in p.stdout.rsplit("non raggiungibili dal PATH", 1)[-1]
          for r in righe if r["dove"] == "non raggiungibile"),
      p.stdout[-300:])


# ----------------------------------------------- 6. apri e chiudi: la decisione, non il gesto

section("6. apri e chiudi: si prova la decisione, mai l'esecuzione")

p = comando("apri", "vedetta")
check("aprire uno che non ha una faccia non esegue niente, e lo dice",
      p.returncode == 1 and "non ha una faccia" in p.stdout, p.stdout[:200])
check("e dice quali ce l'hanno, invece di lasciarti indovinare",
      all(n in p.stdout for n in cli.APRIBILI), p.stdout[:200])

p = comando("apri", "uno-strumento-che-non-esiste")
check("aprire un nome inventato esce diverso da zero", p.returncode == 1, p.stdout[:200])

p = comando("chiudi", "vedetta")
check("chiudere uno che non tiene su niente esce a zero e lo dice",
      p.returncode == 0 and "non si chiude da qui" in p.stdout, p.stdout[:200])

# faro e' l'unico strumento apribile il cui `chiudi` non fa partire un comando,
# per scelta sua: si puo' eseguire davvero senza fermare niente a nessuno.
p = comando("chiudi", "faro")
check("chiudere faro non fa partire niente, perche' muore col terminale",
      p.returncode == 0 and "primo piano" in p.stdout, p.stdout[:200])

# Di plancia si legge la ricetta e basta: eseguirla fermerebbe il LaunchAgent di
# chi sta lanciando i test.
ricetta = cli.APRIBILI["plancia"]
check("la ricetta per chiudere plancia sfila il LaunchAgent, non ammazza un processo",
      ricetta["chiudi"][:2] == ["launchctl", "bootout"], str(ricetta["chiudi"]))
check("e punta al servizio di chi sta usando la macchina, non a un uid scritto a mano",
      ricetta["chiudi"][2] == f"gui/{os.getuid()}/com.plancia.server",
      str(ricetta["chiudi"]))
check("le ricette sono liste di argomenti, che non passano da nessuna shell",
      all(isinstance(c, list) and all(isinstance(x, str) for x in c)
          for r in cli.APRIBILI.values() for c in (r["apri"], r["chiudi"]) if c))

check("nessun test di questo file ha eseguito uno strumento", not os.path.exists(SPIA),
      open(SPIA).read()[:300] if os.path.exists(SPIA) else "")


# -------------------------------------------------------------------------- riassunto

print(f"\n{len(PASS)} passati, {len(FAIL)} falliti")
if FAIL:
    for f in FAIL:
        print(f"  fallito: {f}")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if FAIL else 0)
