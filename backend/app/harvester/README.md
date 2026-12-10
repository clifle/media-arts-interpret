# Fundación Telefónica OPAC harvester

Harvests the **"Colección Arte"** of Fundación Telefónica, served by the
**Odilo OPAC 3000** system (AngularJS front end over a JSP/REST backend). There is
no official export or OAI-PMH feed, so the harvester replays the catalog's own
data flow, politely and read-only.

## Reverse-engineered data flow

1. `GET  /portalArchivo/seleccionopac?action=inicio&OP=OP999&usr=consulta&PT=PT000008`
   — establishes a `JSESSIONID` session cookie.
2. `POST /portalArchivo/consultas` with the search form (`casx=VCC`, `sqlx=contiene`,
   `valx=a`, ...) — runs the search into the session.
3. `GET  /portalArchivo/rest/siguiente` — returns the **next page** (20 records) as
   JSON and advances a server-side cursor. Repeat until exhausted.
   (`/rest/anterior` pages back.)

Responses are **ISO-8859-1** encoded.

## Fields

The list/summary view exposes, per record:

| Field | Source |
|---|---|
| `num_inf` | record id (e.g. `00023929`) |
| `inventory_number` | "Número de inventario" (e.g. `AR-10/216`) |
| `author` | "Autor / Fabricante" |
| `title` | "Título" |
| `dates` | "Fecha(s)" (e.g. `1975 - 1997`) |
| `collection` | "Colección" (all "Arte" in this portal) |
| `thumbnail_url` | signed AWS S3 thumbnail |

The **detail view** (`action=actionMuestra` → `/resultados`, rendered by Angular)
additionally shows **Técnica artística** (medium: Fotografía / Escultura / Vídeo /
Instalación / ...), **measurements**, and visit count. The collection is catalogued
at a summary level: there is **no country field, long description, rights, or
artist/curatorial statement** in the public OPAC.

## Usage

```bash
# Summary harvest of all pages (polite 0.6s delay):
python -m app.harvester.fundacion_telefonica harvest \
  --out data/harvest/ft_summary.jsonl --delay 0.6
```

As of the last run: **1,171 unique records** (the catalog reports 1,191; ~20 are
cursor-boundary duplicates removed on ingest).

## Politeness / terms

- Descriptive `User-Agent`, configurable inter-request delay, read-only GET/POST
  against the same endpoints a normal browser uses.
- The portal is a public "consulta" (consultation) interface. This harvester is for
  academic/research use. Respect the institution's terms of use and do not increase
  the request rate.

## Full detail harvest + Spain/technology filter + Excel export

Three further steps turn the raw harvest into the curated Excel:

```bash
# 1. Harvest every record's detail (ficha) fields. Walks the detail view's
#    "Posterior" cursor; resumable; ~1,171 records. Requires the Playwright
#    Chromium lib path (see run_harvest.sh).
python -m app.harvester.run_detail --out data/harvest/ft_detail.jsonl --expected 1171

# 2. Inspect the Spain + technology filter (threshold sweep + samples).
python -m app.harvester.filter_spain --detail data/harvest/ft_detail.jsonl

# 3. Export the curated Excel (works sheet + full audit sheet).
python -m app.harvester.export_excel \
    --detail data/harvest/ft_detail.jsonl \
    --out data/harvest/spanish-media-art-works.xlsx --min-metadata 1
```

### What the detail harvest found

- **1,171 records**, all with `inventory_number`, `author`, `collection`.
- **Sparse cataloguing**: `Técnica`/`Material` are empty for all but one record;
  dates on 82, measurements on 183, a descriptive `Comentario` on 86.
- Collections: **Arte** (all), **TELOS** (409), **Figuración Renovadora** (67),
  **Cubismo** (41). There is **no "VIDA" collection** in this archive.
- It is predominantly a **Spanish fine-art collection** (Chillida, Tàpies,
  Gordillo, Fontcuberta, Arroyo, ...), not a born-digital media-art archive.

### The filter (`filter_spain.py`)

Because the catalog has **no country or medium field**, "connected with Spain"
and "related to technological development" are inferred transparently:

- **Spain axis** (any of): Spain/place/institution terms in title+comment, a
  known Spanish author, or a Spanish-context collection (TELOS / Figuración
  Renovadora / Cubismo).
- **Technology axis**: real technology terms in the **content** (title, other
  titles, comment, technique, material). TELOS membership alone does *not*
  satisfy this axis — otherwise still-life paintings in TELOS would pass.
- **Metadata-quality score**: +3 comment, +1 each for date / measurements /
  technique-or-material / multiple collections.

Keep = Spain ∧ technology ∧ `metadata_score ≥ min_metadata`. Every kept record
carries its matched signals so inclusion is auditable; the Excel's
`all_filter_audit` sheet lists all 1,171 with their reasons.

At `min_metadata=1` this keeps **26 works** (Elena Asins — computer/generative
art pioneer; Joan Fontcuberta; Thomas Ruff; Günther Förg; Antonio Saura;
Darío Villalba). Raise `--min-metadata` for a stricter set.

> The filter vocabularies (`SPAIN_TERMS`, `TECH_TERMS`, `SPANISH_AUTHORS`) are
> plain lists — extend them to widen or sharpen the selection.

## Full per-artwork documentation schema

`to_artwork.py` maps each harvested record onto the canonical `app.models.Artwork`,
and `export_full_schema.py` writes an Excel with **one column per documented field**:

ID · Title · Alternative titles · Artists · Collaborators · Technicians ·
Designers · Curators · Creation date/range · Version · Edition/award ·
Migration history · Country/place of production · Current owner/collection/
institution · Short factual description · Artist statement · Curatorial/Producer
statement · Rights holder · Permitted uses · Technique/medium · Source ·
Source URL · Missing fields.

```bash
python -m app.harvester.export_full_schema \
    --vida data/vida/vida_works.jsonl \
    --detail data/harvest/ft_detail.jsonl \
    --out data/harvest/spanish-media-art-works.xlsx --min-metadata 2
```

Fields the sources do not document are **left empty and listed in "Missing
fields"** — never invented. For the VIDA set: Artists, Creation date, Version
(edition), Edition/award, Country, Owner/collection, Description, Curatorial
statement, Rights holder and Permitted uses are complete (28/28); Curators are
filled where the jury was published (VIDA 7.0, 13.2); Alternative titles,
Collaborators/Technicians/Designers and Artist statements are generally not
recorded in the award sources.
