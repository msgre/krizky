# Revize obecnosti krizky

Datum: 31. 12. 2026. Verze: core 107d2da, krizky-map 9083560, krizky-share c9c8dc9, krizky-filters 055ca03, krizky-json ad1bbec, krizky-photos 65f031f.

> Stav při revizi. Velká část nálezů je od té doby opravená ve větvích, které čekají na push, viz [log](../../work/2026-12-31-01-novy-web-a-obecnost.md). Nehotové body jsou v zásobníku v [ROADMAP.md](../../ROADMAP.md).

## Závěr

Krizky je obecné pro **jeden seznam záznamů v jedné tabulce, na webu v kořeni domény, s adresami typu `/neco.html`**. Pro takový web stačí šablony a konfigurace, bez zásahu do kódu. Mimo tento tvar některé věci spadnou s chybou a jiné selžou potichu: build ohlásí OK, ale stránky chybí nebo ukazují cizí data. Tiché chyby jsou nejnaléhavější a většinou jdou opravit malou úpravou.

**Odkud je „něco jako číslo řádku“:** jsou tři místa a nejpravděpodobnější je první.

1. **Core, `rowid`.** Každá tabulka se načítá s `ORDER BY rowid`. Pohled (view) `rowid` nemá a build skončí na `no such column: rowid`. Narazil na to už dřív jiný web nad vlastní SQLite.
2. **krizky-photos.** `photos()` přijímá jen číslo, textový klíč skončí `ValueError`.
3. **Transformace a způsob práce.** `id_radku = rowid + SKIP_ROWS`. `PLAN.md:27` to říká přímo: řádky se nemažou, protože číslo řádku je ID.

## Jak jsem to ověřoval

Udělal jsem 49 pokusů, většinou jako malé weby sestavené příkazem `krizky` v odděleném prostředí. Data: knihovna (bez čísla řádku, souřadnic a fotek), hotely (anglické sloupce, `lat`/`lon`, adresy v adresářích), hotová SQLite s pohledem a fotky pojmenované slovem. Mapu a filtry jsem zkusil i v prohlížeči. Kód pokusů v repozitáři není.

Sloupec „Mění VN“ říká, jestli by oprava změnila chování Valašského nebe. Je to úsudek z kódu a dat, opravy jsem nedělal.

## A. Tiché chyby (build hlásí OK)

| # | Kde | Co jsem zkusil → co se stalo | Závažnost | Návrh | Mění VN |
|---|---|---|---|---|---|
| A1 | core `pages/detail.py`, `pages/category.py` | Adresa `/{{ record.slug }}.html`, sloupec `slug` chybí → z 5 knih vznikl jeden soubor `.html`. Dvě knihy se stejným slugem → 4 stránky z 5. | vysoká | Hlídat zapsané cesty. Stejná cesta podruhé nebo prázdná hodnota v adrese = chyba se jménem stránky a záznamu. | ne, slugy jsou jedinečné |
| A2 | core `render.py:page_path`, `pages/*.py` | `/katalog/{{ record.isbn }}/` → soubor `katalog/80-01` bez přípony místo `katalog/80-01/index.html`. Seznam `/katalog/` → soubory `katalog`, `katalog-2`. | vysoká | Cesta s `/` na konci znamená `index.html` v adresáři, další stránky `/katalog/2/`. Stejné pravidlo do `filters.js`. | ne |
| A3 | krizky-map `plugin.py:_stem_from_html_path` | `/typ/hotel/index.html` a `/typ/penzion/index.html` → obě píšou `maps/index.geojson`. Zůstal jen penzion, mapa hotelů ukazuje cizí místa. | vysoká | Jméno odvodit z celé cesty (`maps/typ/hotel/index.geojson`), jako to dělá krizky-json. Stejně v `map.js`. | ne, stránky v kořeni si jméno nechají |
| A4 | krizky-filters `json_gen.py`, `plugin.py:_build_filter_config` | Dvě stránky s filtry v adresářích → společný `jsons/index-filter.json`, zůstala data poslední. | vysoká | Stejně jako A3. | ne |
| A5 | krizky-map `map.js:353, 398` | Detail na `/hotel/h-aqua/`, v mapě klepnutí na „Otevřít detail“ → odkaz `/h-aqua.html`, 404. Bez sloupce `slug` odkaz chybí úplně. | vysoká | Vzor adresy v `site.map` nebo převzatý ze stránky s `detail: true`. Výchozí `/{slug}.html`. | ne |
| A6 | krizky-map `_map.html:map_detail` | Souřadnice `lat`/`lon` nastavené v `markers` → výpis funguje, detail má `data-map-lat=""`. Makro nastavení nečte. | střední | Výchozí hodnoty brát z `map_config.markers`. Runtime konfigurace je musí obsahovat. | ne |
| A7 | krizky-map `geojson.py:17`, `map.js:343, 380` | Sloupce `name`, `town` bez `fields` → vlastnosti v GeoJSON prázdné. Název funguje pod `nazev` i `name`, umístění jen pod `umisteni` a `location`. | střední | `name_field` a `location_field` v konfiguraci, výchozí dnešní jména. | ne |
| A8 | krizky-photos `context.py`, smyčka `while True` | Fotky 007, 007-1, 007-3 → vrátí 2, třetí se ztratí. **Týká se i Valašského nebe:** dvě místa mají v číslování mezeru a tři fotky z CDN neukáže nový ani starý web. | střední | Projít všechny klíče s daným základem a seřadit je podle čísla. | **ano, k lepšímu:** přibudou 3 fotky |
| A9 | core `site.py` (výstup se nečistí) | Web s 5 záznamy, 3 smazané, nový build → stránky smazaných záznamů zůstaly. | střední | Viz rozhodnutí R5. | ano |
| A10 | core `db.py:_try_json` | Název knihy `[1984]` → seznam s číslem 1984. | nízká | `json: false` u tabulky nebo výčet sloupců. Výchozí chování nechat. | ne |
| A11 | core `site.py:select_autoescape(["html"])` | Stránka `sitemap.xml` s textem „Simon & Garfunkel <živě>“ → neplatné XML. | střední, bude se hodit pro sitemapu | Přidat `xml`. | ne, XML zatím nemá |
| A12 | krizky-filters `values.py:_fetch_value_counts` | Stránka jen s hotely (`condition`) → nabídka obsahuje i penzion a jeho počet. | střední | Předat `query.condition` do dotazu. | ne, Všechna místa podmínku nemají |
| A13 | krizky-filters `_build_filter_config` | Filtry na stránce kategorie → `jsonUrl` je doslova `/jsons/{{ category.slug }}-filter.json`. | střední | Doplnit adresu při vykreslení stránky (viz B8), do té doby vypsat varování. | ne |
| A14 | krizky-filters `values.py`, `db.py:fetch_distinct_tags` | Více hodnot (`many`) se slugy jako seznamem místo slovníku → všechny slugy prázdné. | nízká | Přijmout i seznam stejné délky, jinak chyba. | ne |
| A15 | core `cli.py`, příkaz `build` | `krizky build` → „not implemented“ a exit 0. README ho popisuje jako kompletní build. `build site --dry-run` a `--force` přepínače ignoruje a soubory zapíše. | střední | Doplnit, nebo odstranit z CLI i README. | ne |

## B. Skončí chybou

| # | Kde | Co jsem zkusil → co se stalo | Závažnost | Návrh | Mění VN |
|---|---|---|---|---|---|
| B1 | core `db.py:fetch_table` | Pohled nebo tabulka `WITHOUT ROWID` → `no such column: rowid`. **Nepomůže ani `order_by` u webu a všech stránek**, protože `fetch_table` ho nečte. | vysoká | Bez `rowid` neřadit, k tomu volitelné `order_by` u tabulky. | ne |
| B2 | core `config.py:validate_config`, `fetch.py` | Tabulka bez `transform` → chyba, i když `build site` skript nespouští. Tabulka bez `id` → `fetch sources` skončí `KeyError: 'id'` s tracebackem. | vysoká | `transform` i `id` nepovinné. Tabulku bez `id` při stahování přeskočit. | ne |
| B3 | krizky-photos `context.py:__call__` | `photos("80-01")` a `photos("hrad-bouzov")` → `ValueError`. `photos("7")` také spadne, protože druhé formátování nepřevádí na číslo. | vysoká | Číslo doplnit nulami, cokoli jiného vzít jako klíč tak, jak je. | ne |
| B4 | krizky-photos `fetch.py:_parse_row_number`, `build.py:_normalize_base_name` | `IMG_1234.jpg`, `hrad-bouzov.jpg`, `12 (1).jpg` → přeskočeny bez hlášky. | vysoká pro cizí fotky | Vzor názvu v konfiguraci, výchozí dnešní. Vypsat počet přeskočených. | ne |
| B5 | krizky-photos README a CLAUDE.md core | Příklad `photos(record.row_number)` opsaný z dokumentace → `no attribute 'row_number'`. Sloupec toho jména nic nevytváří, Valašské nebe používá `id_radku`. | střední | Opravit dokumentaci, vysvětlit, kde se klíč bere. | ne |
| B6 | core `db.py:fetch_distinct_categories`, krizky-filters | Kategorie `genre` bez `genre_slug` → `no such column`. | střední | Srozumitelná chyba. Automatický slug viz R4. | ne |
| B7 | core `config.py:_substitute_env` | Popis „$100 za noc“ → `Environment variable '100 za noc' is not set`. `build site` navíc chce klíče k úložišti, i když je nepotřebuje. | střední | `$$` jako obyčejný dolar, proměnné vyhodnotit až při použití. | ne, `.env` přestane být nutný pro sestavení |
| B8 | core `render.py`, `hooks.py` | Šablona ani plugin nezjistí adresu vykreslované stránky. Web si ji pro mapu a canonical skládá ručně (`_category_list.html:7, 37`), mapa ji hádá v prohlížeči. | střední | Proměnné `page_url` a `list_url` (bez čísla stránky) v kontextu. | ne, web pak může ruční skládání zahodit |
| B9 | core `render.py:render_config_str` | `title: 2027` → `TypeError: Can't compile non template nodes`. | nízká | Převést na text. | ne |
| B10 | `krizky init` | Hned po `init` skončí `validate` chybou: chybí proměnné, pak `transforms/data.sh`. Vzor míří na `record.nazev`, má překlep `optimalizator` a žádné šablony. | střední | Vzor, který projde a sestaví ukázkový web z místního CSV. Zároveň by sloužil jako test obecnosti. | ne |
| B11 | core `fetch.py:run_transform` | Skript bez práva ke spuštění → `PermissionError` s tracebackem, `validate` přitom hlásí OK. | nízká | Kontrola ve `validate`. | ne |
| B12 | core `fetch.py:fetch_sheet` | `skip_rows: 1` a první řádek tabulky s odřádkováním v buňce → usekne se uprostřed buňky. | nízká | Přeskakovat řádky CSV, ne řádky textu. | může, nutno porovnat (`skip_rows: 4`) |

## C. Předpoklady o způsobu práce

| # | Kde | Co jsem zkusil → co se stalo | Závažnost | Návrh | Mění VN |
|---|---|---|---|---|---|
| C1 | `transforms/data.sh` webu, recept v `docs/sources.md:221` | Z tabulky Valašského nebe jsem smazal jeden řádek → 545 z 643 míst dostalo jiné číslo, a tedy cizí fotky a výřezy. Transformace skončila OK. | vysoká | Sloupec s trvalým ID v tabulce, naplněný dnešními čísly. Do té doby kontrola: když se u stejného slugu změní číslo, skončit chybou. | ne, čísla zůstanou |
| C2 | `slug_misto.py` webu | Oprava GPS o jednu číslici → adresa se změnila z `…-9e185e` na `…-c00ebb`, starý odkaz bude 404. | střední | Je to záměr kvůli shodě s ostrým webem. Po spuštění zvážit uložený slug nebo přesměrování. | ano, viz R6 |
| C3 | core `fetch.py` | Zdroj je vždy veřejně sdílený Google dokument a skript v bashi. Místní soubor ani jiná adresa nejde zadat. | střední | Viz R3. | ne |
| C4 | všechny pluginy | Nainstalovaný plugin je vždy zapnutý. krizky-share přidal na každou stránku nenastaveného webu styly, skript, ikony a meta značky. | nízká | Volitelný seznam `plugins:` v konfiguraci. | ne |

## D. O čem musí rozhodnout uživatel

- **R1. Více druhů záznamů na jednom webu (největší omezení).** Stránky umí jen tabulka s `main: true`. Zkusil jsem knihy a k nim stránky autorů: klíč `table: authors` krizky potichu ignoroval a místo 2 autorů vznikl jeden soubor `autor-.html`. Návrh: `table:` u stránky, výchozí je hlavní tabulka. Dotkne se core a filtrů. *Doporučuji, je to nejcennější krok k obecnosti.*
- **R2. Web v podadresáři** (`uzivatel.github.io/repo/`). Všechny adresy začínají `/`. V prohlížeči se pod `/repo/` nenačetl žádný styl ani skript pluginů, mapa ani filtry nejely. Návrh: `site.base_path`, výchozí prázdný. Dotkne se core a tří pluginů (filters, map, share). *Doporučuji až s prvním webem, který to potřebuje. Do té doby omezení napsat do README.*
- **R3. Jiné zdroje než Google.** Hotová SQLite funguje už dnes, když se k ní nastaví cesta a přidá prázdný skript. Návrh: po B1 a B2 přidat místní CSV, další zdroje jako pluginy. U fotek místní složka jako zdroj i cíl. *Doporučuji místní CSV a místní fotky.*
- **R4. Automatické slugy.** Každý web si dnes slugy vyrábí v transformaci. Návrh: filtr `slugify` v core a náhradní slug, když sloupec `_slug` chybí. *Doporučuji.*
- **R5. Mazání starých stránek z výstupu (A9).** Automatické čištění by mohlo smazat i ručně přidané soubory (`CNAME`). *Doporučuji nejdřív jen vypsat soubory, které build nevytvořil, a mazat až s přepínačem.*
- **R6. Trvalé ID a adresy (C1, C2).** Znamená to nový sloupec v tabulce a dohodu s lidmi, kteří ji plní.
- **R7. Jazyk.** Web s `language: en-GB` má v mapě a sdílení české texty („Klikněte na špendlík…“, „Sdílet“). V panelu mapy jde změnit nadpis a nápověda, ne počet míst, tlačítko polohy ani „Otevřít detail“. Návrh: texty v konfiguraci, výchozí české. `og:locale` je pro `cs` neúplné (`cs` místo `cs_CZ`).

## E. Co obecné je

- Názvy sloupců v core jsou libovolné, `nazev` se objevuje jen v příkladech.
- Kategorie podle čísla (rok) fungují.
- Web bez fotek, mapy a filtrů se sestaví bez dalšího nastavení. `photos()` pak vrací prázdný výsledek.
- krizky-json zachovává adresáře, kolize z A3 a A4 se ho netýkají.
- 20 000 záznamů, tedy 20 800 stránek s jednoduchou šablonou, se sestavilo za 7,4 s.
- Filtry v prohlížeči fungovaly nad cizími daty i s adresami v adresářích, díky `data-href-pattern`.

## Doporučené pořadí

1. **Tiché chyby v core:** A1, A2, A11, A15.
2. **Vlastní databáze:** B1, B2, B7.
3. **Mapa a filtry mimo kořen:** B8, potom A3 až A7, A12, A13.
4. **Fotky:** A8, B3, B4, B5.
5. **`krizky init` jako fungující ukázka (B10)** s cizími daty v testech, aby se předpoklady nevracely.
6. R1 po rozhodnutí uživatele.

Nic z toho nebrání spuštění Valašského nebe. Z tohoto seznamu se ho dnes přímo týkají A8 (3 skryté fotky) a C1 (mazání řádků).

## Co jsem nezkoušel

Windows (bash skripty a formát data `%-d` tam podle dokumentace nefungují), skutečné stahování z Google Drive, nahrávání na R2 a Google dokumenty.
