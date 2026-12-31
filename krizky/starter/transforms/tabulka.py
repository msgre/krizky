#!/usr/bin/env -S uv run python
"""Převede tabulku z CSV do databáze, ze které krizky skládá stránky.

Spouští ho `krizky fetch sources --transform`, jde spustit i ručně:

    uv run python transforms/tabulka.py data/studanky.csv sources/data.db studanky
"""

import csv
import re
import sys
import unicodedata
from pathlib import Path

import sqlite_utils

# Sloupce, které v tabulce musí být. Řádek bez názvu na web nepatří, ostatní musí mít i typ.
POVINNE = ["nazev", "typ"]

# Sloupce s čísly. Desetinná čárka se převede na tečku.
CISLA = ["cislo", "vydatnost", "latitude", "longitude"]

# Z těchto sloupců vznikne podoba do adresy stránky: Čertova studánka -> certova-studanka
ADRESY = {"nazev": "slug", "typ": "typ_slug", "obec": "obec_slug"}


def do_adresy(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def na_cislo(text):
    if not text:
        return None
    cislo = float(re.sub(r"\s", "", text).replace(",", "."))
    return int(cislo) if cislo.is_integer() else cislo


def nacti(soubor, preskoceno):
    """Vrátí záznamy a seznam chyb. Řádky bez názvu vynechá."""
    with open(soubor, encoding="utf-8-sig", newline="") as f:
        tabulka = csv.DictReader(f)
        chybi = [s for s in POVINNE if s not in (tabulka.fieldnames or [])]
        if chybi:
            return [], [
                f"v tabulce chybí sloupec {', '.join(chybi)}. "
                "Je na prvním řádku a smí tabulku číst každý, kdo má odkaz?"
            ]
        radky = list(tabulka)

    zaznamy, chyby = [], []
    for cislo_radku, radek in enumerate(radky, start=2 + preskoceno):
        zaznam = {s: (hodnota or "").strip() for s, hodnota in radek.items() if s}
        if not zaznam["nazev"]:
            if any(zaznam.values()):
                print(f"POZOR: řádek {cislo_radku} nemá název, na webu nebude", file=sys.stderr)
            continue
        chyby += [f"řádek {cislo_radku}: chybí {s}" for s in POVINNE if not zaznam[s]]
        for sloupec in CISLA:
            if sloupec in zaznam:
                try:
                    zaznam[sloupec] = na_cislo(zaznam[sloupec])
                except ValueError:
                    chyby.append(
                        f"řádek {cislo_radku}: {sloupec} má být číslo, je tam {zaznam[sloupec]!r}"
                    )
        for sloupec, adresa in ADRESY.items():
            if sloupec in zaznam:
                zaznam[adresa] = do_adresy(zaznam[sloupec])
        zaznamy.append(zaznam)
    return zaznamy, chyby


def main(soubor, databaze, tabulka, _vystup="", preskoceno="0"):
    zaznamy, chyby = nacti(soubor, int(preskoceno))
    if chyby:
        sys.exit("\n".join(f"CHYBA: {chyba}" for chyba in chyby))
    Path(databaze).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite_utils.Database(databaze)
    db[tabulka].drop(ignore=True)
    db[tabulka].insert_all(zaznamy)


if __name__ == "__main__":
    main(*sys.argv[1:])
