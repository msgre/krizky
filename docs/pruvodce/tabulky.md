# Tabulky

Tabulka je srdce webu. Každý řádek je jeden záznam, v ukázce jedna studánka. Každý sloupec je jeden údaj o ní.

## Jak má tabulka vypadat

| cislo | nazev | obec | typ | vydatnost |
|---|---|---|---|---|
| 1 | U Tří buků | Horní Lhotka | studánka | 12 |
| 2 | Pod Skalkou | Horní Lhotka | pramen | 4 |

- **Na prvním řádku jsou názvy sloupců.** Pište je malými písmeny, bez háčků, čárek a mezer. Budete je používat v šablonách.
- **Sloupce `nazev` a `typ` musí být vyplněné.** Řádek bez názvu se na web nedostane.
- **Stejnou věc pište vždy stejně.** `Studánka` a `studánka` jsou pro krizky dva různé typy.
- **Dva záznamy se nesmí jmenovat stejně.** Z názvu vzniká adresa stránky, z „U Tří buků“ je `u-tri-buku.html`. Dvěma kaplím svatého Jana pomůže obec v názvu.

Když záznam přejmenujete, změní se i adresa jeho stránky a staré odkazy přestanou fungovat.

## Nový sloupec

Chcete u každé studánky uvést, jestli je voda pitná.

1. Přidejte do tabulky sloupec `pitna` a vyplňte ho, třeba `ano` a `ne`.

2. Řekněte webu, kde ho má ukázat. Do souboru `templates/detail.html` vložte pod řádek s popisem:

   ```jinja
     {% if record.pitna %}
       <p>Pitná voda: {{ record.pitna }}</p>
     {% endif %}
   ```

   `{{ record.pitna }}` se nahradí hodnotou z tabulky. Podmínka `if` zařídí, že se u nevyplněné studánky neukáže nic.

3. Stáhněte data a sestavte web:

   ```bash
   uv run krizky fetch sources --transform
   uv run krizky build site
   ```

Pokud jste ještě nepřipojili vlastní tabulku a upravujete `data/studanky.csv`, použijte místo prvního příkazu tento:

```bash
uv run python transforms/tabulka.py data/studanky.csv sources/data.db studanky
```

## Převod a kontrola dat

Mezi tabulkou a webem stojí soubor `transforms/tabulka.py`. Je to **skript**, krátký program, který data uklidí: ořízne mezery, převede desetinné čárky na tečky, připraví adresy stránek a zkontroluje, že nic důležitého nechybí.

Chybu popíše i s číslem řádku v tabulce:

```
CHYBA: řádek 2: latitude má být číslo, je tam 'sever'
```

Když převod skončí chybou, web zůstane u posledních dobrých dat. Opravte tabulku a spusťte příkaz znovu.

Nahoře ve skriptu jsou tři seznamy, které si můžete upravit:

| Seznam | K čemu je | Kdy ho změnit |
|---|---|---|
| `POVINNE` | sloupce, které musí být vyplněné | chcete hlídat i obec: `["nazev", "typ", "obec"]` |
| `CISLA` | sloupce s čísly | přidali jste třeba `teplota` a chcete podle ní řadit |
| `ADRESY` | sloupce, ze kterých vzniká adresa | chcete stránku pro každou hodnotu sloupce, viz [Stránky a výpisy](stranky.md) |

Sloupec s číslem, který v seznamu `CISLA` není, se chová jako text. Na stránce vypadá stejně, ale řadí se špatně: 12 by bylo před 4.

## Poznámky nad tabulkou

Nad názvy sloupců můžete mít v tabulce nadpis nebo pokyny pro kolegy. V `config.yaml` pak napište, kolik řádků se má přeskočit:

```yaml
      transform: ./transforms/tabulka.py
      skip_rows: 2
```

Do přeskočených buněk nepište text na víc řádků. Každý řádek textu se počítá zvlášť a krizky by přeskočilo málo.

## Druhá tabulka

Hodí se pro údaje, které patří k celé skupině, ne k jednomu záznamu. Třeba vysvětlení, co je pramen a co studna.

1. V Google tabulce přidejte druhý list se sloupci `nazev` a `popis`:

   | nazev | popis |
   |---|---|
   | studánka | Místo upravené tak, aby se z něj dalo nabrat. |
   | pramen | Voda vytéká volně ze země. |
   | studna | Vykopaná a obezděná. |

2. Otevřete ho a z adresy si opište `gid`. Každý list má jiné, `id` je pro celý dokument stejné.

3. V `config.yaml` přidejte pod tabulku `studanky` další. Slovo `typy` musí začínat přesně pod slovem `studanky`:

   ```yaml
       typy:
         id: "1AbCdEfGh"
         gid: "123456789"
         key: nazev
         transform: ./transforms/typy.sh
   ```

   `key: nazev` znamená, že se v tabulce bude hledat podle názvu, jako ve slovníku.

4. Vytvořte soubor `transforms/typy.sh`, který tabulku beze změny uloží do databáze:

   ```bash
   #!/bin/bash
   set -euo pipefail

   uv run sqlite-utils insert "$2" "$3" "$1" --csv --silent
   ```

   a povolte jeho spouštění:

   ```bash
   chmod +x transforms/typy.sh
   ```

5. Popis ukažte na stránce typu. V `templates/seznam.html` vložte pod nadpis:

   ```jinja
     {% if category %}
       <p>{{ tables.typy.get(category.value, {}).popis }}</p>
     {% endif %}
   ```

6. Stáhněte data a sestavte web. Na stránce `typ-pramen.html` bude pod nadpisem „Voda vytéká volně ze země.“

Druhá tabulka jen doplňuje údaje. Vlastní stránky z ní nevzniknou, ty tvoří jen tabulka označená v nastavení `main: true`.

## Na co si dát pozor

- **Tabulku si může přečíst každý, kdo zná odkaz.** Nepatří do ní nic soukromého, ani do sloupce, který na webu neukazujete.
- **Web se sám neaktualizuje.** Změna v tabulce se projeví, až data stáhnete, web sestavíte a nahrajete.
- **Tabulka z Excelu** se dá použít také. Uložte ji jako CSV, tedy textový soubor s hodnotami oddělenými čárkou nebo středníkem. Skript přečte i soubor z českého Excelu. Text v jiném jazyce nebo znaky jako `€` a `…` vyžadují formát „CSV UTF-8“, jinak skript soubor odmítne.

Podrobnosti pro technicky zdatnější: [Práce se zdroji dat](../sources.md).
