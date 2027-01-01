# Fotky

Fotka z telefonu má několik megabajtů a na webu by se načítala dlouho. Doplněk krizky-photos ji proto stáhne z Google Disku, vyrobí z ní menší verze a uloží je na úložiště, odkud je web ukazuje. Prohlížeč si sám vybere tu, která se hodí pro danou obrazovku.

Tohle je nejnáročnější část celého průvodce. Potřebujete dva další účty a trochu trpělivosti. Pokud s krizky začínáte, nechte si ji na konec.

> **Máte jen pár obrázků?** Zmenšete je ručně, uložte do složky `assets` a vložte do šablony přímo: `<img src="/assets/studanka.jpg" alt="Co na fotce je">`. Nic z této stránky nepotřebujete.

## Jak se fotky jmenují

Fotku se záznamem spojuje číslo. V ukázkové tabulce je ve sloupci `cislo`. Studánka s číslem 7 má hlavní fotku `007.jpg`, další fotky jsou `007-1.jpg` a `007-2.jpg`.

- Číslo doplňte nulami na tři místa.
- Ukládejte fotky jako JPEG.
- Soubory s jiným jménem, třeba `studánka.jpg`, krizky přeskočí a vypíše je.

**Číslo, které už jednou někdo měl, znovu nepoužívejte.** Nová studánka by dostala cizí fotky.

> Některé weby místo vlastního sloupce používají číslo řádku v tabulce. Pak se v ní nesmí žádný řádek smazat, vložit doprostřed ani přesunout, jinak se fotky posunou k cizím záznamům. Sloupec `cislo` tenhle problém nemá.

## Co je potřeba

1. **Složka na Google Disku** s fotkami. Z její adresy si opište `folder_id`, kód za `/folders/`.

2. **Servisní účet Google.** Je to účet pro program, ne pro člověka. V [Google Cloud](https://console.cloud.google.com/) založte projekt, zapněte v něm Google Drive API a vytvořte servisní účet. K němu si stáhněte klíč ve formátu JSON, popisuje to [návod od Googlu](https://developers.google.com/workspace/guides/create-credentials#service-account). Složku s fotkami potom nasdílejte na e-mail toho účtu jako **Čtenář**.

3. **Úložiště Cloudflare R2.** V [Cloudflare](https://developers.cloudflare.com/r2/) založte bucket, tedy složku na internetu, a připojte k němu [vlastní adresu](https://developers.cloudflare.com/r2/buckets/public-buckets/), třeba `fotky.studanky.cz`. Vytvořte také [přístupový klíč](https://developers.cloudflare.com/r2/api/tokens/) s právem číst a zapisovat. Do 10 GB je úložiště [zdarma](https://developers.cloudflare.com/r2/pricing/), R2 je ale potřeba v účtu nejdřív objednat.

## Nastavení

1. **Povolte doplněk.** V souboru `pyproject.toml` smažte znak `#` na začátku dvou řádků s `krizky-photos`, stejně jako u [mapy](mapa.md#příprava).

2. **Uložte přístupové údaje.** Zkopírujte soubor `.env.example` jako `.env` a doplňte do něj hodnoty:

   ```
   GDRIVE_ACCOUNT_KEY=google-klic.json
   CF_ACCOUNT_ID=...
   CF_ACCESS_KEY_ID=...
   CF_SECRET_ACCESS_KEY=...
   ```

   První je cesta ke staženému klíči od Googlu, ostatní jsou z Cloudflare.

   > **Soubor `.env` a klíč od Googlu jsou jako klíče od domu.** Nikomu je neposílejte a nedávejte je na web ani do veřejného repozitáře. Soubor `.env` ukázka před gitem chrání sama, jméno souboru s klíčem si do `.gitignore` připište.

3. **Popište fotky v `config.yaml`.** Nad řádek `# Jak má web vypadat` přidejte:

   ```yaml
     photos:
       base_url: https://fotky.studanky.cz
       source:
         type: gdrive
         folder_id: "1FoTkY"
         account_key: $GDRIVE_ACCOUNT_KEY
       destination:
         type: cloudflare
         bucket: studanky-fotky
         account_id: $CF_ACCOUNT_ID
         access_key_id: $CF_ACCESS_KEY_ID
         secret_access_key: $CF_SECRET_ACCESS_KEY
       formats:
         - {format: webp, mime: image/webp, quality: 80}
         - {format: jpg, mime: image/jpeg, quality: 80}
       sizes:
         - {name: nahled, max_width: 330}
         - {name: velka, max_width: 1600}
       contexts:
         karta:
           src: nahled
           sizes: "300px"
         detail:
           src: velka
           sizes: "(max-width: 960px) 100vw, 960px"
           lazy: false
   ```

   Hodnoty začínající dolarem si krizky vezme ze souboru `.env`. Změňte `base_url`, `folder_id` a `bucket`, zbytek můžete nechat.

   `sizes` nahoře jsou velikosti, které se vyrobí. `contexts` říkají, jak široká fotka na stránce bude, aby si prohlížeč vybral správnou.

4. **Přidejte fotky do šablony** `templates/detail.html`. Pod první řádek vložte:

   ```jinja
   {% from "_picture.html" import picture with context %}
   ```

   a pod nadpis `<h1>`:

   ```jinja
     {% set fotky = photos(record.cislo) %}
     {% if fotky.has_photos %}
       {{ picture(fotky.primary, "detail", alt=record.nazev) }}
       {% for fotka in fotky.additional %}
         {{ picture(fotka, "karta", alt=record.nazev) }}
       {% endfor %}
     {% endif %}
   ```

5. Na konec `assets/css/style.css` přidejte:

   ```css
   picture img { max-width: 100%; height: auto; border-radius: 8px; }
   ```

## Zpracování fotek

```bash
uv run krizky fetch photos
uv run krizky build photos --dry-run
uv run krizky build photos
uv run krizky build site
```

První příkaz zjistí, jaké fotky na Disku jsou. Druhý jen vypíše, co by se dělalo. Třetí fotky stáhne, zmenší a nahraje. Poslední sestaví web.

Příště se zpracují jen nové a změněné fotky. Poprvé se dělají všechny, u velké sbírky to proto potrvá.

Hlášky `Photo metadata not found` a `Focal points file not found` při sestavení webu jsou jen upozornění. První zmizí po zpracování fotek, druhá se týká ručně nastavených výřezů, které nepotřebujete.

## Mazání fotek

**Co smažete na Disku, zmizí i z webu.** `krizky build photos` odstraní z úložiště fotky, které už ve složce nejsou. Několik fotek smaže bez ptaní. Když jich je podezřele moc, zastaví se a nic nezmění:

```
ERROR: 40 of 100 photos would be deleted from R2 because they are not in the list from Google Drive
```

„Podezřele moc“ je víc než desetina všech fotek. U malých sbírek projde bez potvrzení vždy aspoň 5 fotek, u velkých nejvýš 20.

Nejdřív se podívejte do složky na Disku, jestli v ní fotky opravdu chybí. Mohl je někdo přesunout nebo přejmenovat. Až bude složka v pořádku, spusťte znovu `uv run krizky fetch photos`.

Pokud fotky smazat chcete, potvrďte to počtem z hlášky:

```bash
uv run krizky build photos --confirm-delete 40
```

Když je složka úplně prázdná nebo do ní servisní účet nevidí, krizky nesmaže nic a potvrdit to nejde.

## Na co si dát pozor

- **Složku `sources/photos` nemažte.** Krizky si v ní pamatuje, které fotky už jsou nahrané. Bez ní by na webu žádné nebyly, dokud by se všechny nezpracovaly znovu.
- **Mějte souhlas** autorů fotek i lidí, kteří jsou na nich.

Výřezy fotek a fotky na kartách popisuje [dokumentace krizky-photos](https://github.com/msgre/krizky-photos).
