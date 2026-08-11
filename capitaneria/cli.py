"""capitaneria: l'ufficio da cui si vede tutto il porto.

  capitaneria              chi c'e', chi gira, chi e' sporco
  capitaneria apri <nome>  apre quello che ha una faccia (faro, plancia)
  capitaneria chiudi <nome>  lo ferma
  capitaneria json         tutto, per un altro programma
  capitaneria menubar      la riga per SwiftBar o xbar

Nove strumenti, nati in nove sessioni diverse che non si conoscevano. Non sono
nove utilita': sono i pezzi di un porto, e le navi sono gli agenti.

capitaneria non installa niente, non tiene un demone, e non copia lo stato di
nessuno. Chiede, e mostra.
"""

import argparse
import os
import subprocess
import sys

from capitaneria import flotta

__version__ = "0.1.0"

# Come si apre e come si chiude quello che ha una faccia. Sta qui e non nel
# manifesto perche' e' l'unica parte che *fa* qualcosa, e va tenuta in un posto
# solo dove si possa leggerla tutta in dieci righe.
APRIBILI = {
    "faro": {"apri": ["faro", "gui"],
             "chiudi": None,
             "nota": "gira in primo piano e muore con il terminale, per scelta sua"},
    "plancia": {"apri": ["plancia", "open"],
                "chiudi": ["launchctl", "bootout", f"gui/{os.getuid()}/com.plancia.server"],
                "nota": "la dashboard e' servita da un LaunchAgent, sulla 7773"},
}


def _tty():
    return sys.stdout.isatty() and os.environ.get("TERM") not in (None, "dumb")


def _c(testo, codice):
    return f"\033[{codice}m{testo}\033[0m" if _tty() else testo


def cmd_stato(args):
    righe = flotta.stato()
    su = sum(1 for r in righe if r["gira"])
    manca = [r["nome"] for r in righe if r["dove"] == "non raggiungibile"]
    sporchi = [r["nome"] for r in righe if r["sporchi"]]

    print(_c("capitaneria", "1") + f"   {len(righe)} strumenti   "
          f"{su} con qualcosa in esecuzione   "
          f"{len(manca)} non raggiungibili   {len(sporchi)} con lavoro non committato")
    print()
    for r in righe:
        if r["gira"]:
            segno, stato = _c("*", "32"), f"{r['gira']} in esecuzione"
        elif r["dove"] == "non raggiungibile":
            segno, stato = _c("!", "33"), "non raggiungibile"
        elif r["dove"] == "e' un plugin, non un comando":
            segno, stato = _c("-", "2"), "plugin"
        else:
            segno, stato = _c("-", "2"), "pronto"
        marca = "  [gui]" if r["gui"] else ""
        sporco = _c(f"  {r['sporchi']} non committati", "33") if r["sporchi"] else ""
        print(f"  {segno} {r['nome']:<14}{stato:<18}{r['commit'] or '':<9}{marca}{sporco}")
        print(f"      {_c(r['cosa'], '2')}")
    if manca:
        print()
        print(_c(f"  non raggiungibili dal PATH: {', '.join(manca)}", "33"))
        print("  " + _c("un collegamento in ~/.local/bin li rende comandi come gli altri", "2"))
    return 0


def cmd_apri(args):
    nome = args.nome
    ricetta = APRIBILI.get(nome)
    if not ricetta:
        apribili = ", ".join(sorted(APRIBILI))
        print(f"{nome} non ha una faccia da aprire. Quelli che ce l'hanno: {apribili}.")
        return 1
    print(f"apro {nome}: {' '.join(ricetta['apri'])}")
    print(f"  {ricetta['nota']}")
    try:
        return subprocess.call(ricetta["apri"])
    except FileNotFoundError:
        print(f"  {ricetta['apri'][0]} non e' nel PATH.")
        return 1


def cmd_chiudi(args):
    nome = args.nome
    ricetta = APRIBILI.get(nome) or {}
    cmd = ricetta.get("chiudi")
    if not cmd:
        print(f"{nome} non si chiude da qui: "
              + (ricetta.get("nota") or "non ha niente di persistente da fermare."))
        return 0
    print(f"chiudo {nome}: {' '.join(cmd)}")
    return subprocess.call(cmd)


def cmd_json(args):
    import json
    print(json.dumps(flotta.stato(), indent=1, ensure_ascii=False))
    return 0


def cmd_menubar(args):
    """La riga per SwiftBar o xbar, che sono i due modi di stare nella barra.

    Non installo niente e non chiedo di installare niente: stampo quello che
    quei due programmi si aspettano di leggere. Se non ce li hai, questa e'
    solo una riga di testo, e non hai perso niente.
    """
    righe = flotta.stato()
    su = sum(1 for r in righe if r["gira"])
    guasti = [r for r in righe if r["dove"] == "non raggiungibile"]
    testa = f"⚓︎ {su}" + (f" ⚠︎{len(guasti)}" if guasti else "")
    print(testa)
    print("---")
    for r in righe:
        segno = "●" if r["gira"] else ("⚠︎" if guasti and r in guasti else "○")
        print(f"{segno} {r['nome']} — {r['cosa'][:52]}")
    print("---")
    print("faro | bash=/Users/eugenionerelli/.local/bin/faro param1=gui terminal=true")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="capitaneria", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"capitaneria {__version__}")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("stato", help="chi c'e' e chi gira")
    s.set_defaults(func=cmd_stato)
    s = sub.add_parser("apri", help="apre la faccia di uno strumento")
    s.add_argument("nome")
    s.set_defaults(func=cmd_apri)
    s = sub.add_parser("chiudi", help="ferma quello che uno strumento tiene su")
    s.add_argument("nome")
    s.set_defaults(func=cmd_chiudi)
    s = sub.add_parser("json", help="tutto in json")
    s.set_defaults(func=cmd_json)
    s = sub.add_parser("menubar", help="la riga per SwiftBar o xbar")
    s.set_defaults(func=cmd_menubar)

    argv = list(sys.argv[1:] if argv is None else argv)
    known = set(sub.choices)
    if not argv or (argv[0] not in known and argv[0] not in ("-h", "--help", "--version")):
        argv = ["stato"] + argv
    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
