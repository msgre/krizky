# Roadmapa

Na začátku každé session si přečti sekci **Teď**, na konci ji přepiš. Podrobnosti hotové práce jsou ve `work/` a `work/OVERVIEW.md`.

## Cíl

1. **Obecný a vyladěný framework krizky** (core a pluginy), který jde nasadit i pro jiné zájmové weby, nejen pro Valašské nebe.
2. **Nová verze valasskenebe.cz postavená na krizky.** Je to reálný web s vlastním účelem a zároveň ukázka toho, co framework umí.

### Hranice: framework × web

- **Framework** (`krizky` a `krizky-*`) je obecný. Neobsahuje data, texty, barvy, souřadnice, šablony ani řešení, která dávají smysl jen Valašskému nebi.
- **Web** (`valasske_nebe_ng`) je reálný projekt a zároveň ukázka. Framework používá a dodává k němu všechno svoje: `config.yaml`, šablony, CSS a JS, transformace, data a případně `plugins/*.py`. Šablony a CSS jsou taky forma konfigurace webu.
- Když web něco potřebuje, nejdřív to řeší ve svých souborech. Do frameworku jde změna jen tehdy, když by dávala smysl i jinému webu. Pak ji formulujeme obecně, bez dat Valašského nebe.

Web je hlavní měřítko toho, co se ve frameworku ladí. Rozhodnutí, co do frameworku patří, ale dělá tahle hranice, ne potřeba webu.

## Teď

**Core 0.3.0 a nové verze pluginů jsou v `main`. Nový web na nich běží a je k vyzkoušení na https://nova.valasskenebe.cz.** Web samotný je zatím v lokální větvi. Podrobnosti jsou v logu [2026-12-31-01-novy-web-a-obecnost](work/2026-12-31-01-novy-web-a-obecnost.md).

Další akce:

1. Uživatel pushne zbylé větve, seznam je v logu. Větev webu zatím neslučuje do `main`.
2. Projít zkušební web na skutečném telefonu a tabletu, v Safari a Firefoxu, a opravit, co se najde. Zároveň opravit drobnosti v tabulce.
3. Uživatel rozhodne, kde poběží ostrý web. Pak krok 6 podle `NASAZENI.md` webu.
4. Uživatel rozhodne o dalším směru frameworku: body R1 až R7, plugin s hotovými šablonami a nápady v zásobníku.

## Kroky

Značky u bodů: `[x]` je v `main`, `[~]` je hotové, ale v `main` ještě není, `[ ]` chybí. Body webu s `[~]` jsou ve větvi `web/nalezy-nasazeni` a běží na zkušebním webu.

| # | Krok | Hotovo, když | Stav |
|---|---|---|---|
| 1 | Úklid stavu | Web má všechno své v gitu, letní práce je commitnutá, `OVERVIEW.md` a tahle roadmapa sedí | Web je hotový ve větvi. Zbývají podklady k designu, `temp/`, `tmp/` a guideline |
| 2 | Web na aktuálním core | `valasske_nebe_ng` běží na aktuálním core a pluginech, má `scripts/verify` a `CLAUDE.md` a je připravený pro swarm | Hotovo ve větvi, běží na core 0.3.0. Chybí příprava pro swarm |
| 3 | Blockery z revize | Opravené chyby viditelné na webu a dokumentace veřejného API | Chyby na webu jsou opravené. Zbývá dokumentace a hranice |
| 4 | Nasazovací pipeline | Nový web se sám buildí v GitHub Actions a běží na zkušební adrese | Zkušební web běží, nahraný ručně. Workflow na GitHubu ještě neběželo |
| 5 | Web funkčně kompletní | Nový web umí všechno, co starý, a TODO pro web je hotové | Z větší části hotovo ve větvi, zbytek je v bodech níže |
| 6 | Spuštění | Na valasskenebe.cz běží nový web | TODO, postup je připravený |
| 7 | Framework pro další weby | Nový web jde založit přes `krizky init` podle návodu, bez kopírování z Valašského nebe | Rozpracováno |

### 1. Úklid stavu

- [~] Šablony a `style.css` jsou přímo ve webu, žádný symlink do frameworku nezůstal. Platí novější `style.css`.
- [~] Letní práce ve `valasske_nebe_ng` je commitnutá po logických celcích.
- [ ] **Zapsat hranici framework × web tam, kde ji čtou agenti, kteří kód píšou.** Dnes ji zná jen skill `review-consistency` (`checks/api-boundaries.md`), a to jen pro pluginy:
  - `docs/guidelines/`: nová sdílená guideline,
  - `CLAUDE.md` core a všech pluginů: odkaz na ni v sekci Pravidla projektu,
  - `valasske_nebe_ng/CLAUDE.md`: role webu a postup, když web potřebuje změnu frameworku,
  - skill `review-consistency`: kontrolu rozšířit i na core.
- [ ] **Design manuál a podklady k návrhu** přesunout do `valasske_nebe_ng/design/` a doplnit `design/README.md` s popisem, odkud manuál pochází a co který soubor je. Zdroje manuálu:
  - projekt v Claude Design: https://claude.ai/design/p/682f8b89-8b5e-4be0-a2ec-f7e049f2eaef?file=uploads%2Fmanual.html&via=share
  - konverzace: https://claude.ai/share/9334ef70-14a6-4682-bf9d-11c376e6dec2

  Podklady dnes v core (vybrat platnou verzi, zbytek do archivu nebo smazat):
  - manuál ve třech podobách (stav zjištěný 2026-11-15):
    - `temp/manual.html` (17. 7., 76 KB) je shodný s `tmp/design_manual/uploads/manual.html`. Jde nejspíš o výchozí podklad nahraný do Claude Design.
    - `tmp/design_manual/Valašské nebe - Design manuál (standalone).html` (14. 8. 08:17, 808 KB) je export z Claude Design. Vedle něj jsou `uploads/` se dvěma screenshoty a `.thumbnail`.
    - `tmp/design_manual.html` (14. 8. 08:25, 826 KB) má stejný titulek, je o 8 minut novější a mírně větší. **Pravděpodobně jde o nejaktuálnější verzi.** Před smazáním ostatních ověřit s uživatelem, případně proti projektu v Claude Design.
  - `temp/fonts.css`,
  - návrhy: `tmp/filtrovani-mist-navrh.md`, `tmp/filtrovani.png`, `tmp/Redesign filtrovací dimenze.zip`, `tmp/kategorie-socha.html`, `tmp/socky.png`, `temp/ukazka_01.html` a `temp/ukazka_02.html`.
- [ ] Zbytek `krizky/temp/` a `krizky/tmp/` roztřídit:
  - patří webu, který už má vlastní novější verze: `temp/config.yaml`, `temp/data.db`, `temp/templates/`, `temp/style.css`, `temp/transforms/`, `tmp/style.css`, `tmp/focal_points.json`, `tmp/site.js`,
  - archiv starého webu: `temp/predchozi_projekt/`, `temp/fotky/`,
  - zastaralé: `tmp/implement-review/`, `tmp/skills/` (staré verze skillů), `tmp/pyproject.toml`.

  Cíl: v `krizky/` nezůstane nic, co patří Valašskému nebi.
- [ ] `work/OVERVIEW.md`: zavřít zastaralé řádky („Review konzistence“ IN PROGRESS, fáze 5 Photos, fáze 6).
- [ ] `TODO.md`: platné položky jsou přenesené sem, soubor zrušit nebo nechat jen jako archiv.

### 2. Web na aktuálním core

- [~] Web běží na core 0.3.0 a pluginech z `main` na GitHubu (`uv.lock`), šablony a config odpovídají změnám v pluginech.
- [~] `scripts/verify`: testy, sestavení webu z commitnutých dat a kontrola odkazů.
- [~] `CLAUDE.md` webu (42a4078), schválil uživatel.
- [ ] Příprava pro swarm: `.claude/settings.json` a ruleset na `main`.

### 3. Blockery z revize (`reports/2026-11-14-2156/`)

- [~] Swarm „web“: `og:site_name` s vykresleným titulkem (share), `optimizer` místo `optimalizator` (web, core).
- [ ] Swarm „docs“: `docs/plugins.md` (chybí `inject_*`, obrácené pořadí hooků, neexistující `JsonExportPlugin`), README core a filters (`paginate_by`).
- [~] `CLAUDE.md` core uváděl neexistující sloupec `record.row_number`. Opravené ve větvi `docs/claude-md-fotky` (bf0a907), schválil uživatel.
- [ ] Swarm „hranice“: dostat z frameworku data a vzhled Valašského nebe (stav 2026-11-15):
  - krizky-map: výchozí střed `[49.4, 17.95]` a zoom 9 (`plugin.py:206`, `map.js:110`). Barva markeru `#850000`, která je `--brand` webu (`plugin.py:175`, `map.js:267`, `map.css:105`, `:137`).
  - krizky-map `map.css`: používá tokeny webu (`--ink`, `--muted`, `--hairline`, `--surface`, `--surface-2`, `--radius`, `--s3`–`--s5`, `--mono`). Jako fallbacky má přesně barvy palety Valašského nebe.
  - krizky-share `share.css`: stejné tokeny webu, tentokrát bez fallbacků, takže na jiném webu widget nemá barvy. README to přiznává: „CSS vychází z tokenů projektu Valašské nebe“.
  - **Rozhodnout:** každý plugin bude mít vlastní prefixované proměnné (např. `--krizky-map-ink`) s neutrálními výchozími hodnotami a web si je ve svém CSS namapuje na svoje tokeny. Nebo zavedeme sdílenou sadu obecných tokenů `--krizky-*` pro všechny pluginy.
  - Příklady v dokumentaci: README share (`valasskenebe.cz`, `@valasskenebe`), README map (`valassko.geojson`). Jako příklady jsou přípustné, ale lepší je `example.com`.
  - Core: v kódu nic, jen příklady v `CLAUDE.md` a `docs/sources.md` používají jména z webu (`vsechna_mista`, `tables.typy`). Nízká priorita.

### 4. Nasazovací pipeline

Starý web (`../valasske_nebe/.github/workflows/update.yml`):
- běží po každém push a každých 6 hodin,
- stáhne tabulky a metadata fotek a změny pozná přes `git diff`,
- fotky zpracuje a nahraje do R2,
- HTML commitne do `docs/`.

- [~] Workflow `web.yml` ve webu: čerstvá data, testy, sestavení a nahrání. Výchozí stav nic nenahrává. Postup je v `NASAZENI.md` webu.
- [~] Zkušební sestavení pro jinou adresu, bez indexování (`scripts/build_zkusebni.py`). Nahrané na https://nova.valasskenebe.cz (1. 1. 2027, verze webu 7259dc6).
- [ ] První běh workflow na GitHubu.
- [ ] **Rozhodnout:** orchestraci (stáhnout, poznat změny, zpracovat fotky, build) dělá jeden příkaz `krizky build` v core, nebo ji každý web skládá v YAML workflow sám. Web ji zatím skládá ve workflow. Viz PLAN.md, část o kompletním buildu.

### 5. Web funkčně kompletní

- [~] Obsah a adresy všech 644 míst odpovídají ostrému webu.
- [~] Panel filtrů jen s JS (`data-filter-js-only`), mapa a ovládání mapy se bez JS nezobrazí.
- [~] Chování, které se od ostrého webu lišilo omylem: kolečko myši nad mapou, zvýraznění špendlíku, načtení mapy na detailu až při dorolování, velikosti fotek na kartách z filtru, menu a lightbox.
- [~] Místa poblíž: nejvýš 10 do 1000 m (rozhodnutí uživatele z 1. 1. 2027).
- [~] Filtr obcí se dvěma úrovněmi, celá obec ukáže i místa ze svých částí (rozhodnutí uživatele z 1. 1. 2027).
- [~] Našeptávač k hledání v hlavičce.
- [~] Vzhled (rozhodnutí uživatele z 1. 1. 2027): kategorie a období všude v pořadí řádků tabulky, shluky na mapě jednou barvou, nadpis „Období X“, literatura na detailu místa, tlačítko „Prohlédnout mapu“ vyplněné červeně.
- [ ] Další body na mapě. Body z OpenStreetMap se teď nedoplňují (rozhodnutí uživatele z 1. 1. 2027), uživatel zvažuje data z katastru.
- [ ] Editor výřezů fotek. Je jen na starém webu, po jeho vypnutí bude potřeba náhrada.
- [ ] Detail: klik na GPS zkopíruje souřadnice do schránky.
- [ ] `sitemap.xml` a `robots.txt` (PLAN.md › Nedodělky).

### 6. Spuštění

- [ ] Uživatel rozhodne, kde ostrý web poběží. Srovnání možností je v `NASAZENI.md` webu.
- [ ] Doplnit na R2 chybějící varianty fotek `_big`. Soubory se kopírují, nepřejmenovávají, starý web používá jména bez `_big`. Do té doby je web nahrazuje sám.
- [ ] Zkouška zkušebního webu na skutečném telefonu a tabletu, v Safari a Firefoxu.
- [ ] Přepnout doménu na nový web a starý workflow vypnout.

### 7. Framework pro další weby

- [x] Revize obecnosti na cizích datech: [reports/2026-12-31-obecnost](reports/2026-12-31-obecnost/revize-obecnosti.md). Tiché chyby v core a adresy v adresářích u mapy a filtrů jsou opravené, zbytek je v zásobníku.
- [x] `krizky init` vytvoří malý hotový web, který projde `validate` i `build site`. Test této cesty je v `tests/test_scaffold.py`.
- [x] Průvodce pro neprogramátory (`docs/pruvodce/`): kapitoly od „Začínáme“ po potíže, slovníček a ukázka na Valašském nebi.
- [ ] Průvodce: návod na automatické sestavení a nasazení přes workflow.
- [ ] Návrh pluginu s hotovými šablonami, kterému stačí data a konfigurace. Nejdřív jen návrh, rozhodne uživatel.
- [ ] Zásobník níže a nová revize konzistence.

## Zásobník

Bereme jen to, co blokuje některý krok výše. Novou revizi konzistence pouštíme až po kroku 6.

### Z revize konzistence

Nálezy recommended a nice-to-have (`reports/2026-11-14-2156/summary.md`), návrhy v `proposals/` a guidelines k revizi.

### Z review větví z 1. 1. 2027

- krizky-map: po několika rychlých kliknutích na filtry je mapa špatně přiblížená (26 z 33 bodů ve výřezu). Starší chyba. Příčinou je nejspíš `fitBounds` během běžící animace, neověřeno.
- krizky-filters: když se fotka na kartě z filtru nenačte, `filters.js` jí nastaví `hidden`. Web se stylem `img{display:block}` ho přebije a zůstane vidět ikona rozbitého obrázku. Valašské nebe to má opravené ve svém stylu, jinému webu by to měl vyřešit plugin nebo aspoň zmínit `docs/card-template.md`.
- `krizky init`: tabulku ve windows-1250 se znaky mimo češtinu (například „ľ“ nebo „ä“) převod odmítne s návodem, jak ji uložit. Od jiného kódování ji spolehlivě nepozná.
- krizky-photos: poškozený JSON v `sources/photos` skončí tracebackem místo rady spustit `krizky fetch photos`. Na R2 se přitom nic nezmění.
- krizky-photos: pojistka hlídá mazání fotek, ne přepis. Jiná složka na Drive se stejnými čísly fotky přepíše bez zastavení.
- krizky-photos: postupný úbytek projde, když mezi dvěma běhy nezmizí víc fotek, než dovolí hranice (nejvýš 20).
- krizky-photos: `krizky build photos --dry-run` bez proměnné `CF_BUCKET_NAME` vypíše u každé fotky `CHYBA`, i když se k R2 vůbec nepřipojuje. `_process_photo` čte název bucketu dřív, než zjistí, že jde o zkoušku.

### Nápady uživatele z 1. 1. 2027

- **Autor a datum jednotlivé fotky.** Fotky u záznamu většinou pořídil jeden člověk, výjimky by šly zapsat do zvláštního listu: soubor fotky, autor, datum. Převod by měl ohlásit soubor, který neexistuje. Rozhodnout, jestli to patří do krizky-photos, nebo si to řeší každý web sám. List by se odkazoval na číslo řádku v názvu fotky, souvisí proto s R6.
- **Přehled zdrojů dat.** Jedna stránka dokumentace o všem, z čeho krizky umí číst: hlavní tabulka, pomocné tabulky a listy, Google Dokumenty, fotky na Google Disku, místní CSV. U každého k čemu je, kdy ho použít, kdo ho upravuje, jestli je povinný a příklad. Dnes je to rozdělené mezi `docs/sources.md` a několik stránek průvodce.
- **Dokumentace pro netechnické čtenáře.** Píšeme hlavně pro lidi z muzeí a spolků, technické detaily patří až k popisu konfigurace. Průvodce takhle psaný je. Zbývá posunout ukázku Valašské nebe v seznamu kapitol dopředu a dát průvodce přečíst někomu z cílové skupiny.
- **Pokročilejší práce s Google Tabulkami.** Doplnit do průvodce: výběr z hodnot ve zvláštním listu, výběr jedné nebo více hodnot, ukotvená hlavička, barevné zvýraznění řádků podmíněným formátováním.

### Z revize obecnosti: rozhodne uživatel

Podrobnosti a doporučení jsou v [revizi](reports/2026-12-31-obecnost/revize-obecnosti.md), část D.

- **R1. Více druhů záznamů na jednom webu.** Stránky dnes umí jen tabulka s `main: true`. Podle revize nejcennější krok k obecnosti.
- **R2. Web v podadresáři**, například `uzivatel.github.io/repo/`.
- **R3. Jiné zdroje než Google**, hlavně místní CSV a místní fotky. Hotová SQLite už funguje.
- **R4. Automatické slugy.**
- **R5. Mazání starých stránek z výstupu** (A9).
- **R6. Trvalé ID záznamu a adresy** (C1, C2). Web zatím chrání jen kontrola, která při posunu čísel řádků zastaví sestavení.
- **R7. Jazyk textů v pluginech.** S tím souvisí jazyk příkazů: `krizky init` mluví česky, ostatní anglicky.

### Z revize obecnosti: ostatní nehotové body

- Core: proměnné `page_url` a `list_url` v šabloně, tedy i adresa výpisu bez čísla stránky pro mapu a canonical (B8). Čeká na ně i adresa filtrů na stránkách kategorií (A13).
- Core: srozumitelná chyba, když chybí sloupec `_slug` (B6), kontrola práva ke spuštění skriptu ve `validate` (B11), `skip_rows` podle řádků CSV (B12), vypnutí převodu textu na JSON (A10).
- krizky-filters: slugy více hodnot zapsané jako seznam (A14).
- krizky-photos: vzor názvu souboru v konfiguraci (B4). Přeskočené soubory se už vypisují.
- Všechny pluginy: volitelný seznam `plugins:` v konfiguraci, nainstalovaný plugin je dnes vždy zapnutý (C4).

## Pravidla

- Jedna session = jedna věc ze sekce **Teď**. Na konci session přepiš **Teď** a odškrtni hotové body.
- Detaily, které se objeví cestou, jdou do zásobníku, ne do aktuálního kroku.
