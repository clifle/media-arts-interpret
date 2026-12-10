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
