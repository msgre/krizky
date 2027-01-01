# Začínáme

Na konci této stránky budete mít na svém počítači hotový malý web o studánkách, připojíte k němu vlastní tabulku a budete vědět, jak ho nahrát na server. Programovat nemusíte. Budete ale psát příkazy do terminálu a upravovat textové soubory.

> **Terminál** je okno, do kterého se píšou příkazy. Na Macu ho najdete v Aplikace → Utility → Terminál. Příkaz napíšete nebo vložíte a potvrdíte klávesou Enter.

## 1. Co je potřeba mít

- **Počítač s macOS nebo Linuxem.** Ve Windows krizky vyzkoušené nemáme. Ukázkový web by tam sestavit mohlo jít, vlastní tabulku z kroku 5 ale ne, protože krizky tam neumí spustit skript, který ji převádí. Cestou by mohl být [WSL](https://learn.microsoft.com/cs-cz/windows/wsl/install), tedy Linux uvnitř Windows.
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)**, program, který nainstaluje krizky a všechno, co potřebuje. Včetně Pythonu, ve kterém je krizky napsaný.
- **[git](https://git-scm.com/downloads)**, program, kterým se krizky stahuje z internetu.
- **Textový editor**, třeba [VS Code](https://code.visualstudio.com/). Word ani Pages se nehodí, do souborů přidávají vlastní formátování.

Jestli máte uv a git připravené, zjistíte takhle:

```bash
uv --version
git --version
```

Oba příkazy mají vypsat číslo verze. Když terminál odpoví `command not found`, program ještě chybí.

Google účet ani server zatím nepotřebujete.

## 2. Nový projekt

Začnete hotovým malým webem. Vytvoří ho jeden příkaz:

```bash
uvx --from git+https://github.com/msgre/krizky krizky init studanky
```

Poprvé to chvíli trvá, krizky se stahuje z internetu. Nakonec uvidíte:

```
Hotovo. Vznikl ukázkový web o studánkách.
```

a pod tím seznam dalších kroků. Vstupte do nové složky:

```bash
cd studanky
```

Všechny další příkazy spouštějte v ní. Uvnitř najdete:

| Soubor nebo složka | K čemu je |
|---|---|
| `config.yaml` | nastavení webu: odkud jsou data a jaké má web stránky |
| `data/studanky.csv` | ukázková tabulka se šesti studánkami |
| `transforms/` | skript, který tabulku připraví pro web |
| `templates/` | šablony, tedy předlohy stránek |
| `assets/` | vzhled, obrázky a další soubory, které se na web jen zkopírují |
| `sources/` | připravená data, tuhle složku spravuje krizky |
| `pyproject.toml` | seznam programů, které projekt potřebuje |

## 3. První web

**Zkontrolujte nastavení:**

```bash
uv run krizky validate
```

```
OK: Configuration is valid.
```

Při prvním spuštění se před tím ještě vypíše instalace krizky do složky projektu.

**Sestavte web:**

```bash
uv run krizky build site
```

```
Building site...
OK: Site built successfully.
```

Hotové stránky jsou ve složce `web`. **Podívejte se na ně:**

```bash
uv run python -m http.server 8000 --directory web
```

Příkaz zůstane běžet. Otevřete v prohlížeči adresu <http://localhost:8000>. Uvidíte tohle:

![Úvodní stránka ukázkového webu se šesti kartami studánek](obrazky/prvni-web.png)

Klepnutím na kartu se dostanete na stránku studánky. Prohlížení ukončíte v terminálu klávesami Ctrl+C.

> Soubory ve složce `web` neotevírejte dvojklikem. Stránka by se ukázala bez barev a odkazy by nefungovaly, protože počítají s tím, že web běží na vlastní adrese.

## 4. První úprava

Otevřete `config.yaml` a přepište název webu:

```yaml
site:
  title: Studánky na Vysočině
```

V souboru `assets/css/style.css` změňte hlavní barvu:

```css
  --barva: #8a3b12;
```

Web znovu sestavte příkazem `uv run krizky build site` a obnovte stránku v prohlížeči. Po každé změně to bude stejné: upravit, sestavit, podívat se.

Zkuste změnit i data. V souboru `data/studanky.csv` upravte popis některé studánky, soubor převeďte a web sestavte:

```bash
uv run python transforms/tabulka.py data/studanky.csv sources/data.db studanky
uv run krizky build site
```

První příkaz nevypíše nic, když je všechno v pořádku.

> V souboru `config.yaml` záleží na mezerách na začátku řádku. Určují, co pod co patří. Nepoužívejte tabulátor a držte stejné odsazení jako okolní řádky.

## 5. Vlastní tabulka z Google

Teď ukázková data nahradíte tabulkou, kterou můžete upravovat v prohlížeči, i s kolegy.

1. Na [sheets.google.com](https://sheets.google.com) založte prázdnou tabulku. Přes Soubor → Importovat do ní nahrajte `data/studanky.csv`. Později si ji přepíšete podle sebe.
2. Zkontrolujte sloupce `latitude` a `longitude`. Jsou to zeměpisné souřadnice a mají vypadat jako `49.5312` nebo `49,5312`.
3. Vpravo nahoře zvolte Sdílet a obecný přístup nastavte na **Každý, kdo má odkaz**, role **Čtenář**. Krizky si tabulku stahuje bez přihlášení.
4. Podívejte se na adresu tabulky v prohlížeči. Jsou v ní dva údaje, které budete potřebovat:

   ```
   https://docs.google.com/spreadsheets/d/1AbCdEfGh.../edit?gid=0#gid=0
                                          └── id ───┘          └ gid
   ```

   `id` je dlouhý kód mezi `/d/` a `/edit`, `gid` je číslo na konci. První list mívá `0`.

5. V `config.yaml` najděte řádky `# id: "1AbCdEfGh"` a `# gid: "0"`. Doplňte do nich své údaje, uvozovky nechte. Na začátku obou řádků smažte znak `#` i mezeru za ním. Má to vypadat takhle:

   ```yaml
         id: "1AbCdEfGh"
         gid: "0"
   ```

   Písmena `id` a `gid` musí začínat přesně pod slovem `transform` o kus výš.

6. Stáhněte data a web znovu sestavte:

   ```bash
   uv run krizky fetch sources --transform
   uv run krizky build site
   ```

   První příkaz skončí řádkem `OK: Sources fetched successfully.`

> **Co je v tabulce, může vidět kdokoli s odkazem.** Nepište do ní nic, co nemá být veřejné: telefony, poznámky o majitelích, hesla. Sloupec, který na webu nezobrazíte, tím není skrytý.

Sloupce `nazev` a `typ` v tabulce musí být vždy, ostatní můžete přidávat i mazat. Jak na to, říká stránka [Tabulky](tabulky.md).

## 6. Nahrání na server

Výsledkem jsou obyčejné soubory. Stačí jakýkoli hosting, který je umí zobrazit, databázi ani PHP nepotřebuje.

**Web musí ležet přímo na doméně nebo subdoméně**, třeba `studanky.cz` nebo `studanky.obec.cz`. Adresa ve složce, jako `obec.cz/studanky/`, fungovat nebude.

Před prvním nahráním:

1. V `config.yaml` přepište `base_url` na skutečnou adresu webu, například `https://studanky.cz`, bez lomítka na konci.
2. Smažte složku `web` a web sestavte znovu. Krizky staré stránky neodstraňuje, takže by ve složce mohly zůstat i ty, které už na web nepatří.

Potom nahrajte **obsah** složky `web` do kořenové složky webu na serveru. Často se jmenuje `www` nebo `public_html`. Jsou dvě cesty:

- **Programem pro přenos souborů**, například [FileZilla](https://filezilla-project.org/). Přihlašovací údaje dostanete od hostingu.
- **Příkazem `rsync`**, pokud hosting nabízí přístup přes SSH. Nahraje jen to, co se změnilo. Nejdřív nanečisto:

  ```bash
  rsync -avz --delete --exclude .htaccess --exclude .well-known --dry-run web/ jmeno@server.cz:/cesta/k/webu/
  ```

  Vypíše, co by nahrál a smazal, ale nic neudělá. Výpis si přečtěte. Pokud je v pořádku, spusťte stejný příkaz bez `--dry-run`.

> **Pozor na `--delete`.** Smaže na serveru všechno, co není ve složce `web`. Když se spletete v cestě, smaže jiný web. Proto vždy začněte zkouškou s `--dry-run`. Soubory `.htaccess` a `.well-known` patří nastavení serveru, proto je příkaz vynechává.

## 7. Běžný provoz

Když se v tabulce něco změní, spusťte ve složce projektu:

```bash
uv run krizky fetch sources --transform
uv run krizky build site
```

a výsledek nahrajte na server. Web se sám neaktualizuje. Dá se to zařídit automaticky, jak to dělá [Valašské nebe](valasske-nebe.md).

## Kam dál

- [Tabulky](tabulky.md): vlastní sloupce a úpravy dat
- [Stránky a výpisy](stranky.md): další stránky, řazení, stránkování
- [Texty z dokumentů](texty.md): delší texty psané v Google Dokumentech
- [Mapa](mapa.md), [Filtry a hledání](filtry.md), [Fotky](fotky.md), [Sdílení](sdileni.md), [JSON](json.md)
- [Časté potíže](potize.md), když něco nefunguje
