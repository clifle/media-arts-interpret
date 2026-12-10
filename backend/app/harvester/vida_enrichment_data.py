"""Curated enrichment supplement for high-value VIDA works.

Facts gathered via web search and condensed/paraphrased (for licensing
compliance) from the cited public sources. Keyed by (edition, title) and merged
onto the harvested records to fill gaps (fuller description, artist statement,
medium, extra collaborators/commission context).

Each entry lists its `sources` for attribution.
"""

from __future__ import annotations

ENRICHMENTS: dict[tuple[str, str], dict] = {
    ("VIDA 3.0", "Autopoiesis"): {
        "description_add": (
            "A networked installation of fifteen robotic sound sculptures with "
            "arm-like structures that sense and respond to visitors and to each "
            "other, modifying their behaviour over time — what Rinaldo calls a "
            "'cybernetic ballet'. The title refers to the concept of autopoiesis "
            "(self-production in living systems) formulated by Humberto Maturana "
            "and Francisco Varela. Commissioned by the Kiasma Museum, Helsinki, "
            "for the 'Alien Intelligence' exhibition curated by Erkki Huhtamo (2000)."
        ),
        "medium": "interactive robotic sound sculpture installation",
        "curators_add": ["Erkki Huhtamo (Kiasma commission)"],
        "sources": [
            "https://makezine.com/article/craft/ken-rinaldo-robotic-sculp/",
            "https://classic.rhizome.org/editorial/2006/aug/25/autopoesis/",
        ],
    },
    ("VIDA 6.0", "Dog [Lab] 01"): {
        "description_add": (
            "A pack of reprogrammed robotic toy dogs that mutate into hybrid "
            "forms (dog-sheep, dog-cat) to provoke reflection on genetic "
            "manipulation and transgenic animals."
        ),
        "medium": "robotic installation (reprogrammed toy robots)",
        "sources": [
            "https://www.leparisien.fr/hauts-de-seine-92/les-robots-envahissent-creteil-02-04-2005-2005830554.php",
        ],
    },
    ("VIDA 14.0", "Pigeon d’Or"): {
        "description_add": (
            "A synthetic-biology project proposing feral city pigeons as agents "
            "of urban metabolism: a bacterium (Lactobacillus) is engineered so "
            "that, when fed to a pigeon, the bird would excrete a biological "
            "soap — an aesthetic and ethical intervention in the urban ecosystem."
        ),
        "medium": "synthetic biology / bioart project",
        "sources": [
            "https://www.core77.com/posts/17525/Soapy-Pigeon-Poo-and-Nano-Gold-Particles-at-the-London-Design-Festival",
            "https://vimeo.com/17574292",
        ],
    },
}
