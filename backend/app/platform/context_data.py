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
    "Dewey-Hagborg": {
        "text": (
            "Heather Dewey-Hagborg is a US transdisciplinary artist and educator "
            "whose bio-art and new-media work examines DNA, forensic phenotyping, "
            "biological surveillance and the politics of genetic information. Her "
            "work has been shown at the Centre Pompidou, the New Museum and the "
            "Science Gallery, and widely covered by the BBC, the New Yorker and NPR."
        ),
        "sources": [
            "https://deweyhagborg.com/",
            "https://en.wikipedia.org/wiki/Heather_Dewey-Hagborg",
        ],
    },
    "Adam Brown": {
        "text": (
            "Adam Brown is a US artist working at the intersection of art, science "
            "and emerging technologies, often in collaboration with scientists. His "
            "bio-art and robotic works, such as 'The Great Work of the Metal Lover' "
            "with microbiologist Kazem Kashefi, treat living systems and chemistry "
            "as an artistic medium."
        ),
        "sources": [
            "https://www.pnas.org/content/110/15/5738",
            "https://www.sciencedaily.com/releases/2012/10/121002150031.htm",
        ],
    },
    "Demers": {
        "text": (
            "Louis-Philippe Demers is a Canadian artist and researcher in robotic "
            "and kinetic art who has built large-scale machine performances and "
            "social-robotics installations since the late 1980s, exploring how "
            "audiences read emotion, agency and intimacy into machines."
        ),
        "sources": [
            "https://www.fact.co.uk/artist/louis-phillipe-demers",
            "https://vimeo.com/channels/lpdemers",
        ],
    },
    "Cadet": {
        "text": (
            "France Cadet is a French robotics and digital artist who reprograms "
            "consumer robot toys (such as the I-Cybie robotic dog) into ironic, "
            "playful 'metaphorical genetic art' addressing cloning, eugenics, "
            "biotechnology and our relationship with animals and machines."
        ),
        "sources": [
            "https://noemalab.eu/ideas/interview/humans-animals-and-robots-interview-to-france-cadet/",
            "https://www.reperes-numeriques.org/artiste/cadet-france/",
        ],
    },
    "Denfeld": {
        "text": (
            "Zack Denfeld and Cathrine Kramer are the co-founders (2010) of the "
            "Center for Genomic Gastronomy, an artist-led think tank examining the "
            "biotechnologies and biodiversity of human food systems through "
            "performances, exhibitions and publications shown internationally."
        ),
        "sources": [
            "https://genomicgastronomy.com/about/",
            "https://thisismold.com/process/studio-visit/center-for-genomic-gastronomy-profile",
        ],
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
    # --- Bioart ---
    ("VIDA 15.0", "Stranger Visions"): {
        "text": (
            "Heather Dewey-Hagborg collected hair, chewed gum and cigarette butts "
            "from New York streets, extracted the DNA and used forensic phenotyping "
            "to 3D-print speculative life-size portraits of the anonymous strangers. "
            "The work warns against a culture of biological surveillance and genetic "
            "determinism; its forecast was borne out when Parabon NanoLabs began "
            "selling DNA 'snapshot' phenotyping to US police two years later. The "
            "piece is in the collection of the Centre Pompidou."
        ),
        "sources": [
            "https://deweyhagborg.com/projects/stranger-visions",
            "https://www.newscientist.com/article/dn23950-genetic-surveillance-art-shows-your-face-from-dna/",
        ],
    },
    ("VIDA 14.0", "The great work of the metal lover"): {
        "text": (
            "Adam Brown, with microbiologist Kazem Kashefi (Michigan State "
            "University), built an alchemical glass bioreactor in which the "
            "extremophile bacterium Cupriavidus metallidurans metabolises toxic "
            "gold chloride and precipitates flecks of 24-karat gold within about a "
            "week — a 'neo-alchemy' staged where biotechnology, art and the old "
            "dream of transmutation meet. The underlying research was published in "
            "the Proceedings of the National Academy of Sciences (PNAS)."
        ),
        "sources": [
            "https://www.pnas.org/content/110/15/5738",
            "https://www.sciencedaily.com/releases/2012/10/121002150031.htm",
            "https://newatlas.com/great-work-of-the-metal-lover/24510/",
        ],
    },
    ("VIDA 15.0", "The Center for Genomic Gastronomy"): {
        "text": (
            "Founded in 2010 by artists Zack Denfeld and Cathrine Kramer, the "
            "Center for Genomic Gastronomy is an artist-led think tank that studies "
            "the biotechnologies and biodiversity of human food systems. Projects "
            "such as Smog Tasting (cooking meringues with polluted air) and "
            "glowing/transgenic-food experiments turn the food system into a site "
            "for examining biodiversity loss, lab-grown food and ecological crisis."
        ),
        "sources": [
            "https://genomicgastronomy.com/about/",
            "https://www.sciencefriday.com/articles/artists-chefs-climate-ecological-crises-food-flavor/",
            "https://vimeo.com/71879398",
        ],
    },
    # --- Robotics ---
    ("VIDA 15.0", "The Blind Robot"): {
        "text": (
            "Louis-Philippe Demers's installation seats the visitor before two "
            "robotic arms whose mechanical fingertips delicately explore the face "
            "and body, mimicking how a blind person recognises another by touch. An "
            "investigation into social robotics, it probes the intellectual, "
            "emotional and physical engagement provoked when a machine touches a "
            "person intimately."
        ),
        "sources": [
            "https://www.fact.co.uk/artist/louis-phillipe-demers",
            "https://vimeo.com/channels/lpdemers",
        ],
    },
    ("VIDA 6.0", "Dog [Lab] 01"): {
        "text": (
            "France Cadet's first installation using hacked I-Cybie robotic dogs: "
            "seven 'transgenic' and chimerical robot dogs reprogrammed to make a "
            "critical, ironic statement about the excesses and dangers of cloning, "
            "eugenics and animal experimentation. It launched her ongoing genetic-"
            "art series (Dog[LAB]02, CopyCat, Hunting Trophies)."
        ),
        "sources": [
            "https://noemalab.eu/ideas/interview/humans-animals-and-robots-interview-to-france-cadet/",
            "http://news.bbc.co.uk/2/hi/uk_news/england/bristol/somerset/4291220.stm",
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
    want_t = _norm(title)
    for (ed, t), val in ARTWORK_CONTEXT.items():
        if ed == edition and _norm(t) == want_t:
            return val
    # edition labels vary across sources; fall back to a title-only match
    for (ed, t), val in ARTWORK_CONTEXT.items():
        if _norm(t) == want_t:
            return val
    return None
