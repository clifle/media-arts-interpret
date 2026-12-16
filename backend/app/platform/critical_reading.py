"""The 'Critical reading' framework (v2.0) as structured, executable data.

Encodes the owner's 3×3 matrix (Perspectives × Methods), the required output
fields and main risk per cell, the supporting Skills, the Control Skills that
govern every reading, and the Pipeline. The lens engine consumes this to build a
single "Critical reading" per artwork: a structured report of the nine cells,
plus perceptual description, context, control-skill checks and open questions.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Cell:
    perspective: str      # Holistic | Fetishistic | Dialectic
    method: str           # Circular | Symptomatic | Deconstructive
    operation: str
    key_question: str
    required_output: list[str]
    main_risk: str
    references: list[str]

    @property
    def id(self) -> str:
        return f"{self.perspective.lower()}_x_{self.method.lower()}"

    @property
    def title(self) -> str:
        return f"{self.perspective} × {self.method}"


PERSPECTIVES = {
    "Holistic": "The work read as a whole within its world (Heidegger: disclosure of a "
                "world, part/whole; Bourriaud: the work as a social interstice).",
    "Fetishistic": "The work read as an object that holds value, desire or power "
                   "(Marxian commodity fetishism as Adorno uses it). Give BOTH a "
                   "demystifying output (what value hides) and a redeeming output "
                   "(the truth the fetish form carries — loss, suffering).",
    "Dialectic": "The work read through contradiction and mediation (Hegel; Adorno's "
                 "negative dialectic — modern art as the social antithesis of society). "
                 "Non-resolution is a valid result; do not force sublation.",
}

METHODS = {
    "Circular": "Hermeneutic loop between part and whole and between the work's horizon "
                "and the interpreter's (Heidegger's fore-structure, Jauss). State and "
                "revise your own prejudices.",
    "Symptomatic": "Read what the work does NOT say — gaps, silences, the repressed. "
                   "Default to Jameson (history as the absent cause; interpretation as "
                   "unmasking) and ALWAYS add a surface-reading counter-check (Best & "
                   "Marcus, Sontag): is the depth claim actually needed?",
    "Deconstructive": "Find the binary oppositions and show how the work undermines its "
                      "own hierarchy (Derrida). Examine the frame/parergon; treat the "
                      "paratext as part of the work (Genette); trace the supplement and "
                      "name the aporia.",
}

MATRIX: list[Cell] = [
    Cell("Holistic", "Circular",
         "Log the interpreter's fore-structure, then read each part against the whole "
         "work and its world.",
         "What world does the work set up, and what earth does it rest on?",
         ["world", "earth", "what is revealed", "what is concealed", "relations produced"],
         "The first reading is only confirmed; the aim is to enter the circle correctly.",
         ["Heidegger", "Bourriaud", "Panofsky"]),
    Cell("Holistic", "Symptomatic",
         "List what the work's world omits and name the historical cause of each omission.",
         "Which people, labour or conditions are absent from this world?",
         ["absence", "evidence", "cause", "surface-reading counter-check"],
         "Over-reading a hidden depth that the surface does not support.",
         ["Jameson", "Best & Marcus", "Genette"]),
    Cell("Holistic", "Deconstructive",
         "List what the frame includes and excludes, then test whether the unity depends "
         "on the frame.",
         "What does the frame exclude, and does the unity need that exclusion?",
         ["inside/outside map", "privileged term", "supplement"],
         "Treating a rhetorical gap as a fact about the work.",
         ["Derrida", "Genette", "Barthes"]),
    Cell("Fetishistic", "Circular",
         "Describe one revealing material detail, name the value attached to it, and check "
         "the detail against the whole work.",
         "What value rests on this detail, and does its material support that value?",
         ["detail", "material facts", "value projected", "fit with the whole"],
         "Confusing market price with meaning.",
         ["Adorno", "Panofsky", "Descartes/Beaney"]),
    Cell("Fetishistic", "Symptomatic",
         "Name the labour, desire or loss that the value conceals, and the truth the "
         "fetish form carries.",
         "What does the object's aura hide, and what does its form hold?",
         ["concealed relations", "trace of loss", "evidence"],
         "Only demystifying — Adorno also ties truth content to fetish character.",
         ["Adorno (fetishism & melancholy)", "Marx", "Jameson"]),
    Cell("Fetishistic", "Deconstructive",
         "Take one contradiction, absence or binary as the entry point, identify the "
         "privileged term, and test its dependence on the excluded term.",
         "Does the privileged term need what it excludes?",
         ["binary", "privileged term", "dependence (yes/no)", "supplement"],
         "Declaring everything a commodity, which ends the analysis.",
         ["Derrida", "Barthes", "Adorno"]),
    Cell("Dialectic", "Circular",
         "List each contradiction in order, link each to the next, and flag each as "
         "resolved or unresolved (resolution is optional).",
         "Which tension produces the next one, and does any settle?",
         ["ordered chain of contradictions", "status flag per link (resolved/unresolved)"],
         "Forcing a resolution — Adorno rejects the affirmative form.",
         ["Hegel", "Adorno", "Birnbaum"]),
    Cell("Dialectic", "Symptomatic",
         "Map a formal tension (composition, material, style) to a social tension and "
         "state the evidence.",
         "Which social tension appears in this form?",
         ["form feature", "social tension", "evidence", "confidence"],
         "Treating society as a fixed key to the work.",
         ["Adorno (social antithesis of society)", "Jameson"]),
    Cell("Dialectic", "Deconstructive",
         "Label the open tension resolvable (changed conditions could settle it), "
         "undecidable (nothing could), or undetermined (evidence does not decide).",
         "Could changed conditions settle the tension between A and B?",
         ["A", "B", "label (resolvable/undecidable/undetermined)", "condition named",
          "confidence"],
         "Merging the labels; the test is the author's own criterion, not the sources'.",
         ["Adorno", "Derrida"]),
]

SKILLS = [
    ("Perceptual description", "Record what is visible/audible (medium, material, scale, "
     "composition, duration) without judgment; guard against over-interpretation.", "Sontag"),
    ("Iconographic reading", "Three layers — pre-iconographic, iconographic, iconological "
     "— with feedback between them.", "Panofsky"),
    ("Sign analysis", "Signifier/signified; denotation vs connotation; syntagmatic & "
     "paradigmatic relations.", "Barthes"),
    ("Paratextual mapping", "Title, caption, catalogue text, exhibition setting, "
     "statements, reception as thresholds.", "Genette, Birnbaum"),
    ("Conceptual analysis", "Decompose concepts into components, then recompose.",
     "Beaney, Descartes"),
    ("Reception tracking", "Horizon of expectations per period; how readings changed.",
     "Jauss"),
]

CONTROL_SKILLS = [
    ("Anti-reductionism", "Do not turn the work into a mere key or code; return to the "
     "sensuous surface; state when interpretation would flatten the work.", "Sontag"),
    ("Plurality & confidence", "Several readings, each labelled with its perspective and "
     "method, each with evidence, a confidence level, and counter-readings.", "—"),
    ("Historical grounding", "Every claim anchored to a date, source or visible feature.",
     "Birnbaum"),
    ("Reflexivity", "State the reading's own position, limits and cultural bias.", "—"),
]

PIPELINE = [
    ("Ingest", "image/text/object data and metadata"),
    ("Describe", "perceptual description + Panofsky layers"),
    ("Contextualize", "paratexts, chronology, reception"),
    ("Select", "choose a perspective × method cell, or run all nine"),
    ("Interpret", "run the chosen loop with evidence tagging"),
    ("Critique", "anti-reductionist and counter-reading checks"),
    ("Output", "structured report: claims, evidence, confidence, open questions"),
]
