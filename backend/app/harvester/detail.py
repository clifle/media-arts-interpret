"""Detail-record harvesting for the Fundación Telefónica OPAC.

The detail ("ficha") view is rendered by AngularJS after a session navigation, so
we drive it with Playwright. For each record we extract the ordered label -> value
pairs of the ficha table, which include: Número de inventario, Título, Otros
títulos / Serie, Modelo, Autor/a, Fabricante, Fecha, Técnica, Material, Medidas,
Tipología documental, Colección, Comentario, and thesaurus terms.

The catalog has no country/place field, so downstream code infers a Spain
connection from signals across these fields.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional

from playwright.sync_api import Page, sync_playwright

BASE = "https://colecciones.fundaciontelefonica.com/portalArchivo"
INICIO = f"{BASE}/seleccionopac?action=inicio&OP=OP999&usr=consulta&PT=PT000008"

# Known ficha labels (left column). Used to split the leaf-text stream into pairs.
FICHA_LABELS = [
    "Número de inventario",
    "Título",
    "Otros títulos / Serie",
    "Modelo",
    "Autor/a",
    "Fabricante",
    "Fecha",
    "Técnica",
    "Material",
    "Medidas",
    "Tipología documental",
    "Colección",
    "Comentario",
    "Registros relacionados",
    "Términos de tesauro relacionados",
]

# Chrome / nav strings to ignore.
_SKIP = {
    "Enlace permanente", "Imprimir", "Primera", "Anterior", "Posterior", "Última",
    "Volver", "Niveles inferiores", "Asociados", "Opiniones", "Tu valoración",
    "Ficha", "Descargar todo", "Registro", "FONDO", "SERIE", "EXPEDIENTE",
    "Registros relacionados", "Términos de tesauro relacionados",
    "Es necesario pulsar sobre el documento para su visualización",
    "Desarrollado por", "Odilo.", "© Odilo 2026", "Todos los derechos reservados",
    "null", "block", "accion", "publi", "nombre", "action", "estoyNavegando",
    "mpundat", "posicion", "direccion", "idiomaFicha", "vengoResultados",
    "fichaNavegar", "aut", "fichaPub", "fichaAut", "encabezado", "enunciado",
    "source",
}


@dataclass
class DetailRecord:
    num_inf: str
    inventory_number: Optional[str] = None
    title: Optional[str] = None
    other_titles_series: Optional[str] = None
    model: Optional[str] = None
    author: Optional[str] = None
    manufacturer: Optional[str] = None
    date: Optional[str] = None
    technique: Optional[str] = None
    material: Optional[str] = None
    measurements: Optional[str] = None
    document_type: Optional[str] = None
    collection: Optional[str] = None  # may list several, e.g. "Arte; Telos"
    collections: list[str] = field(default_factory=list)
    comment: Optional[str] = None
    thesaurus_terms: list[str] = field(default_factory=list)
    visits: Optional[int] = None
    thumbnail_url: Optional[str] = None
    raw_pairs: list[list[str]] = field(default_factory=list)


_LABEL_TO_FIELD = {
    "Número de inventario": "inventory_number",
    "Título": "title",
    "Otros títulos / Serie": "other_titles_series",
    "Modelo": "model",
    "Autor/a": "author",
    "Fabricante": "manufacturer",
    "Fecha": "date",
    "Técnica": "technique",
    "Material": "material",
    "Medidas": "measurements",
    "Tipología documental": "document_type",
    "Colección": "collection",
    "Comentario": "comment",
}

# JS run on the detail page to pull the ordered leaf text of the ficha region.
_EXTRACT_JS = r"""() => {
  const leaves=[];
  const els=[...document.querySelectorAll('span,div,td,th,dd,dt,p,li,strong,label,a')];
  for(const e of els){
    if(e.children.length>0) continue;
    const t=(e.innerText||'').trim();
    if(!t || t.length>4000 || t.includes('{{')) continue;
    leaves.push(t);
  }
  // visits + thumbnail + collections from the scope if available
  let visits=null, thumb=null, cols=[];
  try {
    const el=document.querySelector('[ng-repeat*="entrada"]')||document.body;
    const sc=angular.element(el).scope();
  } catch(e){}
  const vm=(document.body.innerText.match(/(\d+)\s+visitas/)||[])[1];
  return {leaves, visits: vm?parseInt(vm):null};
}"""


def _pairs_from_leaves(leaves: list[str]) -> list[list[str]]:
    """Walk the leaf stream; when a known label appears, the next non-skip leaf
    (that is not itself a label) is its value."""
    # Cut off trailing chrome (cookie banner, footer) that follows the ficha.
    for cut, leaf in enumerate(leaves):
        if "Utilizamos cookies" in leaf or "Desarrollado por" in leaf:
            leaves = leaves[:cut]
            break
    pairs: list[list[str]] = []
    i = 0
    n = len(leaves)
    labelset = set(FICHA_LABELS)
    while i < n:
        leaf = leaves[i]
        if leaf in labelset:
            # find next value
            j = i + 1
            value_parts: list[str] = []
            while j < n and leaves[j] not in labelset:
                v = leaves[j].strip()
                if v and v not in _SKIP and not v.isdigit():
                    value_parts.append(v)
                j += 1
                # stop collecting if we accumulated something and hit a label soon
                if value_parts and j < n and leaves[j] in labelset:
                    break
            pairs.append([leaf, " ; ".join(value_parts[:6])])
            i = j
        else:
            i += 1
    return pairs


def parse_detail(num_inf: str, leaves: list[str], visits: Optional[int]) -> DetailRecord:
    rec = DetailRecord(num_inf=num_inf, visits=visits)
    pairs = _pairs_from_leaves(leaves)
    rec.raw_pairs = pairs
    for label, value in pairs:
        f = _LABEL_TO_FIELD.get(label)
        if f and value:
            setattr(rec, f, value)
    if rec.collection:
        rec.collections = [
            c.strip() for c in rec.collection.replace(";", ",").split(",") if c.strip()
        ]
    return rec


_READ_INV_JS = r"""() => {
  const leaves=[...document.querySelectorAll('span,div,td,th,p')]
     .filter(e=>e.children.length===0).map(e=>e.innerText.trim());
  const i=leaves.indexOf('Número de inventario');
  return i>=0 ? leaves[i+1] : null;
}"""


class DetailHarvester:
    """Walks the detail view sequentially via the "Posterior" (siguiente) action.

    The detail view maintains its own record cursor; stepping forward one record
    at a time matches the collection order exactly and reliably targets each
    record (unlike direct-by-id navigation, which the session does not honour).
    """

    def __init__(self, page: Page):
        self.page = page

    def open_first(self) -> None:
        """Run the match-all search and open the first record's detail."""
        self.page.goto(INICIO, wait_until="networkidle", timeout=60000)
        self.page.evaluate(
            """() => { document.querySelectorAll('.modal.show,.modal-backdrop').forEach(e=>e.remove());
                      document.body.classList.remove('modal-open');
                      document.getElementById('valx').value='a';
                      [...document.querySelectorAll('button')].find(b=>/search\\(/.test(b.getAttribute('ng-click')||'')).click(); }"""
        )
        self.page.wait_for_timeout(3500)
        self.page.evaluate(
            """() => { const td=document.querySelector('tr.results-element td.td-number');
                      const sc=angular.element(td).scope();
                      sc.goToDetail(sc.$parent.form_resultado, sc.resultado.numInf, sc.resultado.orden); }"""
        )
        self.page.wait_for_timeout(5000)

    # backwards-compatible alias
    def _ensure_search(self) -> None:
        self.open_first()

    def read_current(self, num_inf: str = "") -> DetailRecord:
        data = self.page.evaluate(_EXTRACT_JS)
        return parse_detail(num_inf, data["leaves"], data.get("visits"))

    def go_next(self, timeout_ms: int = 2500) -> bool:
        """Advance to the next record. Returns False if it did not change."""
        before = self.page.evaluate(_READ_INV_JS)
        ok = self.page.evaluate(
            """() => { const e=[...document.querySelectorAll('[ng-click]')]
                        .find(x=>/Posterior/i.test(x.innerText||'') && /siguiente/.test(x.getAttribute('ng-click')||''));
                       if(!e) return false;
                       const sc=angular.element(e).scope();
                       sc.siguiente(sc.form_ficha, sc.pubSiguiente); return true; }"""
        )
        if not ok:
            return False
        self.page.wait_for_timeout(timeout_ms)
        after = self.page.evaluate(_READ_INV_JS)
        return after != before


if __name__ == "__main__":
    from dataclasses import asdict

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        pg = b.new_page()
        dh = DetailHarvester(pg)
        dh.open_first()
        rec = dh.read_current()
        print(json.dumps(asdict(rec), ensure_ascii=False, indent=1))
        b.close()
