# Stránky a výpisy

Jaké má web stránky, určuje část `pages` v souboru `config.yaml`. Jak vypadají, určují **šablony** ve složce `templates`. Šablona je předloha stránky s prázdnými místy, do kterých krizky doplní údaje z tabulky. Funguje podobně jako hromadná korespondence.

## Tři druhy stránek

Ukázkový web má po jednom od každého:

```yaml
  pages:
    uvod:
      path: /index.html
      template: seznam.html

    typ:
      category: typ
      path: "/typ-{{ category.slug }}.html"
      title: "{{ category.value | capitalize }}"
      template: seznam.html

    detail:
      detail: true
      path: "/{{ record.slug }}.html"
      title: "{{ record.nazev }}"
      description: "{{ record.popis }}"
      template: detail.html
```

| Druh | Jak se pozná | Co vznikne |
|---|---|---|
| obyčejná stránka | nemá `category` ani `detail` | jedna stránka, v ukázce seznam všech studánek |
| stránka skupiny | `category: typ` | jedna stránka pro každý typ: studánky, prameny, studny |
| stránka záznamu | `detail: true` | jedna stránka pro každou studánku |

U každé stránky nastavíte:

- `path`: adresu. Musí začínat lomítkem a každá stránka ji musí mít jinou.
- `title`: název, který se ukáže na záložce prohlížeče a ve vyhledávači.
- `description`: krátký popis pro vyhledávače.
- `template`: šablonu.

Slova `uvod`, `typ` a `detail` jsou jen jména, můžete si zvolit vlastní. Dvojité složené závorky znamenají „sem doplň hodnotu“.

## Stránka pro každou obec

Typy už svoje stránky mají. Obce je dostanou stejně. Do části `pages` přidejte:

```yaml
    obec:
      category: obec
      path: "/obec-{{ category.slug }}.html"
      title: "{{ category.value }}"
      template: seznam.html
```

V šabloně `templates/detail.html` pak z názvu obce udělejte odkaz. Nahraďte `{{ record.obec }}` tímto:

```jinja
<a href="/obec-{{ record.obec_slug }}.html">{{ record.obec }}</a>
```

Po sestavení přibudou stránky `obec-brezina.html`, `obec-dolni-lhotka.html` a `obec-horni-lhotka.html`.

`obec_slug` je název obce upravený do adresy, bez háčků a mezer. Připravuje ho skript `transforms/tabulka.py` ze sloupců v seznamu `ADRESY`. Pro jiný sloupec ho tam musíte doplnit, například `"kraj": "kraj_slug"`.

## Jen vybrané záznamy

Stránka se třemi nejvydatnějšími studánkami:

```yaml
    nejvydatnejsi:
      path: /nejvydatnejsi.html
      title: Nejvydatnější studánky
      template: seznam.html
      query:
        condition: "vydatnost >= 6"
        order_by: vydatnost
        ordering: desc
        limit: 3
```

- `condition` je podmínka. Porovnávat můžete i texty: `"obec = 'Březina'"`, víc podmínek spojí slovo `and`.
- `order_by` je sloupec, podle kterého se řadí, `ordering: desc` řadí od největšího.
- `limit` je nejvyšší počet záznamů.

Použít můžete jen některé z nich.

## Řazení celého webu

O pořadí rozhoduje řádek `order_by` v části `site`. Hodnota `rowid` znamená pořadí jako v tabulce. Chcete-li řadit podle abecedy, přepište ji na `slug`:

```yaml
  order_by: slug
```

Proč ne `nazev`? Písmena s háčkem by skončila až za písmenem Z. Sloupec `slug` je název bez háčků a čárek, proto bude Čertova studánka tam, kde ji čekáte. Abeceda to přesto úplně česká není, `ch` řadí k písmenu C.

## Rozdělení na víc stran

Když je záznamů hodně, rozdělte výpisy na strany. Do části `site` přidejte třeba pod `order_by`:

```yaml
  paginate_by: 4
```

Do `templates/seznam.html` vložte pod seznam karet, tedy před `{% endblock %}`, odkazy na další strany:

```jinja
  {% if pagination.paginated %}
    <p>
      {% if pagination.has_prev %}<a href="{{ pagination.prev_url }}">Předchozí</a>{% endif %}
      Strana {{ pagination.page }} z {{ pagination.total_pages }}
      {% if pagination.has_next %}<a href="{{ pagination.next_url }}">Další</a>{% endif %}
    </p>
  {% endif %}
```

Druhá strana úvodu bude mít adresu `/index-2.html`. Kdybyste odkazy do šablony nedali, návštěvníci by se k dalším studánkám nedostali.

## Odkazy v záhlaví

Záhlaví je společné pro všechny stránky v šabloně `templates/zaklad.html`. Najděte řádek `<header>` a nahraďte ho tímto:

```jinja
  <header>
    <a href="/">{{ site.title }}</a>
    <nav>
      <a href="{{ page_urls.nejvydatnejsi }}">Nejvydatnější</a>
    </nav>
  </header>
```

`page_urls.nejvydatnejsi` je adresa stránky, která se v `config.yaml` jmenuje `nejvydatnejsi`. Když jí změníte `path`, odkaz se opraví sám.

Na konec souboru `assets/css/style.css` přidejte vzhled:

```css
nav { float: right; }
nav a { margin-left: 16px; }
```

## Jak číst šablonu

Šablony jsou psané v HTML, jazyce webových stránek, a doplněné značkami pro krizky. Stačí poznat tyhle:

| Zápis | Co znamená |
|---|---|
| `{{ record.nazev }}` | vlož název studánky |
| `{% if record.popis %} … {% endif %}` | ukaž to jen tehdy, když je popis vyplněný |
| `{% for record in filtered %} … {% endfor %}` | zopakuj to pro každou studánku na této stránce |
| `{% include "karta.html" %}` | vlož obsah jiné šablony |
| `{% extends "zaklad.html" %}` | použij společný základ se záhlavím a patičkou |
| `{% block obsah %} … {% endblock %}` | tohle patří do prostřední části základu |

Těmto značkám rozumí i nástroje a návody pro šablony [Jinja](https://jinja.palletsprojects.com/en/stable/templates/), krizky používá právě je. Všechny údaje, které můžete vložit, vypisuje [README](../../README.md#kontext-šablon).

## Na co si dát pozor

- **Staré stránky ve složce `web` zůstávají.** Když stránku zrušíte nebo studánku přejmenujete, původní soubor krizky nesmaže. Čas od času složku `web` smažte a web sestavte znovu.
- **Dvě stránky se stejnou adresou** sestavení zastaví a krizky napíše, které to jsou.
- **Vlastní stránky mají jen záznamy z hlavní tabulky**, té s `main: true`.
