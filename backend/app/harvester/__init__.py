"""Harvester for the Fundación Telefónica OPAC (Odilo OPAC 3000) collection.

Reverse-engineered data flow (no official export/OAI-PMH exists):

1. GET  /seleccionopac?action=inicio...   -> establishes JSESSIONID
2. POST /consultas  (search fields)       -> runs the search into the session
3. GET  /rest/siguiente                   -> returns the NEXT page (20 records)
   as JSON, advancing a server-side cursor; repeat until all pages read.

Responses are ISO-8859-1 encoded. Each record exposes summary fields
(inventory number, author/maker, title, date(s), collection), a stable id
(numInf), and a signed thumbnail URL.

The harvester is deliberately polite: a configurable delay between requests,
a descriptive User-Agent, and resumable JSONL output.
"""
