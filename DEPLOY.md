# Arbetsmarknadsbarometern — deploy

Steg-för-steg-guide för att publicera dashboarden gratis på
Streamlit Community Cloud, med en delbar URL som vem som helst kan öppna.

## Vad som ingår

```
arbetsmarknadsbarometern/
├── app.py                          ← Streamlit-applikationen
├── requirements.txt                ← Python-paket
├── README.md                       ← projektbeskrivning för GitHub
└── data/
    ├── historik_kvartal.parquet    ← 5.3 MB
    └── ssyk_hierarchy.json         ← några KB
```

Totalt under 6 MB — väl under alla begränsningar.

## Steg 1: skapa ett GitHub-konto (om du inte har ett)

Gå till [github.com/signup](https://github.com/signup). Gratis. Använd
samma e-postadress som du vill logga in på Streamlit med.

## Steg 2: skapa ett nytt repo

1. Logga in på [github.com](https://github.com)
2. Klicka **+** uppe i högra hörnet → **New repository**
3. Fyll i:
   - **Repository name**: `arbetsmarknadsbarometern` (eller vad du vill)
   - **Public** ← obligatoriskt för gratis Streamlit
   - Bocka **Add a README** (vi skriver över den senare)
4. Klicka **Create repository**

## Steg 3: ladda upp filerna

Enklast utan kommandoraden:

1. På repots sida, klicka **Add file → Upload files**
2. Dra in `app.py`, `requirements.txt`, `README.md`
3. Klicka **Add file → Create new file**
4. Skriv `data/historik_kvartal.parquet` som filnamn — den slash:en skapar
   automatiskt en `data`-mapp
5. Avbryt skapandet (vi behöver ladda upp den, inte skriva den)
6. Gå in i den nya `data`-mappen och **Upload files** igen, ladda upp
   `historik_kvartal.parquet` och `ssyk_hierarchy.json`
7. Längst ner: klicka **Commit changes**

Slutresultatet ska se ut så här i repot:

```
app.py
requirements.txt
README.md
data/
  historik_kvartal.parquet
  ssyk_hierarchy.json
```

## Steg 4: deploya till Streamlit Community Cloud

1. Gå till [share.streamlit.io](https://share.streamlit.io)
2. Klicka **Sign in with GitHub**, godkänn behörigheter
3. Klicka **New app** (eller **Create app**)
4. Fyll i:
   - **Repository**: `dittnamn/arbetsmarknadsbarometern`
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL** (valfritt): t.ex. `arbetsmarknadsbarometern` →
     ger URL `arbetsmarknadsbarometern.streamlit.app`
5. Klicka **Deploy**

Första bygget tar 2–4 minuter. Du ser en logg där den installerar paketen
och startar appen. När den är klar är dashboarden live.

## Steg 5: dela URL:en

Du får en URL i stilen:
```
https://arbetsmarknadsbarometern.streamlit.app
```

Den kan delas fritt. Vem som helst med länken kan se dashboarden — ingen
inloggning krävs.

## Att veta om gratisplanen

- **Sömnmode**: appen "somnar" efter 48 timmar utan besökare. Första
  besökaren efter sömn får vänta 30–60 sekunder på att den vaknar. Sedan
  är den snabb igen.
- **Resurser**: 2 vCPU, ~1 GB RAM. Tillräckligt för 5.3 MB parquet.
- **Uppdateringar**: pusha till GitHub → Streamlit detekterar automatiskt
  och bygger om appen inom ~30 sekunder.

## Uppdatera datan i framtiden

När du vill uppdatera med nyare annonser:

1. Kör om `fetch_historical.py` (eller `fetch_jobtech.py` för aktuella
   annonser)
2. Ladda upp den nya `historik_kvartal.parquet` till `data/`-mappen i
   GitHub-repot (drag-and-drop på Add files-knappen — den ersätter
   den befintliga om filnamnet matchar)
3. Streamlit bygger om automatiskt

## Felsökning

| Problem | Lösning |
|---------|---------|
| "App in the oven" | Första bygget — vänta 2–4 min |
| "Error installing requirements" | Kontrollera att `requirements.txt` är i repots rotmapp, inte i en undermapp |
| "Can't find historik_kvartal.parquet" | Kontrollera att filen ligger på `data/historik_kvartal.parquet` i repot, exakt det namnet |
| Slow loading | Normalt om appen sovit. Stay tuned — håll fliken öppen i 1 min |

## När du vill köra lokalt också

Samma app, ingen extra konfiguration. Stå i den lokala mappen och kör:

```bash
streamlit run app.py
```
