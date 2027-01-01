# krizky

Univerzální generátor statických webů z Google Sheets, Google Docs a fotek na Google Drive.

Data se stahují z veřejně sdílených Google dokumentů, transformují bash skripty, ukládají do SQLite a renderují přes Jinja2 šablony. Výstupem jsou statické HTML stránky.

**Začínáte s krizky nebo nejste programátor? Otevřete [průvodce](docs/pruvodce/README.md).** Provede vás od instalace po hotový web. Zbytek téhle stránky je technický přehled.

## Instalace

### Systémové závislosti

Pro základní web nejsou potřeba, stačí uv.

- **[pandoc](https://pandoc.org/)** — konverze Google Docs (DOCX → Markdown) v transform skriptech
- **[cjpeg](https://www.ijg.org/)** — optimalizace JPEG fotek (plugin krizky-photos)

```bash
# macOS
brew install pandoc jpeg
```

### Python

Projekt vyžaduje Python 3.12+ a [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

### Testy

```bash
uv run pytest
```

## Nový projekt

```bash
uvx --from git+https://github.com/msgre/krizky krizky init muj-web
cd muj-web
uv run krizky validate
uv run krizky build site
uv run python -m http.server 8000 --directory web   # http://localhost:8000
```

`krizky init [DIR]` vytvoří malý hotový web o studánkách: konfiguraci, šablony, CSS, ukázková data v CSV i databázi z nich. Sestaví se hned, bez Google účtu, `.env`, pluginů, pandocu a cjpegu. V `config.yaml` je návod, jak připojit vlastní Google tabulku, a odkazy na volitelné pluginy.

Existující soubory `init` nikdy nepřepíše. Když ve složce některý ze souborů ukázky už je, skončí chybou a nic nevytvoří. Výjimkou jsou `pyproject.toml`, `.gitignore` a `.env.example`: ty nechá beze změny a zbytek projektu vytvoří. Když v existujícím `pyproject.toml` chybí krizky, vypíše i příkaz, kterým ho přidáte. Bez `DIR` pracuje v aktuálním adresáři.

## Konfigurace

Celá konfigurace je v `config.yaml`. Skládá se ze dvou sekcí:
- `sources` — zdroje dat (tabulky, dokumenty, fotky)
- `site` — generování webu (šablony, stránky, stránkování)

### Citlivé hodnoty

API klíče a tokeny se do `config.yaml` nepíší přímo. Místo hodnoty se uvede název ENV proměnné s prefixem `$`:

```yaml
account_key: $GDRIVE_ACCOUNT_KEY
account_id: $CF_ACCOUNT_ID
```

Hodnoty se načítají ze souboru `.env` nebo z prostředí (vhodné pro CI/CD). Chybějící proměnná vadí jen příkazu, který hodnotu potřebuje: `krizky build site` se obejde bez klíčů ke Google Drive i k úložišti. Které proměnné chybí, vypíše `krizky validate`.

Hodnota, která má opravdu začínat dolarem, se píše se dvěma: `$$100 za noc` znamená `$100 za noc`.

```bash
cp .env.example .env
# vyplňte hodnoty
```

### Stručný přehled `sources`

```yaml
sources:
    output: ./sources   # kam se ukládají stažená data (gitignore!)
    database: data.db

    tables:
        data:
            id: "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms"     # ID z URL
            gid: "0"                                               # ID listu (gid= v URL)
            skip_rows: 3                                           # přeskočit N úvodních řádků (volitelné)
            main: true                                             # právě jedna tabulka musí být hlavní
            transform: ./transforms/data.sh                        # převod CSV do databáze

    docs:
        uvod:
            id: "..."
            transform: ./transforms/uvod.sh   # povinné
            output: uvod.md                   # povinné
```

Tabulka bez `id` se při stahování přeskočí. Hodí se pro data, která už v databázi jsou. Může to být i pohled (view).

Záznamy v `tables.X` jsou v pořadí, v jakém se do tabulky vložily. Jiné pořadí nastaví `order_by` u tabulky, například `order_by: poradi desc`. Pořadí záznamů na stránkách řídí `site.order_by`; pohled a tabulka `WITHOUT ROWID` pořadí vložení nemají, u nich ho nastavte.

Podrobný popis zdrojů, transform skriptů a sqlite-utils vzorů: **[docs/sources.md](docs/sources.md)**

### Stručný přehled `site`

```yaml
site:
    title: Název webu                  # povinné; dostupné v šabloně jako {{ site.title }}
    description: Popis webu            # volitelné; {{ site.description }}
    language: cs                       # volitelné; {{ site.language }}
    base_url: https://example.com
    assets: ./assets                   # zdrojový adresář assets (zkopíruje se do output)
    assets_url: /assets                # URL prefix assets v šablonách; {{ build.assets_url }}
    output: ./docs/
    paginate_by: 10
    order_by: rowid
    ordering: desc
    templates: ./templates

    pages:
        homepage:
            query: {limit: 10}
            path: /index.html
            template: index.html
        detail:
            detail: true
            path: "/{{ record.slug }}.html"
            title: "{{ record.nazev }} — Název webu"  # volitelné přetížení title pro tuto stránku
            template: detail.html
        kategorie:
            category: typ
            path: "/{{ category.slug }}.html"
            template: kategorie.html
```

#### Kontext šablon

| Proměnná | Dostupnost | Popis |
|---|---|---|
| `filtered` | vždy | záznamy aktuální stránky |
| `tables.X` | vždy | všechny DB tabulky (list nebo dict dle `key`) |
| `docs.X` | vždy | obsah dokumentů jako string |
| `record` | detail stránka | aktuální záznam |
| `category` | category stránka | hodnota aktuální kategorie |
| `site.title` | vždy | název webu (přetížitelný na úrovni pages) |
| `site.description` | vždy | popis webu |
| `site.language` | vždy | kód jazyka (přetížitelný na úrovni pages) |
| `site.base_url` | vždy | absolutní URL webu (bez koncového `/`); prázdné pokud není v configu |
| `site.date_format` | vždy | formátovací řetězec pro datum |
| `site.time_format` | vždy | formátovací řetězec pro čas |
| `site.datetime_format` | vždy | formátovací řetězec pro datum a čas |
| `absolute_url(path)` | vždy | funkce; spojí `site.base_url` s relativní cestou. Absolutní URL projdou beze změny. |
| `build.last_update` | vždy | `datetime` spuštění buildu |
| `build.assets_url` | vždy | URL prefix pro assets |
| `build.inline_css` | vždy | obsah `assets/css/style.css` (pro inline vložení) |
| `pagination.paginated` | vždy | `True` pokud je stránkování aktivní |
| `pagination.page` | stránkované | číslo aktuální stránky |
| `pagination.total_pages` | stránkované | celkový počet stran |
| `pagination.has_prev` / `has_next` | stránkované | existence sousední stránky |
| `pagination.prev_url` / `next_url` | stránkované | URL sousední stránky nebo `None` |

#### Interpolace v hodnotách `path`, `title`, `language`

Hodnoty v pages configu jsou Jinja2 šablony s přístupem k `record`, `tables` a `category`:

```yaml
path: "/{{ record.slug }}.html"
title: "{{ record.nazev }} — Valašské nebe"
path: "/{{ category.slug }}.html"
title: "{{ tables.typy[record.typ_slug].nazev }} — Web"  # cross-table
```

Pro `path` platí navíc:

- Cesta s `/` na konci je adresář: `/katalog/` se zapíše do `/katalog/index.html` a další stránky výpisu mají adresu `/katalog/2/`, `/katalog/3/`. Bez lomítka je to `/katalog.html` a `/katalog-2.html`.
- Každá použitá hodnota musí být vyplněná. Prázdná nebo neexistující ukončí build chybou se jménem stránky a záznamu. Nepovinnou část cesty dejte do `{% if %}`.
- Dvě stránky nesmějí mít stejnou cestu, build by jinak jednu přepsal. Skončí chybou, která jmenuje obě.

## Workflow

```bash
# 1. Stáhnutí zdrojů (+ spuštění transform skriptů)
uv run krizky fetch sources --transform

# 2. Generování webu
uv run krizky build site
```

## CLI

```
krizky [--config <path>] <příkaz>
```

| Příkaz | Popis |
|---|---|
| `krizky validate` | Ověří konfigurační soubor |
| `krizky init [DIR]` | Vytvoří malý hotový web s ukázkovými daty, existující soubory nepřepíše |
| `krizky fetch sources [--transform]` | Stáhne tabulky a dokumenty; s `--transform` spustí i transform skripty |
| `krizky fetch photos` | Stáhne metadata fotek z Google Drive a Cloudflare |
| `krizky build site [--dry-run] [-v]` | HTML stránky z existující databáze, vždy celý web; `--dry-run` web sestaví jen zkušebně a do `site.output` nic nezapíše; `-v` vypíše ladicí informace a u chyby i celý traceback |
| `krizky build photos [--force] [--dry-run]` | Pouze zpracování a upload fotek |

## Adresářová struktura projektu

```
config.yaml          # konfigurace
.env                 # citlivé hodnoty (necommitovat)
.env.example         # šablona pro .env (commitovat)
templates/           # Jinja2 šablony
assets/              # statické soubory (CSS, JS, …)
transforms/          # bash transform skripty
sources/             # generováno při fetchi (gitignore)
  data.db
  tables/<name>/source/<name>.csv
  docs/<name>/source/<name>.docx
docs/                # výstupní HTML (gitignore, nebo naopak pro GitHub Pages)
```

Doporučený `.gitignore`:

```
.env
sources/
docs/
```
