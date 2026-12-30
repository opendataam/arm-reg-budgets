"""Recognition of budget lines: official line codes, labels without a code, and the few indicators the marzes add themselves."""

import csv
import functools
import re

from .. import config
from .grid import fold, squash

FORMULA_RE = re.compile(r"\(?\s*(?:բյուջ\w*\.?\s*)?(?:տող\w*\.?|[+\-/])?\s*\d{4}(?:\s*[-+,/և]+\s*(?:տող\w*\.?\s*[-+]?\s*)?\d{3,4})+\s*\+?\s*\)?", re.IGNORECASE)
CODE_RE = re.compile(r"(?:տող\w*\.?|բյուջ\w*\.?)\s*[`՝:]*\s*(\d{4})(?!\d)", re.IGNORECASE)
LEAD_CODE_RE = re.compile(r"^\W*(\d{4})\s*[.)]?\s*(?=[^\d\s])")
NUMBERING_RE = re.compile(r"^\s*(?:[ivx]+\.|\d{1,2}(?:\.\d{1,2})*\.?(?!\d)|[ա-ֆ]{1,2}\)|[աԱբԲգԳ]\.)\s*", re.IGNORECASE)

# (pattern on the folded label, code); the first match wins
RULES = [(re.compile(p), c) for p, c in (
    (r"աղբահան|աղբավճար", "M02"),
    (r"դահկ.*(վբ|վարչ)", "M08"), (r"դահկ.*(ֆբ|ֆոնդ)", "M09"), (r"^դահկ|դահկմիջոց", "M10"),
    (r"գանձված.*հողիհարկի.*ապառք", "M11"), (r"գանձված.*գույքահարկի.*ապառք", "M12"),
    (r"անշարժգույքի.*ապառք", "M16"), (r"հողիհարկի.*ապառք", "M13"), (r"գույքահարկի.*ապառք", "M14"),
    (r"ֆոնդայինբյուջեիտարեսկզբ", "M07"), (r"վարչականբյուջեիտարեսկզբ", "M06"),
    (r"սեփականեկամուտ", "M01"),
    (r"(երաժշտ|արվեստի).*դպրոց", "M03"), (r"դոտացիահամայնքներին|համայնքներինտրամադրվողայլդոտ|^այդթվումայլդոտացիա", "M04"),
    (r"ծնողական", "M15"), (r"տույժերիևտուգանքներիգումար", "M05"),
    (r"^ընդամենը(գույքահարկ)", "1111+1120"),
    (r"^(ընդամենը)?(բյուջետային)?եկամուտ(ներ|ները)?(ընդամենը)?$|^ընդամենըբյուջետայինեկամուտ", "1000"),
    (r"^գույքահարկշենք|^գույքահարկհամայնքներիվարչ", "1111"), (r"^հողիհարկ", "1112"), (r"^անշարժգույքիհարկ|^անշարժգույքիմիասնականհարկ|մուտքագրվողանշարժգույքիհարկ", "1113"),
    (r"^գույքահարկփոխադր|^փոխադրամիջոցներիհամար", "1121"), (r"^տեղականտուրք", "1131"), (r"^տեղականվճար", "1351"),
    (r"^պետականտուրք", "1151"), (r"համահարթեցման", "1251"),
)]


@functools.lru_cache
def codebook() -> dict[str, dict]:
    out = {}
    for name in ("budget_lines.csv", "extra_lines.csv"):
        with (config.REFERENCE_DIR / name).open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                out[row["line_code"]] = row
    return out


@functools.lru_cache
def children() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for code, row in codebook().items():
        if code.isdigit():
            out.setdefault(row["parent_code"], set()).add(code)
    # the totals of the forms are written as sums of the first level lines
    out["4000"] = {"4050", "5000", "6000"}
    return out


def bare(label: str) -> str:
    """Label without numbering, formulas and «այդ թվում»."""
    text = FORMULA_RE.sub(" ", squash(label))
    text = re.sub(r"\(?\s*տող\w*\.?\s*\d{4}\s*\)?", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"[,\s]*այդ\s*թվում\W*", " ", text, flags=re.IGNORECASE)
    previous = None
    while previous != text:
        previous, text = text, NUMBERING_RE.sub("", text.strip())
    return text.strip(" .,:՝`/()-")


@functools.lru_cache
def names() -> dict[str, str]:
    """Folded official name -> code; for equal names the higher line wins (its children are recognised by codes)."""
    out: dict[str, str] = {}
    for code, row in sorted(codebook().items(), key=lambda kv: (int(kv[1]["level"]), kv[0])):
        # «Ընդամենը» is the name of 8010, but in a header it is the total of the line above
        if code.isdigit() and fold(row["name_hy"]) != "ընդամենը":
            out.setdefault(fold(row["name_hy"]), code)
    return out


def formula_parent(label: str) -> str | None:
    """A sum formula names the children: «(տող 2110+տող2120+…)» -> 2100."""
    best = None
    for match in FORMULA_RE.finditer(squash(label)):
        codes = set(re.findall(r"\d{4}", match.group()))
        if len(codes) < 2:
            continue
        for parent, kids in children().items():
            common = codes & kids
            if parent and len(common) >= 2 and len(common) >= 0.6 * len(codes) and (len(common) >= 0.5 * len(kids) or len(common) >= 3):
                score = (len(common) / len(codes), len(common) / len(kids))
                if best is None or score > best[0]:
                    best = (score, parent)
    return best[1] if best else None


@functools.lru_cache(maxsize=50_000)
def resolve(label: str) -> str | None:
    """Line code of one label (a cell of a header or of a name column)."""
    text = squash(label)
    if not re.search(r"[ա-ֆԱ-Ֆ0-9]", text):
        return None
    key = fold(text)
    for pattern, code in RULES[:16]:
        if pattern.search(key):
            return code
    book = codebook()
    without = FORMULA_RE.sub(" ", text)
    explicit = [c for c in dict.fromkeys(CODE_RE.findall(without) + LEAD_CODE_RE.findall(without)) if c in book]
    combined = "+".join(sorted(explicit))
    if len(explicit) == 1:
        return explicit[0]
    if combined in book:
        return combined
    in_formula = "+".join(sorted(set(re.findall(r"\d{4}", " ".join(m.group() for m in FORMULA_RE.finditer(text))))))
    if not explicit and in_formula in book:
        return in_formula
    parent = formula_parent(text)
    name = fold(bare(text))
    by_name = names().get(name) or prefix(name)
    if parent and by_name and by_name != parent:
        # «4.7 Այլ ծախսեր (4710+4720…)»: the formula tells which of the equal names is meant
        return parent
    if parent or by_name:
        return parent or by_name
    for pattern, code in RULES[16:]:
        if pattern.search(name):
            return code
    return explicit[0] if explicit else None


def prefix(name: str) -> str | None:
    """Long names are often cut or continued: compare the first 45 letters."""
    if len(name) < 25:
        return None
    hits = {c for n, c in names().items() if len(n) >= 25 and (n.startswith(name[:45]) or name.startswith(n[:45]))}
    return hits.pop() if len(hits) == 1 else None
