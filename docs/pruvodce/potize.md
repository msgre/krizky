# Časté potíže

Krizky se při chybě zastaví a napíše, co se stalo. Hlášky jsou zčásti anglicky. Nejčastější jsou tady.

Když nevíte, kde začít, spusťte kontrolu nastavení:

```bash
uv run krizky validate
```

Najde překlepy v `config.yaml`. Chyby v šablonách a v datech se ukážou až při sestavení.

## Instalace

| Co vidíte | Co s tím |
|---|---|
| `command not found: uv` nebo `git` | Program chybí, nainstalujte ho podle [Začínáme](zaciname.md#1-co-je-potřeba-mít). Pokud jste ho právě instalovali, zavřete terminál a otevřete nový. |
| `Failed to spawn: krizky` | Nejste ve složce projektu, nebo v ní krizky není nainstalované. Přejděte do ní příkazem `cd studanky`. |
| `krizky init` nic nevytvoří a vypíše seznam souborů | Ve složce už projekt je. Krizky nic nepřepisuje, zvolte jiné jméno. |

## Nastavení

| Co vidíte | Co s tím |
|---|---|
| `Failed to parse YAML configuration` a číslo řádku | Na tom řádku nebo těsně nad ním nesedí odsazení, chybí dvojtečka nebo uvozovka. Porovnejte ho s okolními řádky. |
| `WARNING: Environment variables not set` | Chybí přístupové údaje k fotkám. Sestavit web jde i bez nich, potřebují je jen příkazy pro fotky. |
| `Template not found for page` | Stránka chce šablonu, která ve složce `templates` není. Zkontrolujte jméno souboru. |

## Data

| Co vidíte | Co s tím |
|---|---|
| `CHYBA: řádek 2: …` | Opravte v tabulce uvedený řádek a stáhněte data znovu. Na webu zatím zůstanou poslední dobrá data. |
| `CHYBA: v tabulce chybí sloupec nazev nebo typ` | Názvy sloupců nejsou na prvním řádku, jmenují se jinak, nebo tabulku nesmí číst každý, kdo má odkaz. |
| `HTTP error 404` | Nesedí `id` tabulky nebo dokumentu. Zkopírujte ho z adresy znovu. |
| `POZOR: řádek 8 nemá název, na webu nebude` | Jen upozornění. Doplňte název, pokud tam má být. |
| `Permission denied` u souboru ze složky `transforms` | Skript nemá povolené spouštění: `chmod +x transforms/jmeno.sh`. |
| `Another 'krizky fetch sources' is already running` | Stahování už běží v jiném okně. Počkejte, až skončí. |
| `Database not found` | Chybí připravená data. Spusťte `uv run krizky fetch sources --transform`. |

## Fotky

| Co vidíte | Co s tím |
|---|---|
| `Cannot read the Google service account key` | Krizky nenašlo soubor s klíčem od Googlu. Zkontrolujte cestu u `GDRIVE_ACCOUNT_KEY` v souboru `.env`. |
| `No photos found in the Google Drive folder` | Nesedí `folder_id`, složka není nasdílená servisnímu účtu, nebo v ní nejsou fotky pojmenované číslem. |
| `photos would be deleted from R2` | Na Disku chybí podezřele moc fotek. Nic se nesmazalo, další postup je v části [Mazání fotek](fotky.md#mazání-fotek). |

## Sestavení

| Co vidíte | Co s tím |
|---|---|
| `Path '/u-tri-buku.html' is used twice` | Dva záznamy mají stejný název. Odlište je, třeba obcí. |
| `Path '/typ-studanka.html' is used twice` | Stejný typ je zapsaný dvěma způsoby, například `Studánka` a `studánka`. Sjednoťte ho. |
| `a value used in path … is empty` | Z názvu se nedá udělat adresa, třeba protože obsahuje jen otazníky. |
| `no such column` | V nastavení je sloupec, který v tabulce není. Zkontrolujte překlep. |

## Web vypadá jinak, než čekáte

**Změna v tabulce není vidět.** Projdou všechny tři kroky? Stáhnout data, sestavit web, nahrát na server. Potom obnovte stránku v prohlížeči se stisknutým Shiftem, prohlížeč si starou verzi pamatuje.

**Stránka je bez barev a odkazy nefungují.** Buď jste soubor otevřeli dvojklikem, nebo web na serveru leží ve složce. Musí být přímo na doméně nebo subdoméně.

**Na webu je stránka, kterou jste zrušili.** Krizky staré soubory nemaže. Smažte složku `web`, sestavte web znovu a nahrajte ho.

**Mapa se neukáže.** Zkontrolujte, že jsou ve složce `assets/leaflet` všechny čtyři soubory a že stránka má v `config.yaml` klíč `map`.

**Filtr nic nenajde.** Ve `fields` nejspíš chybí sloupec, podle kterého filtruje, nebo jeho dvojice s koncovkou `_slug`.

**U místa je cizí fotka.** Změnilo se číslo, podle kterého se fotky přiřazují. Vraťte záznamu původní.

## Nová verze krizky

Projekt zůstává u verze, se kterou vznikl, dokud mu neřeknete jinak. Novější stáhnete takhle:

```bash
uv lock --upgrade
uv run krizky build site
```

Předtím si celou složku projektu zkopírujte. Kdyby se něco pokazilo, máte se kam vrátit.

## Nic z toho nepomohlo

Popište potíž na [stránce projektu](https://github.com/msgre/krizky/issues). Přidejte příkaz, který jste spustili, a celou hlášku. Přístupové údaje a obsah souboru `.env` do zprávy nedávejte.
