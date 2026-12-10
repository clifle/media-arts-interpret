"""Patrimonio Tecnológico connective layer for the knowledge graph.

The Fundación Telefónica "Patrimonio Tecnológico" archive (4,899 telecom/tech
objects: telephones, cables, central-office switches, radios, modems, terminals,
by makers like Standard Eléctrica, Ericsson, Siemens, Alcatel, HP, Motorola,
1850s–2010s) is the technological-development context for the media art.

Rather than add 4,899 raw nodes (which would swamp the graph), this module
distils Patrimonio into connective nodes the artworks can also attach to:

  - TechDomain  (telephony, radio/broadcast, computing, networks, satellite, ...)
  - TechEra     (decade: "1990s", "2000s", ...) with a count of heritage objects
  - Manufacturer (the most prolific makers)

Artworks link to a TechEra by their creation decade and to TechDomains by
technique/description keywords, so "technological connections" between the art
and the telecom heritage become visible and navigable.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_PT_CANDIDATES = [
    _BACKEND_ROOT / "data/harvest/pt_summary.jsonl",
    _BACKEND_ROOT / "data/deploy/pt_summary.jsonl",
]

# Device/title keyword -> technology domain.
DOMAIN_KEYWORDS = {
    "telephony": ["teléfono", "telefono", "microteléfono", "microtelefono", "central",
                  "conmutador", "centralita", "marcación", "disco"],
    "telegraphy": ["telégrafo", "telegrafo", "telex", "morse"],
    "radio_broadcast": ["radio", "antena", "emisor", "transmisor", "radioenlace"],
    "television": ["televisi", "tv", "vídeo", "video"],
    "data_networks": ["módem", "modem", "terminal", "red", "datos", "ethernet",
                      "router", "x.25", "rdsi"],
    "computing": ["ordenador", "computador", "procesador", "informátic", "disco duro"],
    "satellite": ["satélite", "satelite", "estación terrena", "vsat"],
    "cabling": ["cable", "fibra", "coaxial", "par de cobre"],
    "mobile": ["móvil", "movil", "gsm", "celular", "handy"],
}

# Map an artwork's technique/description to the same domains.
ART_DOMAIN_KEYWORDS = {
    "data_networks": ["net art", "internet", "network", "red", "web", "online", "data"],
    "computing": ["software", "algorithm", "algoritmo", "generative", "code", "ordenador",
                  "artificial intelligence", "inteligencia artificial", "computing"],
    "radio_broadcast": ["radio", "signal", "transmission", "broadcast", "wave"],
    "television": ["video", "vídeo", "television", "screen", "pantalla"],
    "telephony": ["phone", "teléfono", "call", "voice", "telecom"],
    "satellite": ["satellite", "satélite", "space", "orbital"],
    "mobile": ["mobile", "móvil", "gsm", "phone"],
}

DOMAIN_LABELS = {
    "telephony": "Telephony", "telegraphy": "Telegraphy",
    "radio_broadcast": "Radio & broadcast", "television": "Television & video",
    "data_networks": "Data networks", "computing": "Computing",
    "satellite": "Satellite", "cabling": "Cabling & transmission", "mobile": "Mobile",
}


@dataclass
class PatrimonioSummary:
    total: int = 0
    domains: dict[str, int] = field(default_factory=dict)     # domain -> object count
    eras: dict[str, int] = field(default_factory=dict)        # decade -> object count
    top_manufacturers: list[tuple[str, int]] = field(default_factory=list)
    # for each decade/domain, a few example object titles (for tooltips)
    domain_examples: dict[str, list[str]] = field(default_factory=dict)


def _decade(dates: str) -> str | None:
    m = re.search(r"(18|19|20)\d{2}", dates or "")
    if not m:
        return None
    return m.group(0)[:3] + "0s"


def _domain_of_title(title: str) -> str | None:
    t = (title or "").lower()
    for domain, kws in DOMAIN_KEYWORDS.items():
        if any(k in t for k in kws):
            return domain
    return None


def load_patrimonio() -> PatrimonioSummary:
    path = next((p for p in _PT_CANDIDATES if p.exists()), None)
    summary = PatrimonioSummary()
    if not path:
        return summary
    rows = [json.loads(line) for line in path.open(encoding="utf-8")]
    summary.total = len(rows)
    domains: Counter = Counter()
    eras: Counter = Counter()
    mfr: Counter = Counter()
    examples: dict[str, list[str]] = {}
    for r in rows:
        dom = _domain_of_title(r.get("title") or "")
        if dom:
            domains[dom] += 1
            if len(examples.setdefault(dom, [])) < 5 and r.get("title"):
                examples[dom].append(r["title"].strip())
        dec = _decade(r.get("dates") or "")
        if dec:
            eras[dec] += 1
        a = (r.get("author") or "").strip()
        if a:
            mfr[a] += 1
    summary.domains = dict(domains)
    summary.eras = dict(sorted(eras.items()))
    summary.top_manufacturers = mfr.most_common(12)
    summary.domain_examples = examples
    return summary


def art_domains(technique: str, description: str) -> list[str]:
    """Which technology domains an artwork connects to, by its text."""
    blob = f"{technique} {description}".lower()
    out = []
    for domain, kws in ART_DOMAIN_KEYWORDS.items():
        if any(k in blob for k in kws):
            out.append(domain)
    return out


def art_era(date_raw: str) -> str | None:
    return _decade(date_raw or "")


if __name__ == "__main__":
    s = load_patrimonio()
    print(f"Patrimonio objects: {s.total}")
    print("domains:", {DOMAIN_LABELS.get(k, k): v for k, v in sorted(s.domains.items(), key=lambda x: -x[1])})
    print("eras:", s.eras)
    print("top manufacturers:", s.top_manufacturers[:8])
