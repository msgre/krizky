# Texty z dokumentů

Do buňky tabulky se vejde pár vět. Delší text, třeba stránku „O webu“, je pohodlnější psát v Google Dokumentech. Krizky ho stáhne a vloží do stránky i s nadpisy, tučným písmem, seznamy a odkazy.

## Co je potřeba

Program [pandoc](https://pandoc.org/installing.html), který převádí dokumenty z jednoho formátu do druhého. Na Macu s [Homebrew](https://brew.sh/) ho nainstaluje příkaz `brew install pandoc`. Že funguje, ověříte takhle:

```bash
pandoc --version
```

## Krok za krokem

1. V [Google Dokumentech](https://docs.google.com) napište text. Nadpisy označte jako **Nadpis 1**, **Nadpis 2** a tak dál, ne jen větším písmem. Podle toho krizky pozná, co je nadpis.

2. Sdílení nastavte stejně jako u tabulky: **Každý, kdo má odkaz**, role **Čtenář**.

3. Z adresy dokumentu si opište `id`, dlouhý kód mezi `/d/` a `/edit`.

4. V `config.yaml` přidejte nad řádek `# Jak má web vypadat` část `docs`. Slovo `docs` má před sebou dvě mezery, stejně jako `tables`:

   ```yaml
     docs:
       o_webu:
         id: "1XyZ"
         transform: ./transforms/text.sh
         output: o_webu.md
   ```

5. Vytvořte skript `transforms/text.sh`, který dokument převede:

   ```bash
   #!/bin/bash
   set -euo pipefail

   pandoc "$1" -t markdown-smart -o "$4"
   ```

   a povolte jeho spouštění:

   ```bash
   chmod +x transforms/text.sh
   ```

6. Přidejte stránku. V `config.yaml` na konec části `pages`:

   ```yaml
       o_webu:
         path: /o-webu.html
         title: O webu
         template: o_webu.html
   ```

   a k ní šablonu `templates/o_webu.html`:

   ```jinja
   {% extends "zaklad.html" %}

   {% block obsah %}
     {{ docs.o_webu | md }}
   {% endblock %}
   ```

   Zápis `| md` převede text na stránku. Bez něj by byly vidět značky jako `**tučně**`.

7. Stáhněte data a sestavte web:

   ```bash
   uv run krizky fetch sources --transform
   uv run krizky build site
   ```

   Dokud nemáte připojenou vlastní tabulku, vypíše se i `Skipped table 'studanky' (no id)`. To je v pořádku, ukázková data zůstanou.

   Stránku najdete na adrese `/o-webu.html`. Jak na ni dát odkaz do záhlaví, popisují [Stránky a výpisy](stranky.md#odkazy-v-záhlaví).

Stejný skript poslouží i pro další dokumenty. Stačí pro každý přidat položku do části `docs`.

## Krátké formátování v tabulce

Značky pro tučné písmo a odkazy můžete psát i do buněk tabulky, třeba `Voda je **pitná**`. V šabloně pak celý řádek `<p>{{ record.popis }}</p>` nahraďte zápisem `{{ record.popis | md }}`. Tomuhle zápisu se říká [Markdown](https://www.markdownguide.org/basic-syntax/).

## Na co si dát pozor

- **Obrázky z dokumentu se nepřenesou.** Na stránce by po nich zůstal nefunkční odkaz, proto je do dokumentu nevkládejte. Obrázek uložte do složky `assets` a vložte ho přímo do šablony: `<img src="/assets/obrazek.jpg" alt="Co na něm je">`.
- **Barvy a písma z dokumentu se ztratí.** Vzhled určuje web.
- **Dokument je veřejný** pro každého, kdo zná odkaz.
