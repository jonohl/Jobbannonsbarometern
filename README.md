# Arbetsmarknadsbarometern

Interaktiv dashboard över den svenska arbetsmarknaden 2021–2026, byggd på
4,3 miljoner historiska jobbannonser från Arbetsförmedlingens öppna data.

## Vad du kan göra

- **Översikt:** se annonsvolym över tid och fördelningen mellan yrken,
  regioner, anställningsformer och arbetstid
- **Yrkesutforskaren:** drill-down i en specifik yrkesgrupp med
  geografisk fördelning och topp-kommuner
- **Jämför:** sida-vid-sida-analys av upp till fem yrken

Filter i sidofältet (tidsperiod, region, yrkesnivå, anställningsform)
gäller över alla vyer.

## SSYK-nivåer

Yrken kan analyseras på fyra nivåer enligt SSYK 2012-klassificeringen:

1. **Huvudområde** — 10 grupper (t.ex. "Yrken inom IT")
2. **Område** — ~40 grupper
3. **Yrkesgrupp** — ~150 grupper
4. **Yrke** — ~400 grupper (t.ex. "Mjukvaru- och systemutvecklare")

## Kör lokalt

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Datakällor

- **Annonser:** Arbetsförmedlingen, Historiska platsannonser
  (data.arbetsformedlingen.se/annonser/historiska/)
- **Yrkeshierarki:** JobTech Taxonomy API (taxonomy.api.jobtechdev.se)

## Begränsningar

- Annonser inom samma yrke och kvartal aggregeras — individuella annonser
  kan inte slås upp
- Löneuppgifter saknas i datakällan
- 2026-Q1 är delvis pågående och fylls på efterhand

## Licens

Koden är fri att använda. Datan kommer från Arbetsförmedlingen och
omfattas av deras öppen data-licens.
