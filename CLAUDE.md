# CLAUDE.md — instrukce pro Claude Code

Core [krizky](https://github.com/msgre/krizky): univerzální generátor statických webů z Google Sheets, Google Docs a fotek na Google Drive. Data stahuje do SQLite a renderuje přes Jinja2 šablony do statického HTML. Rozšiřuje se pluginy přes pluggy (`krizky/hooks.py`). Pluginy (`krizky-filters`, `krizky-json`, `krizky-map`, `krizky-photos`, `krizky-share`) jsou samostatná repa vedle core v `/Users/msgre/projects/muzeum/krizky-*` a core berou z GitHubu přes `uv.lock`.

## Ověření: jediná brána „hotovo“

```bash
scripts/verify
```

Skript spustí `uv sync`, `ruff check`, `ruff format --check` a `pytest`. Na obrazovku vypíše jen souhrn, celé výstupy jsou v `.verify-logs/`. Hotovo je až tehdy, když skončí s exit 0. Pokud selže, oprav příčinu. Pravidla v `pyproject.toml` ani v samotném skriptu kvůli tomu neměň.

Opravy lintu a formátu: `uv run ruff check --fix .`, `uv run ruff format .`.

## Pravidla projektu

Guidelines jsou společné pro core i všechny pluginy a leží v `docs/guidelines/`. Před změnou si přečti ty, které se jí týkají:

- `python.md`: styl, logging, testy. `from __future__ import annotations` je zakázaný, hlídá to ruff (TID251).
- `docs-sync.md`: když se změní chování nebo konfigurace, aktualizuj i `docs/*.md`, `README.md` a tabulky konvencí šablon níže v tomhle souboru.
- `security.md`

## Git

- Do `main` nikdy necommituj ani nepushuj. Práce jde přes větve `swarm/<heslo>` a PR.
- Commity jsou česky, s volitelným prefixem `feat:`, `fix:` nebo `refactor:`.

## Swarm

- Log běhu: `work/<YYYY-MM-DD>-<NN>-<heslo>.md` v tomhle repu. `NN` začíná každý den od `01` (podívej se, co už v adresáři je).
- Po zapsání logu přidej řádek do tabulky „Stav fází“ ve `work/OVERVIEW.md` se stavem a odkazem na log.
- Log a `OVERVIEW.md` commitni do integrační větve `swarm/<heslo>` a pushni ji ještě před otevřením finálního PR. Do `main` se dostanou s ním, přímý push do `main` ruleset nepustí.
- Agenti tiketů do `work/` ani do `OVERVIEW.md` nepíšou. Pravidlo z následující sekce za ně plní jeden log za celý běh.

## Po každé implementační session

Mimo swarm, po dokončení implementace (nebo na konci session s uživatelem) **vždy**:

1. **Vytvoř nebo aktualizuj log soubor** ve složce `work/`:
   - Název: `work/YYYY-MM-DD-NN-HESLO.md` (NN = pořadí ten den od 01, HESLO = kebab-case anglické shrnutí)
   - Obsah: co bylo implementováno, které soubory byly vytvořeny/změněny, výsledky testů, technické poznámky
   - Viz existující logy jako vzor: `work/2026-07-06-01-project-setup.md`, `work/2026-07-06-02-fetch-sources.md`

2. **Aktualizuj `work/OVERVIEW.md`** — tabulka "Stav fází":
   - Změň TODO → IN PROGRESS nebo DONE
   - Doplň odkaz na log soubor

3. **Aktualizuj `README.md`** pokud se změnilo veřejné API, konfigurace, nebo konvence šablon.

## Práce na projektu

- **Aktuální plán a stav je v `ROADMAP.md`.** Na začátku session přečti sekci „Teď“ a na konci ji přepiš. Platí hranice framework × web popsaná v sekci „Cíl“.
- Projekt je dokumentován v `work/OVERVIEW.md` a `PLAN.md`
- Kód je v `krizky/` package, testy v `tests/`
- Spouštění testů: `uv run pytest` nebo `python -m pytest`; celá kontrola přes `scripts/verify`
- Konfigurace se načítá z `config.yaml` (vzorový soubor generuje `krizky init`)

## Konvence šablon (aktuální stav)

Kontext dostupný ve všech Jinja2 šablonách:

| Namespace | Obsah |
|---|---|
| `site.*` | config: `title`, `description`, `language`, `date_format`, `time_format`, `datetime_format`; plus `page_title` a `page_description` (hodnoty z page config nebo fallback na globální) |
| `build.*` | build-time: `last_update` (datetime), `assets_url`, `inline_css` |
| `pagination.*` | `paginated`, `page`, `total_pages`, `has_prev`, `has_next`, `prev_url`, `next_url` |
| `tables.*` | všechny DB tabulky (list nebo keyed dict dle `key`) |
| `docs.*` | obsah dokumentů jako string |
| `page_urls.*` | URL stránek dle jména z configu: `page_urls.vsechna_mista` → `"/vsechna-mista.html"` |
| `page_name` | klíč aktuální stránky z config `pages` (např. `"vsechna_mista"`) |
| `query(name, **params)` | funkce; spustí pojmenovanou SQL query ze sekce `queries:` a vrátí `list[dict]`; výsledky jsou cachované per (name, params) |
| `photos(klic)` | funkce; vrátí `{primary, additional, all, count, has_photos}` — photo dict pro `<picture>` makro; dostupné jen pokud je v configu sekce `sources.photos` |
| `filtered` | záznamy aktuální stránky |
| `record` | aktuální záznam (pouze detail stránky) |
| `category` | hodnota aktuální kategorie jako string (pouze category stránky) |

## Fotky v šablonách

Dostupné jen pokud je v configu sekce `sources.photos`. Metadata se načítají z `sources/photos/cf_metadata.json` a `sources/photos/focal_points.json`.

### `photos(klic)` → photo container

`klic` je sloupec s číslem fotky, jméno si určuje web (v ukázce `cislo`, ve Valašském nebi `id_radku`).

```jinja2
{% set imgs = photos(record.cislo) %}
{{ imgs.has_photos }}    {# bool #}
{{ imgs.count }}         {# celkový počet fotek pro tento záznam #}
{{ imgs.primary }}       {# photo dict nebo None #}
{{ imgs.additional }}    {# list photo dictů (007-1, 007-2, …) #}
{{ imgs.all }}           {# [primary] + additional #}
```

### Struktura photo dictu

```
photo.base_name      → "007" nebo "007-1"
photo.src            → "https://cdn.example.com/007_big.jpg"   (největší JPEG varianta)
photo.srcset         → "https://.../007_micro.jpg 150w, ..., 007_big.jpg 1600w"
photo.sources        → [{mime: "image/avif", srcset: "..."}, {mime: "image/webp", srcset: "..."}]
photo.variants       → {"micro": {url, w, h}, "thumb": {url, w, h}, "big": {url, w, h}, …}
photo.width          → int (šířka největší varianty)
photo.height         → int (výška největší varianty)
photo.focal_point    → "50% 46%" nebo None  (CSS hodnota pro object-position)
```

### `_picture.html` — built-in makro

Doporučený způsob: pojmenované kontexty v configu, šablona jen uvede jméno kontextu.

**Config** (`sources.photos.contexts`):
```yaml
sources:
  photos:
    contexts:
      card:
        src: thumb
        sizes: "(max-width:520px) calc(100vw - 48px), (max-width:760px) calc(50vw - 36px), calc(25vw - 30px)"
      detail:
        src: medium
        sizes: "(max-width:860px) calc(100vw - 48px), 650px"
        lazy: false   # hero — fetchpriority="high"
      micro:
        src: micro
        sizes: "76px"
```

**Šablona**:
```jinja2
{% from "_picture.html" import picture %}
{% set imgs = photos(record.cislo) %}

{# karta — context řeší vše #}
{% if imgs.has_photos %}
  {{ picture(imgs.primary, "card", alt=record.nazev) }}
{% endif %}

{# detail hero #}
{{ picture(imgs.primary, "detail", alt=record.nazev) }}

{# galerie #}
{% for photo in imgs.all %}
  {{ picture(photo, "micro", alt=record.nazev) }}
{% endfor %}
```

Parametry makra:

| Parametr | Výchozí | Popis |
|---|---|---|
| `photo` | — | photo dict z `photos(klic)` |
| `context` | `none` | jméno kontextu z `sources.photos.contexts` |
| `alt` | `""` | alt text pro `<img>` |
| `lazy` | `none` | přebije `lazy` z kontextu; `false` → `fetchpriority="high"` |
| `size` | `none` | přebije `src` z kontextu — varianta pro `<img src>` |
| `sizes` | `none` | přebije `sizes` z kontextu — CSS sizes atribut |

`width` a `height` na `<img>` jsou vždy z největší dostupné varianty (pro správnou rezervaci aspect ratio prohlížečem), bez ohledu na `size`/context `src`. Makro generuje `<source>` pro AVIF a WebP + `<img>` s JPEG srcset jako fallback.

### Kde se berou data

| Soubor | Kdo spravuje | Obsah |
|---|---|---|
| `sources/photos/gdrive_metadata.json` | `krizky fetch photos` | seznam fotek na GDrive |
| `sources/photos/cf_metadata.json` | `krizky build photos` | rozměry variant + `_last_modified` |
| `sources/photos/focal_points.json` | ručně | `{"007": "50% 46%", …}` |

---

## JSON export

Každá page může volitelně generovat JSON vedle HTML. Přidej klíč `json:` do definice stránky:

```yaml
pages:
  vsechna_mista:
    path: /mista.html
    template: mista.html
    json:
      fields: [slug, nazev, latitude, longitude]  # nebo "*" pro vše
      exclude: [interni_pole]                      # volitelný blacklist (lze kombinovat s "*")
      pretty: true                                 # volitelné, default false
```

- Výstup: `<output>/jsons/<stejné jméno jako HTML>.json`
- Simple/category stránky → JSON array všech záznamů (stránkování se ignoruje)
- Detail stránky → jeden JSON objekt per záznam
- Bez klíče `json:` se JSON negeneruje

---

Interpolace v `path`, `title`, `language` config hodnotách a v `site.title`, `site.description` používá Jinja2 syntaxi:
- `"/{{ record.slug }}.html"` — hodnota ze záznamu
- `"/{{ category.slug }}.html"` — slug kategorie
- `"{{ tables.typy[record.typ_slug].nazev }}"` — cross-table lookup
- `"{{ tables.konfig.nazev.hodnota }}"` — v `site.title`/`site.description` dostupné `tables` a `docs`
