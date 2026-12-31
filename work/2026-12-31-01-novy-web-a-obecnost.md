# Nový web na krizky a revize obecnosti (2026-12-31 a 2027-01-01)

## Cíl

1. Dostat novou verzi valasskenebe.cz na aktuální core a pluginy, dorovnat ji s ostrým webem a připravit nasazení.
2. Zjistit, kde krizky počítá s konkrétním tvarem dat nebo způsobem práce, a opravit, co nevyžaduje rozhodnutí uživatele.

Pracovaly tři session: koordinátor, implementátor a reviewer. Swarm se nepoužil. Nic se nepushovalo, všechno je v lokálních větvích.

## Větve

Stav k 1. 1. 2027. Pushuje uživatel, v pořadí tabulky. Každá větev obsahuje i předchozí větve svého repozitáře, pokud není uvedeno jinak.

| Pořadí | Repozitář | Větev | Obsah | Review |
|---|---|---|---|---|
| 1 | krizky-share | `fix/og-site-name` (c9c8dc9) | `og:site_name` s vykresleným titulkem | schváleno |
| 1 | krizky-map | `feat/map-focus-a-dotyk` (4984841) | mapa na dalších stránkách výpisu, odkaz na místo ve velké mapě, dotyková vrstva | schváleno |
| 1 | valasske_nebe_ng | `web/dorovnani` (b1f181b) | celý nový web, zatím neslučovat do `main` | schváleno |
| 2 | krizky | `fix/transformace-a-promenne` (36179e8) | proměnné až při použití, převod nad kopií databáze | schváleno |
| 2 | krizky | `fix/tiche-chyby` (bc27159) | tiché chyby při sestavení, verze 0.3.0 | čeká |
| 2 | krizky-map | `fix/obecnost` (387539f) | adresáře, odkaz na detail, jména sloupců | čeká |
| 2 | krizky-filters | `fix/obecnost` (0c70cc2) | adresáře, podmínka stránky v nabídce i počtech | čeká |
| 2 | krizky-share | `fix/ciselny-titulek` (714bb9a) | číselný a prázdný `site.title` | čeká |
| 2 | krizky-photos | `fix/klice-fotek` (859196d) | mezery v číslování, textové klíče, výpis přeskočených souborů | čeká |
| 2 | valasske_nebe_ng | `web/nalezy-nasazeni` (87ae889) | pojistky dat, tablet a mobil, doplněný postup nasazení | čeká |
| 3 | krizky | `fix/zamek-prevodu` (ae7c364) | jen jeden převod najednou, zápis jiného programu se neztratí | čeká |
| 3 | krizky | `feat/init-ukazka` (79553b8), nezávislá na `fix/zamek-prevodu` | `krizky init` vytvoří hotový web | čeká |
| 3 | krizky | `docs/pruvodce` z `main` | průvodce pro neprogramátory, zatím kapitola „Začínáme“ | rozpracováno |
| 3 | krizky | `docs/roadmapa-2027-01` z `main` | tenhle log, revize a roadmapa | čeká |

krizky-json se neměnil.

## Co vzniklo

### Web

- Šablony, CSS a letní změny jsou v gitu, symlinky do core zmizely.
- Core 0.2.0 a aktuální pluginy, `scripts/verify`, čerstvá data z 31. 12. 2026.
- Adresy detailů stejné jako na ostrém webu.
- Hledání v hlavičce, menu kategorií, mapa a filtry použitelné na mobilu.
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
- Nehotové body a rozhodnutí R1 až R7 jsou v zásobníku v [ROADMAP.md](../ROADMAP.md).

## Změny chování

- Core 0.3.0: přehled je v sekci `Migration:` commitu bc27159.
- krizky-map: mapa stránky v adresáři má data v `maps/<cesta>/index.geojson`. Kdo na takové stránce zadává `src` ručně, musí adresu upravit.
- krizky-filters: JSON stránky v adresáři je v `jsons/<cesta>/index-filter.json`.

## Výsledky

- `scripts/verify` končí ve všech větvích s exit 0. Nové testy oprav na předchozím kódu padají.
- Obsah všech 644 míst odpovídá ostrému webu.
- Opravy core, mapy a filtrů nemění HTML ani data Valašského nebe. Oprava fotek přidala tři dosud skryté fotky.
- Zkušební web hotelů s cizími jmény sloupců a adresami v adresářích funguje v prohlížeči včetně mapy a filtrů.
- Zápis databáze: ani po desítkách násilných ukončení nezůstala poškozená nebo napůl zapsaná.
- `krizky init` z hotového balíčku projde `validate` i `build site` bez `.env`, Google účtu, pandocu a cjpegu.

## Neověřeno

- Běh workflow na GitHubu a skutečné nahrávání na R2.
- Skutečný telefon a tablet, Safari, Firefox a čtečka obrazovky. Testovalo se v Chrome.
- Dotyková vrstva mapy: jednou po klepnutí nezmizela, ve 24 dalších pokusech ano.
- `krizky init` proti skutečné Google tabulce a instalace přímo z GitHubu.
- Linux a Windows. Zámek převodu na síťovém disku.

## Poučení

- Tiché chyby se neprojeví na datech, podle kterých framework vznikal. Zkušební web s cizími sloupci a adresami je našel rychle, část z něj proto hlídají testy.
- Porovnání celého sestaveného webu před změnou a po ní je levné a zachytí i nečekané dopady. Rozdíl v čase sestavení je potřeba vynechat.
