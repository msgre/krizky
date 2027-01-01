# Filtry a hledání

Návštěvník si nad seznamem vybere, co ho zajímá: jen prameny, jen Březinu, vydatnost od 5 litrů. Seznam se změní hned, bez načítání nové stránky. Výběr se zapíše do adresy, takže ho jde poslat kamarádovi.

![Seznam studánek, ve kterém jsou vybrané jen prameny](obrazky/filtry.png)

Mapu nad filtry přidává jiný doplněk, [krizky-map](mapa.md).

## Krok za krokem

1. **Povolte doplněk.** V souboru `pyproject.toml` smažte znak `#` na začátku dvou řádků s `krizky-filters`, stejně jako u [mapy](mapa.md#příprava).

2. **Nastavte filtry.** V `config.yaml` upravte stránku `uvod`:

   ```yaml
       uvod:
         path: /index.html
         template: uvod.html
         filters:
           card_template: karta.html
           fields: [slug, nazev, obec, obec_slug, typ, typ_slug, vydatnost, popis]
           facets: true
           dimensions:
             typ:
               label: Typ
               type: multiselect
             obec:
               label: Obec
               type: multiselect
             vydatnost:
               label: Vydatnost
               type: range
               unit: l/min
             hledat:
               label: Hledat
               type: text
               search_fields: [nazev, popis]
   ```

   - `dimensions` je seznam filtrů. Co znamenají jednotlivé typy, říká tabulka níže.
   - `fields` je seznam sloupců, které filtry a karta potřebují. Když tu některý chybí, filtr nad ním nenajde nic.
   - `facets: true` schová možnosti, které by k dosavadnímu výběru nic nenašly.

3. **Vytvořte šablonu** `templates/uvod.html`:

   ```jinja
   {% extends "zaklad.html" %}

   {% block obsah %}
     <h1>{{ site.page_title }}</h1>
     {% include "_filter_widget.html" %}
     <div class="karty" data-filter-grid>
       {% for record in filtered %}
         {% include "karta.html" %}
       {% endfor %}
     </div>
     {% include "_filter_card_template.html" %}
   {% endblock %}
   ```

4. **Označte místa na kartě.** Filtry karty skládají přímo v prohlížeči a musí vědět, kam který údaj patří. Obsah souboru `templates/karta.html` nahraďte tímto:

   ```jinja
   <a class="karta" href="/{{ record.slug }}.html" data-field="slug" data-href-pattern="/{value}.html">
     <h2 data-field="nazev">{{ record.nazev }}</h2>
     <p data-field="obec">{{ record.obec }}</p>
   </a>
   ```

   Když na kartu přidáte další sloupec, dejte mu také `data-field` a připište ho do `fields`.

5. **Srovnejte vzhled.** Na konec `assets/css/style.css` přidejte:

   ```css
   .filter-widget { align-items: flex-start; margin: 24px 0; }
   .filter-dimensions { display: flex; flex-wrap: wrap; gap: 16px 32px; }
   .filter-widget input { padding: 6px 10px; border: 1px solid var(--linka); border-radius: 6px; font: inherit; }
   ```

6. Sestavte web příkazem `uv run krizky build site` a obnovte úvodní stránku.

## Typy filtrů

| `type` | Co návštěvník uvidí | Hodí se pro |
|---|---|---|
| `select` | tlačítka, vybrat jde jedno | typ, období |
| `multiselect` | tlačítka, vybrat jich jde víc | obec, štítky |
| `range` | dvě políčka od a do | číselný sloupec: cena, výška, vydatnost |
| `text` | políčko pro hledání | název, popis |

Víc hodnot v jednom filtru se sčítá, pramen nebo studna. Různé filtry se kombinují, pramen a zároveň v Březině. Hledání nerozlišuje velká písmena ani háčky, `certova` najde Čertovu studánku.

## Filtry a seznam na víc stran

Když máte zapnuté [rozdělení na víc stran](stranky.md#rozdělení-na-víc-stran), patří odkazy na strany i do šablony `templates/uvod.html`. Vložte je za seznam karet, pod `</div>`:

```jinja
  <div data-static-pagination>
    {% if pagination.paginated %}
      {% if pagination.has_prev %}<a href="{{ pagination.prev_url }}">Předchozí</a>{% endif %}
      Strana {{ pagination.page }} z {{ pagination.total_pages }}
      {% if pagination.has_next %}<a href="{{ pagination.next_url }}">Další</a>{% endif %}
    {% endif %}
  </div>
  <div data-filter-pagination></div>
```

První část uvidí návštěvníci bez JavaScriptu. Druhou naplní filtry samy, podle toho, kolik stran zbylo po výběru.

Čísla stran srovnáte do řádku tímhle na konci `assets/css/style.css`:

```css
.pagination { margin: 16px 0; }
.pagination, .page-list { display: flex; gap: 12px; }
.page-list { margin: 0; padding: 0; list-style: none; }
```

## Na co si dát pozor

- **Ke každému filtru s tlačítky patří sloupec s koncovkou `_slug`**, tedy `typ_slug` k `typ`. V ukázce ho připravuje seznam `ADRESY` ve skriptu `transforms/tabulka.py`, viz [Tabulky](tabulky.md#převod-a-kontrola-dat).
- **Bez JavaScriptu** zůstanou z filtrů odkazy na stránky skupin, pokud je máte. Ukázkový web má stránky typů. Hledání a rozsah bez JavaScriptu nejsou.
- **Sloupce uvedené ve `fields` jsou veřejné.** Prohlížeč je stahuje jako data, i když je karta neukazuje.

Řazení výsledků, vlastní vzhled a štítky, kterých má záznam víc, popisuje [dokumentace krizky-filters](https://github.com/msgre/krizky-filters).
