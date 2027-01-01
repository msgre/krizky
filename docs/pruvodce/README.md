# Průvodce krizky

Krizky udělá z tabulky webové stránky. Každý řádek tabulky dostane vlastní stránku a krizky k nim vytvoří seznamy, výpisy podle typu nebo obce, mapu a filtry.

Průvodce je pro lidi, kteří nejsou programátoři. Nové pojmy vysvětluje tam, kde je poprvé použije, a všechny najdete ve [slovníčku](slovnicek.md).

## Jak to funguje

Představte si spolek, který mapuje studánky. Název, obec a souřadnice každé studánky zapisuje do tabulky v Googlu, kam mají přístup všichni členové. Fotky dává do společné složky a úvodní text píše v dokumentu. Krizky tohle všechno vezme a složí z toho web.

```mermaid
flowchart LR
  tabulka["Tabulka<br>Google Tabulky"] --> krizky(["krizky"])
  texty["Delší texty<br>Google Dokumenty"] --> krizky
  fotky["Fotky<br>Google Disk"] --> krizky
  sablony["Šablony a barvy<br>soubory ve vašem počítači"] --> krizky
  krizky --> web["Hotové stránky"] --> hosting["Váš hosting"]
```

Stačí mít tabulku. Texty a fotky jsou navíc a přidáte je, kdy budete chtít.

Výsledkem jsou obyčejné soubory, kterým se říká **statický web**. Na serveru neběží žádný program ani databáze. Web je proto rychlý, levný na provoz a není v něm co napadnout přes zastaralý redakční systém.

## Pro koho je a pro koho ne

Krizky se hodí, když:

- máte seznam věcí stejného druhu: studánky, památky, stromy, rozhledny, vína, exponáty,
- údaje v tabulce doplňuje víc lidí a nikdo z nich nechce spravovat web,
- se web mění jednou za den nebo za týden, ne každou minutu.

Nehodí se, když:

- **chcete web bez úprav souborů.** Nastavení i vzhled se mění v textových souborech a web se sestavuje příkazem v terminálu. Redakční systém s klikacím prostředím krizky nemá.
- **mají návštěvníci něco posílat:** objednávky, komentáře, přihlášky. Statický web data nepřijímá.
- **máte víc druhů záznamů**, které mají mít vlastní stránky, třeba studánky i trasy. Stránky vznikají jen z jedné hlavní tabulky.
- **má web ležet ve složce**, například `obec.cz/studanky/`. Musí mít vlastní doménu nebo subdoménu, například `studanky.obec.cz`.

## Co v průvodci najdete

**[Začínáme](zaciname.md)** vás provede od prázdné složky k webu na vlastním počítači, k připojení tabulky a k nahrání na server. Začněte tady.

Další stránky můžete číst v libovolném pořadí. Každá navazuje na ukázkový web o studánkách ze „Začínáme“:

| Stránka | Co se dozvíte | Co k tomu potřebujete |
|---|---|---|
| [Tabulky](tabulky.md) | jak přidat sloupec, co se v datech kontroluje, jak použít druhou tabulku | nic navíc |
| [Stránky a výpisy](stranky.md) | jak přidat stránku, řadit, stránkovat a upravit šablonu | nic navíc |
| [Texty z dokumentů](texty.md) | jak na web dostat text z Google Dokumentů | program pandoc |
| [Mapa](mapa.md) | mapa u každého místa i mapa všech míst | doplněk krizky-map |
| [Filtry a hledání](filtry.md) | výběr podle typu, obce nebo čísla a hledání v textu | doplněk krizky-filters |
| [Fotky](fotky.md) | fotky z Google Disku ve správných velikostech | doplněk krizky-photos, účty u Googlu a Cloudflare |
| [Sdílení](sdileni.md) | tlačítka a náhledy pro sociální sítě | doplněk krizky-share |
| [JSON](json.md) | data webu pro jiné programy | doplněk krizky-json |

**[Valašské nebe](valasske-nebe.md)** ukazuje, co se dá z krizky postavit, když si s webem dáte práci. **[Časté potíže](potize.md)** otevřete, když se něco nedaří.

Podrobný technický popis je v [README](../../README.md) a ve složce [docs](..).
