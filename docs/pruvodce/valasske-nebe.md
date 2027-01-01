# Ukázka: Valašské nebe

Valašské nebe mapuje kříže, kaple, boží muka a sochy na Valašsku. Je to web, na kterém se krizky vyvíjí. Ukazuje, kam se dá z ukázkových studánek dojít, a také kolik práce je potřeba přidat.

![Úvodní stránka Valašského nebe s nabídkou kategorií](obrazky/nebe-uvod.png)

Popisujeme novou podobu webu. V době psaní (leden 2027) je hotová a čeká na zveřejnění.

## V číslech

- 644 míst a 778 stránek
- 5 tabulek a 1 delší text v Google Dokumentu
- mapa, filtry podle kategorie, štítku, období a obce, hledání
- fotky ve třech formátech a několika velikostech

Všechny stránky vznikají najednou jedním příkazem ze stejných dat.

## Odkud jsou data

| Zdroj | Co v něm je |
|---|---|
| hlavní tabulka | jeden řádek pro každé místo: název, obec, příběh, souřadnice, kategorie, štítky, období |
| tabulka kategorií | popisy pro kříže, kaple, sochy a další |
| tabulka období | názvy období a jejich popisy |
| tabulka štítků | popisy štítků |
| tabulka krátkých textů | věty, které se na webu opakují, aby šly měnit bez zásahu do šablon |
| dokument | stránka o projektu |
| složka na Google Disku | fotky pojmenované podle čísla řádku |

Je to stejný princip jako u studánek: [jedna hlavní tabulka a k ní tabulky s popisy](tabulky.md#druhá-tabulka).

## Co je z krizky

| Část webu | Čím je udělaná |
|---|---|
| stránky míst, kategorií, období a štítků | [stránky a výpisy](stranky.md) |
| stránka o projektu | [texty z dokumentů](texty.md) |
| mapy a tmavá plocha kolem Valašska | [krizky-map](mapa.md) |
| výběr podle kategorie, štítku, období a obce, hledání | [krizky-filters](filtry.md) |
| zmenšené fotky a správné výřezy | [krizky-photos](fotky.md) |
| tlačítka pro sdílení a náhledy odkazů | [krizky-share](sdileni.md) |
| data pro jiné programy | [krizky-json](json.md) |

![Mapa 644 míst, okolí Valašska je ztmavené](obrazky/nebe-mapa.png)

Když návštěvník něco vybere nebo vyhledá, změní se seznam i mapa nad ním:

![Stránka všech míst po hledání slova zubří: 21 z 644 míst na mapě i v seznamu](obrazky/nebe-filtry.png)

## Co si web dodává sám

Tohle v krizky nenajdete a u vlastního webu byste to museli udělat také:

- **Vzhled.** Barvy, písma, ikony kategorií, rozložení stránek. Je to největší část práce: přes dvacet šablon a vlastní styly.
- **Kontrolu dat.** Skripty hlídají, jestli souřadnice dávají smysl, jestli někdo nenapsal stejný štítek dvěma způsoby a jestli z tabulky nezmizelo podezřele moc míst.
- **Místa v okolí.** Na stránce každého místa jsou odkazy na nejbližší další. Počítá je vlastní dotaz do databáze.
- **Úpravu filtrů.** Místo řady tlačítek jsou rozbalovací nabídky s počty.
- **Malý vlastní doplněk** kvůli fotkám, které na úložiště nahrál ještě starý web pod jinými jmény.
- **Automatické sestavování.** Služba GitHub Actions má web v pravidelných časech sestavit a nahrát bez lidského zásahu. Zatím je připravená, ne zapnutá.

Na vzhled, skripty a dotazy je potřeba někdo, kdo umí HTML, CSS a trochu programovat. Doplňování míst do tabulky zvládne každý.

## Co si z toho vzít

- **Začněte tabulkou.** Když jsou data v pořádku, web se dá kdykoli předělat.
- **Přidávejte po jednom.** Nejdřív seznam a stránky, pak mapa, pak filtry. Fotky nakonec.
- **Mějte u záznamů vlastní číslo.** Valašské nebe spojuje fotky s místy podle čísla řádku, takže se v tabulce nesmí žádný řádek smazat ani přesunout. Vlastní sloupec s číslem, jaký mají studánky, je lepší.
