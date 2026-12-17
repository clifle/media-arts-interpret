"""Web-sourced contextual enrichment for the catalogue.

Short, paraphrased/condensed context (for licensing compliance) gathered via web
search from the cited public sources. Three kinds:

  ARTIST_CONTEXT   — bio / practice notes keyed by artist name (substring match)
  ARTWORK_CONTEXT  — notes keyed by (edition, title)
  EXHIBITION_CONTEXT — the VIDA / ARCO / Fundación Telefónica framing that
                       contextualises the whole catalogue

Each entry carries `sources`. These populate Context nodes in the graph and a
"Context" panel on the artwork page.
"""

from __future__ import annotations

EXHIBITION_CONTEXT = {
    "id": "ctx-vida",
    "title": "VIDA — Art & Artificial Life International Awards",
    "text": (
        "VIDA (1999–2014) was Fundación Telefónica's international competition for "
        "art made with artificial-life concepts and technologies — robotics, "
        "generative and genetic algorithms, cellular automata, A-life, and later "
        "biotechnology and data networks. It became one of the most prestigious "
        "media-art awards, with a second category funding new production in "
        "Ibero-America, Spain and Portugal. Winning works were regularly shown at "
        "Fundación Telefónica's stand at ARCO Madrid and at Matadero Madrid, "
        "anchoring the awards in the Spanish contemporary-art scene."
    ),
    "sources": [
        "https://monoskop.org/VIDA",
        "https://www.e-flux.com/announcements/188883/vida-11-0-awards-exhibition-at-matadero-madrid",
        "https://www.larazon.es/historico/4613-los-premios-vida-13-2-estaran-en-arco-ULLA_RAZON_433895/",
    ],
}

# Keyed by a distinctive substring of the artist field (accent-insensitive match
# handled by the loader).
ARTIST_CONTEXT = {
    "Andújar": {
        "text": (
            "Daniel García Andújar (Almoradí, 1966; lives in Barcelona) is a Spanish "
            "media artist, activist and theorist, a key figure of net.art. In 1996 he "
            "founded the fictional online corporation Technologies To The People to "
            "expose how promises of free choice become new forms of control and "
            "inequality. Shown at Manifesta 4, the Venice Biennale and documenta 14; "
            "he also served on VIDA juries."
        ),
        "sources": [
            "https://en.wikipedia.org/wiki/Daniel_Garc%C3%ADa_And%C3%BAjar",
            "https://ybca.org/artist/daniel-garcia-andujar/",
            "https://coleccion.bde.es/wca/es/secciones/coleccion/artistas/daniel-garcia-andujar-221.html",
        ],
    },
    "Laval-Jeantet": {
        "text": (
            "Art Orienté Objet — Marion Laval-Jeantet and Benoît Mangin, working "
            "together since 1991 — are French bioartists. For 'May the Horse Live in "
            "Me!' (2011) Laval-Jeantet was injected over months with horse "
            "immunoglobulins to tolerate equine blood plasma, then performed hybridised "
            "with a horse — extreme body/bioart at the border of ethology, immunology "
            "and ecology."
        ),
        "sources": [
            "https://read.dukeupress.edu/glq/article/19/4/487/69063/",
            "https://www.wired.com/2011/08/horse-blood-art/",
            "https://melbourne.sciencegallery.com/blood-exhibits/may-the-horse-live-in-me",
        ],
    },
    "Rinaldo": {
        "text": (
            "Ken Rinaldo is a US artist and theorist of artificial-life art whose "
            "interactive robotic installations stage a 'cybernetic ballet' between "
            "machines, living systems and viewers, pioneering interspecies "
            "communication where biological and technological intertwine."
        ),
        "sources": [
            "https://makezine.com/article/craft/ken-rinaldo-robotic-sculp/",
            "https://monoskop.org/Ken_Rinaldo",
        ],
    },
    "Asins": {
        "text": (
            "Elena Asins (Madrid, 1940 – Azpiroz, Navarra, 2015) was a pioneering "
            "Spanish artist, writer and critic whose visual language was based on "
            "systematic computer calculation. Her work joins the 20th-century "
            "Constructivist avant-garde with 1960s information theory, by way of Op "
            "art and Minimalism — geometry, logic and mathematical algebra as art "
            "and research. A key figure of computer/generative art in Spain."
        ),
        "sources": [
            "https://en.wikipedia.org/wiki/Elena_Asins",
            "https://museoreinasofia.es/actividad/documental-elena-asins/",
            "https://recursos.museoreinasofia.es/Exposiciones/2011013-fol_en-001-elena-asins.pdf",
        ],
    },
    "Alÿs": {
        "text": (
            "Francis Alÿs (Antwerp, 1959; based in Mexico City) is a Belgian-born "
            "artist working across video, performance and walking actions that turn "
            "small poetic gestures into reflections on social and political reality."
        ),
        "sources": ["https://en.wikipedia.org/wiki/Francis_Al%C3%BFs"],
    },
}

# Keyed by (edition, title).
ARTWORK_CONTEXT: dict[tuple[str, str], dict] = {
    ("VIDA 14.0", "May the horse live in me"): {
        "text": (
            "The performance premiered at Kapelica Gallery, Ljubljana (22 Feb 2011). "
            "Framed as transpecies performance and 'affective athleticism', it is "
            "widely discussed in posthumanist theory."
        ),
        "sources": [
            "https://eclass.uoa.gr/modules/document/file.php/THEATRE445/",
            "https://hekint.org/2020/02/18/drawing-blood-depictions-of-transfusion-in-contemporary-arts/",
        ],
    },
}


def _norm(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def artist_context_for(artist: str) -> dict | None:
    na = _norm(artist)
    for key, val in ARTIST_CONTEXT.items():
        if _norm(key) in na:
            return {**val, "subject": key}
    return None


def artwork_context_for(edition: str, title: str) -> dict | None:
    for (ed, t), val in ARTWORK_CONTEXT.items():
        if ed == edition and _norm(t) == _norm(title):
            return val
    return None
