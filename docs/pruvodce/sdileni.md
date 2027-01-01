# Sdílení

Doplněk krizky-share dělá dvě věci:

- přidá na stránku **tlačítka**, kterými ji návštěvník pošle přes Facebook nebo WhatsApp,
- přidá do stránky **skryté údaje pro náhled**. Díky nim se u odkazu v příspěvku ukáže název, popis a případně fotka.

## Krok za krokem

1. **Povolte doplněk.** V souboru `pyproject.toml` smažte znak `#` na začátku dvou řádků s `krizky-share`, stejně jako u [mapy](mapa.md#příprava).

2. **Zkontrolujte adresu webu.** V `config.yaml` musí být u `base_url` skutečná adresa, například `https://studanky.cz`. Z ní se skládají odkazy, které se sdílejí.

3. **Vyberte sítě.** Do části `site`, nad řádek `pages:`, přidejte:

   ```yaml
     share:
       networks: [facebook, whatsapp]
   ```

   Na výběr jsou `facebook`, `whatsapp`, `pinterest` a `twitter`. Pinterest se ukáže jen na stránkách s fotkou.

4. **Upravte šablonu** `templates/detail.html`. Pod první řádek vložte:

   ```jinja
   {% from "_share.html" import share_meta, share_buttons with context %}

   {% block hlavicka %}
     {{ share_meta(absolute_url("/" ~ record.slug ~ ".html"), record.nazev, description=record.popis, type="article") }}
   {% endblock %}
   ```

   a nad poslední `{% endblock %}` tlačítka:

   ```jinja
     {{ share_buttons(absolute_url("/" ~ record.slug ~ ".html"), record.nazev) }}
   ```

5. Na konec `assets/css/style.css` přidejte mezeru nad tlačítky:

   ```css
   .share { margin-top: 24px; }
   ```

6. Sestavte web příkazem `uv run krizky build site`. Tlačítka najdete na stránce každé studánky:

![Stránka studánky s mapou a tlačítky pro sdílení](obrazky/detail.png)

Mapu na obrázku přidává jiný doplněk, [krizky-map](mapa.md). Na telefonu je místo ikon jedno tlačítko, které otevře nabídku sdílení v systému.

## Na co si dát pozor

- **Náhled vyzkoušíte až na zveřejněném webu.** Facebook a ostatní si stránku stahují ze svých serverů a na váš počítač nevidí.
- **Sítě si náhled pamatují.** Když změníte popis, starý se může ještě nějakou dobu ukazovat.

Náhled s fotkou a údaje pro vyhledávače popisuje [dokumentace krizky-share](https://github.com/msgre/krizky-share).
