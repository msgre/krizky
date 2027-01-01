# Mapa

Když má tabulka sloupce se souřadnicemi, umí krizky místa ukázat na mapě: jedno na stránce studánky, nebo všechna najednou.

![Mapa se špendlíky studánek a s panelem pro vybrané místo](obrazky/mapa.png)

Mapa je **doplněk** (anglicky plugin), samostatný kousek programu, který se ke krizky přidává, jen když ho potřebujete.

## Příprava

1. **Povolte doplněk.** V souboru `pyproject.toml` smažte znak `#` na začátku dvou řádků s `krizky-map`. Jeden je v seznamu `dependencies`, druhý v části `[tool.uv.sources]`. Mají vypadat takhle:

   ```toml
       "krizky-map",
   ```

   ```toml
   krizky-map = { git = "https://github.com/msgre/krizky-map" }
   ```

   Doplněk se nainstaluje sám při dalším spuštění krizky.

2. **Stáhněte knihovny pro mapu.** [Leaflet](https://leafletjs.com/) mapu kreslí, [markercluster](https://github.com/Leaflet/Leaflet.markercluster) spojuje blízké špendlíky do jednoho kolečka s číslem. Ve složce projektu spusťte:

   ```bash
   mkdir -p assets/leaflet
   cd assets/leaflet
   curl -LO https://unpkg.com/leaflet@1.9.4/dist/leaflet.js
   curl -LO https://unpkg.com/leaflet@1.9.4/dist/leaflet.css
   curl -LO https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js
   curl -LO https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css
   cd ../..
   ```

   Ve složce `assets/leaflet` budou čtyři soubory.

3. **Nastavte mapu.** V `config.yaml` přidejte do části `site`, nad řádek `pages:`:

   ```yaml
     map:
       tile: {provider: osm}
       markers:
         color: "#0b6a7c"
       popup:
         subtitle_field: obec
       touch_shield: true
       leaflet:
         js: /assets/leaflet/leaflet.js
         css: /assets/leaflet/leaflet.css
       markercluster:
         js: /assets/leaflet/leaflet.markercluster.js
         css: /assets/leaflet/MarkerCluster.css
   ```

   `color` je barva špendlíků a `subtitle_field` sloupec, který se ukáže v bublině pod názvem. Díky `touch_shield` jde na telefonu stránku posouvat prstem i přes mapu, ta se zapne až klepnutím.

Tím je mapa připravená, ale ještě není na žádné stránce.

## Mapa na stránce studánky

V `config.yaml` přidejte ke stránce `detail` řádek `map: true`:

```yaml
      template: detail.html
      map: true
```

V šabloně `templates/detail.html` vložte pod první řádek:

```jinja
{% from "_map.html" import map_detail with context %}
```

a tam, kde má mapa být, například nad poslední `{% endblock %}`:

```jinja
  {% if record.latitude and record.longitude %}
    {{ map_detail(record) }}
  {% endif %}
```

Studánka bez souřadnic mapu mít nebude.

## Mapa všech míst

Přidejte stránku do části `pages`:

```yaml
    mapa:
      path: /mapa.html
      title: Mapa
      template: mapa.html
      map:
        fields: [nazev, obec]
```

a vytvořte pro ni šablonu `templates/mapa.html`:

```jinja
{% extends "zaklad.html" %}
{% from "_map.html" import map_full with context %}

{% block obsah %}
  {{ map_full(filtered, height="600px", panel_label="Mapa studánek") }}
{% endblock %}
```

Sestavte web příkazem `uv run krizky build site` a otevřete `/mapa.html`. Po klepnutí na špendlík se vpravo ukáže název místa a odkaz na jeho stránku.

Mapu nad seznamem vložíte stejně, jen místo `map_full` použijete `map_list(filtered)`. I tahle stránka musí mít v `config.yaml` klíč `map`. Když na ní máte i [filtry](filtry.md), mapa ukazuje jen vybraná místa.

## Na co si dát pozor

- **Souřadnice zadávejte jako desetinná čísla**, `49.5312` a `15.9021`. `latitude` je zeměpisná šířka, v Česku 48 až 51, `longitude` délka, 12 až 19. Když je prohodíte, špendlík skončí v Jemenu.
- **Zápis s písmeny**, třeba `49.5312N`, skript odmítne a napíše, na kterém řádku je.
- **Mapový podklad se stahuje z internetu** ze serverů OpenStreetMap. Je zdarma, ale má [pravidla](https://operations.osmfoundation.org/policies/tiles/): nehodí se pro weby s velkou návštěvností a popisek „© OpenStreetMap contributors“ musí zůstat vidět.
- **Bez JavaScriptu** se místo mapy ukáže upozornění.

Všechna nastavení, například vlastní podklad nebo ikony podle typu, popisuje [dokumentace krizky-map](https://github.com/msgre/krizky-map).
