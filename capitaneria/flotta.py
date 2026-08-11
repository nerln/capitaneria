"""Il porto: quali strumenti esistono, quali girano, e chi apre e chiude cosa.

Nove strumenti sono nati in nove sessioni diverse nel giro di due settimane, e
nessuno di loro sa degli altri. Presi uno per uno sembrano nove utilita'. Messi
in fila non lo sono: **sono i pezzi di un porto, e le navi sono gli agenti.**

    quello che entra      vedetta   internet, senza che l'internet dia ordini
                          dogana    le skill di sconosciuti, prima che entrino
    quello che si tiene   paratia   i file che un agente non puo' leggere
                          varo      cosa un agente puo' scrivere fuori
    quello che si spende  rada      la memoria: chi passa e chi aspetta
                          faro      i processi: cosa gira per conto tuo
    quello che si dice    boa       la lavagna fra sessioni
                          plancia   il registro del lavoro, che sopravvive
    quello che si sposta  agent-switch   una conversazione da Claude a Codex

Nessuno dei nove e' un assistente. Sono tutti **piano di controllo**: contano,
limitano, mostrano. Il lavoro lo fanno gli agenti, e nessuno di questi strumenti
prova a farlo al posto loro.

Questo file e' l'unico posto in cui la flotta e' scritta. capitaneria non
installa niente, non tiene un demone e non copia lo stato di nessuno: chiede a
ognuno come sta, con il comando che quello strumento gia' espone.
"""

import os
import shutil
import subprocess

CASA = os.path.expanduser("~")
DEV = os.path.join(CASA, "dev")
LOCALE = os.path.join(CASA, ".local", "bin")


def _dove(nome, repo=None):
    """Il comando eseguibile di uno strumento, o None se non e' raggiungibile.

    **Raggiungibile vuol dire nel PATH**, non in una cartella scelta da me. La
    prima versione guardava solo ~/.local/bin e dichiarava irraggiungibile
    `vedetta`, che e' installata da pip dentro miniforge e si digita benissimo.
    Un inventario che sbaglia cosi' e' peggio di nessun inventario: manda a
    reinstallare una cosa che c'e' gia'.

    Dopo il PATH si guarda dentro il repo, perche' uno strumento che gira solo
    da li' funziona ma non e' un comando, ed e' una differenza che vale la pena
    vedere.
    """
    p = shutil.which(nome)
    if p:
        return p, "nel PATH"
    if repo:
        for candidato in (f"~/dev/{repo}/bin/{nome}", f"~/dev/{repo}/{nome}.py"):
            c = os.path.expanduser(candidato)
            if os.access(c, os.X_OK) or os.path.exists(c):
                return c, "solo nel repo"
    return None, "non raggiungibile"


# (chiave, riga che dice a cosa serve, repo, comando, come si chiede lo stato,
#  ha una faccia grafica)
FLOTTA = [
    ("vedetta", "internet per gli agenti, senza dargli modo di ricevere ordini",
     "vedetta", "vedetta", None, False),
    ("dogana", "cosa entra nell'agente: le skill di sconosciuti, prima che entrino",
     "dogana", "dogana", None, False),
    ("paratia", "i file che un agente non puo' leggere, e non perche' glielo si chiede",
     "paratia", "paratia", None, False),
    ("varo", "cosa un agente puo' scrivere fuori: l'auditor tenuto in sola lettura",
     "varo", None, None, False),
    ("rada", "la memoria: quale lavoro pesante passa e quale aspetta",
     "rada", "rada", "status", False),
    ("faro", "i processi: tutto quello che gira in background, in sei strati",
     "faro", "faro", "status", True),
    ("boa", "la lavagna fra sessioni: quello che gli agenti si dicono di proposito",
     "boa", "boa", "lavagna", False),
    ("plancia", "il registro del lavoro con l'IA, che sopravvive alle sessioni",
     "plancia", "plancia", "projects", True),
    ("agent-switch", "sposta una conversazione fra Claude e Codex senza riassumerla",
     "claude-codex-bridge", "agent-switch", None, False),
]


def _repo_pulito(repo):
    """(commit corto, quanti file modificati) o None se non e' un repo."""
    d = os.path.join(DEV, repo)
    if not os.path.isdir(os.path.join(d, ".git")):
        return None
    def git(*a):
        try:
            return subprocess.run(["git", "-C", d, *a], capture_output=True,
                                  text=True, timeout=10).stdout.strip()
        except Exception:
            return ""
    return git("rev-parse", "--short", "HEAD"), len([x for x in git("status", "--porcelain").splitlines() if x])


def _gira(chiave, procs_testo):
    """Se lo strumento ha qualcosa di suo in esecuzione adesso.

    Non si chiede allo strumento, si guarda la tavola dei processi: uno
    strumento che dovesse mentire sul proprio stato sarebbe l'unico posto da cui
    non si vuole prendere quel dato.
    """
    marche = {
        "plancia": ("plancia serve", "plancia-mcp"),
        "faro": ("faro gui",),
        "boa": ("boa hook",),
        "rada": ("rada run",),
    }.get(chiave)
    if not marche:
        return 0
    return sum(procs_testo.count(m) for m in marche)


def stato():
    """Una riga per strumento, con quello che si puo' sapere senza demoni."""
    try:
        procs = subprocess.run(["ps", "-axo", "command="], capture_output=True,
                               text=True, timeout=10).stdout
    except Exception:
        procs = ""
    righe = []
    for chiave, cosa, repo, comando, verbo, gui in FLOTTA:
        percorso, dove = (_dove(comando, repo)
                          if comando else (None, "e' un plugin, non un comando"))
        git = _repo_pulito(repo)
        righe.append({
            "nome": chiave,
            "cosa": cosa,
            "repo": repo,
            "comando": percorso,
            "dove": dove,
            "commit": git[0] if git else None,
            "sporchi": git[1] if git else 0,
            "gira": _gira(chiave, procs),
            "gui": gui,
            "verbo": verbo,
        })
    return righe
