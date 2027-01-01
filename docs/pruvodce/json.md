# JSON

JSON je způsob zápisu dat, kterému rozumí programy. Doplněk krizky-json uloží vedle stránky ještě soubor se stejnými údaji, jen bez vzhledu. Pro samotný web ho nepotřebujete. Hodí se, když chce vaše data použít někdo jiný: mobilní aplikace, web obce nebo student pro svou práci.

## Krok za krokem

1. **Přidejte doplněk.** V ukázkovém projektu připravený není, do souboru `pyproject.toml` proto připište dva řádky. Do seznamu `dependencies`:

   ```toml
       "krizky-json",
   ```

   a do části `[tool.uv.sources]`:

   ```toml
   krizky-json = { git = "https://github.com/msgre/krizky-json" }
   ```

2. **Vyberte stránku a sloupce.** V `config.yaml` přidejte ke stránce `uvod`:

   ```yaml
         json:
           fields: [slug, nazev, obec, typ]
           pretty: true
   ```

   `pretty: true` data zalomí do řádků, aby se dala číst.

3. Sestavte web příkazem `uv run krizky build site`. Ve složce `web/jsons` vznikne soubor `index.json`:

   ```json
   [
     {
       "nazev": "U Tří buků",
       "obec": "Horní Lhotka",
       "typ": "studánka",
       "slug": "u-tri-buku"
     },
   ```

   a tak dál pro každou studánku. Na webu bude mít adresu `/jsons/index.json`.

Soubor se jmenuje podle stránky. Obyčejná stránka a stránka skupiny mají v jednom souboru všechny své záznamy, i když je výpis rozdělený na strany. U stránky záznamu vznikne soubor pro každý zvlášť.

## Na co si dát pozor

**Vyjmenujte sloupce ve `fields`.** Bez toho se uloží všechny, i ty, které na webu neukazujete.
