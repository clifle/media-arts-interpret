"""Registry of VIDA web sources and the harvest driver.

Combines:
- Edition catalogue PDFs (Monoskop) parsed by vida_web.parse_edition_pdf.
- The Daniel G. Andújar archive page for VIDA 7.0 (clean prose; parsed here).
- A small curated supplement for editions documented only in press/archives
  (e.g. Cornell's VIDA 6.0 first/third prizes), each with its source URL.

Output: data/vida/vida_works.jsonl  (+ the platform Excel via export).
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

import httpx

from app.harvester.vida_web import VidaWork, _clean, _tags_from_text, parse_edition_pdf

UA = "media-arts-interpret-research/0.1 (academic; VIDA media-art catalogue)"

# --- PDF editions available on Monoskop ----------------------------------
PDF_EDITIONS = [
    {
        "edition": "VIDA 4.0",
        "year": "2001",
        "file": "vida_4.0.pdf",
        "url": "https://monoskop.org/images/6/67/VIDA_4.0_Art_%26_Artificial_Life_International_Competition.pdf",
    },
    {
        "edition": "VIDA 13.2",
        "year": "2011",
        "file": "vida_13.2.pdf",
        "url": "https://monoskop.org/images/1/15/VIDA_13.2_Awarded_Projects_2011.pdf",
    },
]

# --- Andújar archive: VIDA 7.0 ------------------------------------------
ANDUJAR_VIDA70 = "https://danielandujar.org/2004/11/09/vida-70-2004-2/"

# Prize-section markers in the Andújar Spanish prose.
_ANDUJAR_PRIZES = [
    ("PRIMER PREMIO EX AEQUO", "Primer premio ex aequo"),
    ("SEGUNDO PREMIO", "Segundo premio"),
    ("TERCER PREMIO EX AEQUO", "Tercer premio ex aequo"),
    ("TERCER PREMIO", "Tercer premio"),
    ("MENCIONES HONORÍFICAS", "Mención honorífica"),
    ("INCENTIVO PARA NUEVAS PRODUCCIONES", "Incentivo para nuevas producciones"),
    ("INCENTIVO PARA INVESTIGACIÓN", "Incentivo para investigación"),
]


def harvest_pdfs(pdf_dir: Path) -> list[VidaWork]:
    works: list[VidaWork] = []
    for e in PDF_EDITIONS:
        path = pdf_dir / e["file"]
        if path.exists():
            works.extend(parse_edition_pdf(path, e["edition"], e["year"], e["url"]))
    return works


def harvest_andujar_vida70() -> list[VidaWork]:
    """Parse the VIDA 7.0 artworks from the Andújar archive prose.

    Format per work:  Artist line  /  Title line  /  Country line  /  description,
    grouped under Spanish prize headers.
    """
    r = httpx.get(ANDUJAR_VIDA70, headers={"User-Agent": UA}, timeout=40, follow_redirects=True)
    r.encoding = r.encoding or "utf-8"
    text = r.text
    # strip html tags crudely to lines
    body = re.sub(r"<script.*?</script>", " ", text, flags=re.S | re.I)
    body = re.sub(r"<style.*?</style>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<[^>]+>", "\n", body)
    body = re.sub(r"&nbsp;", " ", body)
    body = re.sub(r"&#8217;|&#8216;", "'", body)
    lines = [_clean(ln) for ln in body.splitlines()]
    lines = [ln for ln in lines if ln and ln != "."]

    # find the start (jury paragraph) and iterate.
    works: list[VidaWork] = []
    current_prize = None
    i = 0
    n = len(lines)
    # Known VIDA 7.0 countries to anchor artwork blocks.
    country_re = re.compile(
        r"^(EEUU|España|Canadá|Gran Bretaña|Italia|México|Perú|Argentina|Taiwan|"
        r"El Salvador|México y Canadá|Taiwan, vive en Paris|Estados Unidos)\.?$"
    )
    while i < n:
        ln = lines[i]
        up = ln.upper()
        matched_prize = next((lab for key, lab in _ANDUJAR_PRIZES if key in up), None)
        if matched_prize:
            current_prize = matched_prize
            i += 1
            continue
        if country_re.match(ln) and i >= 2:
            country = ln.rstrip(".")
            title = lines[i - 1]
            artist = lines[i - 2]
            # description: following lines until next country/prize/"MÁS INFORMACIÓN"
            desc = []
            k = i + 1
            while k < n:
                s = lines[k]
                if (
                    country_re.match(s)
                    or any(key in s.upper() for key, _ in _ANDUJAR_PRIZES)
                    or "MÁS INFORMACIÓN" in s.upper()
                    or "Related Images" in s
                ):
                    break
                # next block begins when a country is 2 lines ahead
                if k + 2 < n and country_re.match(lines[k + 2]):
                    desc.append(s)
                    k += 1
                    continue
                desc.append(s)
                k += 1
            description = _clean(" ".join(desc))
            if artist and title and len(title) < 120:
                works.append(
                    VidaWork(
                        edition="VIDA 7.0", year="2004", prize=current_prize,
                        artist=artist, title=title, country=country,
                        description=description, source_url=ANDUJAR_VIDA70,
                        source_name="Daniel G. Andújar Archive",
                        tags=_tags_from_text(title + " " + description),
                    )
                )
            i = k
        else:
            i += 1
    return works


# --- Curated supplement (documented only in press/archives) --------------
CURATED: list[VidaWork] = [
    VidaWork(
        edition="VIDA 6.0", year="2003", prize="First prize ex aequo",
        artist="France Cadet", title="Dog [Lab] 01", country="France",
        description=(
            "A series of robotic dogs reprogrammed as a commentary on genetic "
            "engineering and transgenic animals; one of two works sharing first "
            "prize in VIDA 6.0."
        ),
        source_url="https://archives.library.cornell.edu/repositories/2/resources/7484",
        source_name="Cornell University Library archive",
        tags=["robotics", "bioart", "installation"],
    ),
    VidaWork(
        edition="VIDA 6.0", year="2003", prize="First prize ex aequo",
        artist="Stanza", title="The Central City", country="UK",
        description=(
            "A generative, networked artwork modelling an evolving virtual city; "
            "shared first prize in VIDA 6.0."
        ),
        source_url="https://archives.library.cornell.edu/repositories/2/resources/7484",
        source_name="Cornell University Library archive",
        tags=["net art", "generative", "software art"],
    ),
    VidaWork(
        edition="VIDA 6.0", year="2003", prize="Third prize",
        artist="Ethan Bordeaux, Ben Recht, Noah Vawter, Brian Whitman",
        title="Concrete Music", country="USA",
        description="A sound/software work awarded third prize in VIDA 6.0.",
        source_url="https://archives.library.cornell.edu/repositories/2/resources/7484",
        source_name="Cornell University Library archive",
        tags=["sound art", "software art"],
    ),
    VidaWork(
        edition="VIDA 3.0", year="2000", prize="First prize",
        artist="Ken Rinaldo", title="Autopoiesis", country="USA",
        description=(
            "A robotic sound sculpture of interactive arm-like structures that "
            "respond to viewers and to each other, exhibiting emergent group "
            "behaviour; first prize at the VIDA 3.0 Artificial Life Competition."
        ),
        source_url="https://monoskop.org/Ken_Rinaldo",
        source_name="Monoskop",
        tags=["robotics", "interactive", "installation", "sound art"],
    ),
]


def harvest_all(pdf_dir: Path) -> list[VidaWork]:
    works = harvest_pdfs(pdf_dir)
    try:
        works.extend(harvest_andujar_vida70())
    except Exception as e:  # noqa: BLE001
        print(f"  ! andujar 7.0 failed: {e}")
    works.extend(CURATED)
    # de-duplicate by (edition,title,artist)
    seen = set()
    unique = []
    for w in works:
        key = (w.edition, w.title.lower(), w.artist.lower())
        if key not in seen:
            seen.add(key)
            unique.append(w)
    return unique


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--pdf-dir", default="data/vida/pdfs")
    p.add_argument("--out", default="data/vida/vida_works.jsonl")
    args = p.parse_args()

    works = harvest_all(Path(args.pdf_dir))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for w in works:
            fh.write(json.dumps(asdict(w), ensure_ascii=False) + "\n")
    print(f"Wrote {len(works)} VIDA works to {out}")
    from collections import Counter
    print("by edition:", dict(Counter(w.edition for w in works)))
    print("spanish:", sum(1 for w in works if (w.country or "").lower() in ("spain", "españa")))
