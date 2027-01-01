# Nový web na krizky a revize obecnosti (2026-12-31 a 2027-01-01)

## Cíl

1. Dostat novou verzi valasskenebe.cz na aktuální core a pluginy, dorovnat ji s ostrým webem a připravit nasazení.
2. Zjistit, kde krizky počítá s konkrétním tvarem dat nebo způsobem práce, a opravit, co nevyžaduje rozhodnutí uživatele.

Pracovaly tři session: koordinátor, implementátor a reviewer. Swarm se nepoužil. Pushoval a slučoval jen uživatel.

## Větve

Stav k 1. 1. 2027 večer.

### Sloučené do `main`

Všechny prošly review. Vedle hashe větve je commit, kterým je `main` obsahuje.

| Repozitář | Větev | `main` | Obsah |
|---|---|---|---|
| krizky | `fix/tiche-chyby` (bc27159) | 590e7ee | proměnné až při použití, převod nad kopií databáze, tiché chyby při sestavení, verze 0.3.0 |
| krizky | `fix/zamek-prevodu` (68359a5) | e47b9a1 | jen jeden převod najednou, zápis jiného programu se neztratí |
| krizky | `docs/pruvodce` (d59a3df), obsahuje `feat/init-ukazka` (f0296c8) | 9acc360 | průvodce pro neprogramátory, ukázka nabízí i krizky-json. `krizky init` vytvoří hotový web, přečte i CSV z českého Excelu |
| krizky-map | `fix/chovani-mapy` (d33a9a2), obsahuje `fix/obecnost` | 6deb8af | mapa na dalších stránkách výpisu, dotyková vrstva, adresáře, odkaz na detail, jména sloupců, filtr použitý před spuštěním mapy, kolečko podle druhu mapy, mapa na detailu až při dorolování, zvýraznění špendlíku, odkaz na licenci a adresa dlaždic podle pravidel OpenStreetMap |
| krizky-filters | `fix/fotky-v-kartach` (baf7833), obsahuje `fix/obecnost` | 0a47018 | adresáře, podmínka stránky v nabídce i počtech, poslední stav filtrů pro později spuštěné skripty, varianty fotek na kartách (`data-photo-srcset`) |
| krizky-share | `fix/ciselny-titulek` (714bb9a) | a758977 | `og:site_name` s vykresleným titulkem, číselný a prázdný `site.title` |
| krizky-photos | `fix/pojistka-mazani` (a2dc8a9) | 6e53072 | mezery v číslování, textové klíče, výpis přeskočených souborů, pojistka proti hromadnému smazání fotek z R2 |

### Čekají na push

Na pořadí nezáleží.

| Repozitář | Větev | Obsah | Review |
|---|---|---|---|
| valasske_nebe_ng | `web/nalezy-nasazeni` (42a4078) | celý nový web, pojistky dat, tablet a mobil, postup nasazení, místa poblíž, filtr obcí, našeptávač, odchylky od ostrého webu, vzhled podle rozhodnutí uživatele, krizky a pluginy z GitHubu, `CLAUDE.md`. Do `main` zatím neslučovat | do 7259dc6 schváleno, pak přibyl jen `CLAUDE.md`, který schválil uživatel |
| krizky | `docs/claude-md-fotky` (bf0a907) | oprava příkladu s fotkami v `CLAUDE.md` | schválil uživatel |
| krizky | `docs/roadmapa-2027-01` | tenhle log, revize a roadmapa | do 728027f schváleno, zbytek čeká |
| krizky-map | `chore/krizky-0.3` (d1cc171) | požadavek na `krizky>=0.3` | schváleno |
| krizky-filters | `chore/krizky-0.3` (5335559) | požadavek na `krizky>=0.3` | schváleno |

krizky-json se neměnil.

## Co vzniklo

### Web

- Šablony, CSS a letní změny jsou v gitu, symlinky do core zmizely.
- Core 0.3.0 a pluginy z `main` na GitHubu, `scripts/verify`, čerstvá data z 31. 12. 2026.
- Adresy detailů stejné jako na ostrém webu.
- Hledání v hlavičce, menu kategorií, mapa a filtry použitelné na mobilu.
- Místa poblíž do 1000 m (nejvýš 10), filtr obcí se dvěma úrovněmi a našeptávač, který hledá v názvech, umístění a číslech řádků.
- Opravené odchylky od ostrého webu: mapa, karty z filtru, menu a lightbox. Seznam je v kroku 5 v [ROADMAP.md](../ROADMAP.md).
- Zkušební sestavení pro jinou adresu bez indexování, workflow a postup pro ostré nasazení (`NASAZENI.md` webu).
- Pojistky: posun čísel řádků, velký úbytek míst nebo výřezů a štítek zapsaný dvěma způsoby zastaví sestavení a řeknou, na kterém řádku je chyba nebo jak změnu potvrdit.

### Framework

- Revize obecnosti: [reports/2026-12-31-obecnost](../reports/2026-12-31-obecnost/revize-obecnosti.md), 49 pokusů na cizích datech.
- Opravené nálezy:
  - core: A1, A2, A11, A15, B1, B2, B7, B9, B10,
  - krizky-map: A3, A5, A6, A7,
  - krizky-filters: A4, A12 a část A2,
  - krizky-photos: A8, B3 a z B4 výpis přeskočených souborů.
- Navíc proti revizi: opakovaný převod data nahradí a po chybě nechá databázi, jak byla. Dva převody najednou ani zápis jiného programu už data nepoškodí.
- Z review navíc: mapa převezme filtr, i když se Leaflet načte až po filtrech, a po zrušení filtru na ní nezůstane špendlík navíc. Oprava prvního potřebuje nové krizky-map i krizky-filters.
- krizky-photos: prázdný nebo neúplný seznam z Google Drive už nesmaže fotky z R2. Velké mazání se potvrzuje přes `--confirm-delete POČET`, ručně přidané fotky se nemažou nikdy.
- Nehotové body a rozhodnutí R1 až R7 jsou v zásobníku v [ROADMAP.md](../ROADMAP.md).

## Změny chování

- Core 0.3.0: přehled je v sekci `Migration:` commitu bc27159.
- krizky-map: mapa stránky v adresáři má data v `maps/<cesta>/index.geojson`. Kdo na takové stránce zadává `src` ručně, musí adresu upravit.
- krizky-map: na stránce s `detail: true` načte Leaflet až `map.js`, když se návštěvník přiblíží k mapě. Vlastní skript tam nemůže počítat s tím, že `L` už existuje. `scroll_wheel_zoom` jde nastavit zvlášť pro `detail`, `list` a `full`, jedna hodnota platí jako dřív.
- krizky-map: dlaždice OpenStreetMap se berou z `tile.openstreetmap.org` bez subdomén.
- krizky-filters: JSON stránky v adresáři je v `jsons/<cesta>/index-filter.json`. Poslední stav filtrů je i ve `window.krizkyFilters.lastUpdate`.
- krizky-photos: `build photos` se zastaví, když je seznam z Drive prázdný nebo by smazal víc než desetinu fotek (hranice je vždy mezi 5 a 20). `fetch photos` skončí chybou místo toho, aby dobrý seznam přepsal prázdným.

## Výsledky

- `scripts/verify` končí ve všech větvích s exit 0. Nové testy oprav na předchozím kódu padají.
- Obsah všech 644 míst odpovídá ostrému webu.
- Zkušební web běží od 1. 1. 2027 na https://nova.valasskenebe.cz (verze 7259dc6). Nahrané soubory odpovídají místnímu sestavení, hledání, velká mapa a detail fungují v Chrome na šířce 1280 i 390 px.
- Přechod webu z místních verzí na verze z GitHubu změnil na všech 778 stránkách jen čas aktualizace.
- Opravy core, mapy a filtrů z revize nemění HTML ani data Valašského nebe. Oprava fotek přidala tři dosud skryté fotky.
- Karta z filtru vybere v Chrome stejný soubor fotky jako karta z šablony, nejvýš 5 z 644 míst se liší.
- Zkušební web hotelů s cizími jmény sloupců a adresami v adresářích funguje v prohlížeči včetně mapy a filtrů.
- Zápis databáze: ani po desítkách násilných ukončení nezůstala poškozená nebo napůl zapsaná.
- `krizky init` z hotového balíčku projde `validate` i `build site` bez `.env`, Google účtu, pandocu a cjpegu.

## Neověřeno

- Běh workflow na GitHubu a skutečné nahrávání na R2.
- Skutečný telefon a tablet, Safari, Firefox a čtečka obrazovky. Testovalo se v Chrome, chování mapy, lightboxu a nabídek filtrů nehlídají testy.
- Dotyková vrstva mapy: jednou po klepnutí nezmizela, ve 24 dalších pokusech ano. Příčina se v kódu nenašla. Vrstva se teď odstraňuje dřív, než se zapne ovládání mapy.
- Pojistka mazání fotek proti skutečnému R2 a Google Drive. Testy i zkouška na kopii dat webu je mají podvržené.
- CSV uložené skutečným Excelem. Zkoušel se soubor převedený do stejné podoby.
- `krizky init` proti skutečné Google tabulce a instalace přímo z GitHubu.
- Linux a Windows. Zámek převodu na síťovém disku.

## Poučení

- Tiché chyby se neprojeví na datech, podle kterých framework vznikal. Zkušební web s cizími sloupci a adresami je našel rychle, část z něj proto hlídají testy.
- Porovnání celého sestaveného webu před změnou a po ní je levné a zachytí i nečekané dopady. Rozdíl v čase sestavení je potřeba vynechat.
