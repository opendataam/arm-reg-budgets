"""Wording of items and column captions brought to one form before they become dimension members and are translated."""

import re

from rapidfuzz import fuzz, process

from .parsers.grid import fold, squash

MONTHS = r"(?:հունվար|փետրվար|մարտ|ապրիլ|մայիս|հունիս|հուլիս|օգոստոս|սեպտեմբեր|հոկտեմբեր|նոյեմբեր|դեկտեմբեր)\w*"
YEAR = r"(?:19|20)\d\d\s*(?:թվականի?\w*|թվ\.?|թ\s*[.․]?\s*(?:-?\s*ի)?)?"
AS_OF = r"\s*(?:[-–]?\s*ի?\s*դրությամբ?|դրությամբ?)?"
DATE_RE = re.compile(
    rf"(?:առ\s*)?(?:\d{{1,2}}\s*[.․/]\s*\d{{1,2}}\s*[.․/]\s*(?:19|20)?\d\d\s*(?:թվականի?|թ\s*[.․]?)?(?:\s*-?\s*ի)?{AS_OF}"
    rf"|(?:{YEAR}\s*)?[«\"<]*\s*\d{{1,2}}\s*[»\">]*\s*{MONTHS}\s*(?:{YEAR})?{AS_OF}"
    rf"|(?:{YEAR}\s*)?{MONTHS}\s*[«\"<]*\s*\d{{1,2}}\s*[»\">]*\s*-?\s*ի?\s*(?:{YEAR})?{AS_OF})",
    re.IGNORECASE,
)
TERM = r"(?:(?:տող(?:եր)?|ս(?:յուն(?:ակ)?)?|կետ)\s*[.․`՝]?\s*)?\d+(?:\.\d+)*"
FORMULA_RE = re.compile(rf"[(/`՝]?\s*{TERM}\s*=\s*{TERM}(?:\s*[-+–*/]\s*{TERM})*\s*[)/]?|[(/`՝]?\s*{TERM}(?:\s*[-+–*/,]+\s*{TERM})+\s*[)/]?(?!\s*(?:թ|ամ))")
WORDS = (
    (r"աշխատա\s*-\s*վարձ", "աշխատավարձ"), (r"ձեվով", "ձևով"), (r"ՏԻՄ\s*-\s*երին", "ՏԻՄ-երին"), (r"ՏԻՄ\s*-\s*ին(?!\w)", "ՏԻՄ-երին"), (r"ՏԻՄ\s*-\s*ի(?!\w)", "ՏԻՄ-ի"), (r"Ընդամենը(?=[ա-և])", "Ընդամենը "), (r"\s*\(\s*պարտքը\s*\)", ""),
    # «կոմունալ ծառ» is a service, not a tree
    (r"(?<=[ա-և.] )ծառ(?:այ)?\s*\.?\s*(?=$|\d{4})", "ծառայություններ"), (r"(?<=[ա-և.] )նյութ\s*\.?\s*$", "նյութեր"), (r"(?<=[ա-և)])\s*\d{4}\s*$", ""),
    (r",?\s*(?:այդ\s*թվում|որից|այդ\s*թվում՝\s*որից)\s*[`՝:]*\s*$", ""), (r"\s+թ\s*\.\s*(?=դրությ)|\s+թթ?\s*\.?\s*$", " "), (r"\s*դրությամբ?\s*$", ""),
    (r"^այդ\s*թվում\s*[`՝:]*\s+(?=\S)", ""), (r"^որից\s*[`՝:]*\s+(?=\S)", ""),
)
WORDS = tuple((re.compile(pattern, re.IGNORECASE), new) for pattern, new in WORDS)


def clean_label(text: str | None, dates: bool = False) -> str:
    """One line without numbering, formulas and trailing punctuation; with `dates` the reference date is dropped too."""
    text = squash(text).replace("\u00ad", "").replace("<<", "«").replace(">>", "»").replace("․", ".")
    text = FORMULA_RE.sub(" ", text)
    if dates:
        text = DATE_RE.sub(" ", text)
        text = re.sub(rf"\b{YEAR}(?=\s|$|[>,)])", " ", text)
    for pattern, new in WORDS:
        text = " > ".join(pattern.sub(new, part) or part for part in text.split(" > "))
    # «85.980 և ավելի» is an amount, not numbering
    text = re.sub(r"^\W*(?!\d{2,3}[. ]\d{3}(?!\d))(?:\d{1,2}(?:\.\d{1,2})*\s*[.)]|[IVX]{1,4}\s*[.)])\s*", "", text)
    text = re.sub(r"(?<=[ա-և])-\s+(?=[ա-և])", "", text)
    text = re.sub(r"\(\s*\)|/\s*/|«\s*»", " ", text)
    text = re.sub(r"\s+([,.:»)])", r"\1", re.sub(r"\s+", " ", text))
    text = re.sub(r"(?:\s*>\s*)+", " > ", text)
    return text.strip(" -–՝`'.,:;*>_|+=/\\՟")


def sentence_case(text: str) -> str:
    """ԸՆԴԱՄԵՆԸ ԾԱԽՍԵՐ -> Ընդամենը ծախսեր; mixed case is left alone, abbreviations up to four letters stay capital."""
    letters = [ch for ch in text if ch.isalpha()]
    if len(letters) < 6 or sum(ch.isupper() for ch in letters) < 0.7 * len(letters):
        return text
    keep = {"ՀՀ", "ՊՈԱԿ", "ՀՈԱԿ", "ՏԻՄ", "ՓԲԸ", "ԱԱՊԿ", "ՀԿ", "ԱԱՀ", "ՍՊԸ", "ԲԲԸ", "ԴԱՀԿ", "ՔԿԱԳ"}
    words = [w if w.strip("()«»,.-:՝`") in keep else w.lower().replace("եվ", "և") if w.lower() == "եվ" else w.lower() for w in text.split(" ")]
    out = " ".join(words)
    for index, char in enumerate(out):
        if char.isalpha():
            return out[:index] + char.upper() + out[index + 1:]
    return out


def label_key(text: str) -> str:
    return fold(text)[:300]


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)


def _same_words(a: str, b: str) -> bool:
    """The variants differ only by spelling: every word has its pair («ելքեր» and «մուտքեր» have not)."""
    one, two = re.findall(r"[ա-և]+", a.lower()), re.findall(r"[ա-և]+", b.lower())
    if len(one) != len(two) or not one:
        return fuzz.ratio("".join(one), "".join(two)) >= 97
    return all(x == y or (min(len(x), len(y)) > 3 and fuzz.ratio(x, y) >= 78) for x, y in zip(one, two))


def canonical_map(counts: dict[str, int], known: dict[str, str] | None = None) -> dict[str, str]:
    """Label -> its most frequent spelling. `known` (key -> label) are spellings that have a checked translation, they are preferred."""
    by_key: dict[str, dict[str, int]] = {}
    for text, count in counts.items():
        by_key.setdefault(label_key(text), {})[text] = count
    heads, names = [], []
    for key, text in (known or {}).items():
        heads.append(key)
        names.append(text)
    chosen = {}
    for key in sorted(by_key, key=lambda k: (-sum(by_key[k].values()), k)):
        text = max(by_key[key], key=lambda t: (by_key[key][t], t))
        if known and key in known:
            chosen[key] = known[key]
            continue
        match = None
        if len(key) > 7:
            for _, _, index in process.extract(key, heads, scorer=fuzz.ratio, score_cutoff=90, limit=4):
                if _digits(names[index]) == _digits(text) and _same_words(names[index], text):
                    match = names[index]
                    break
        chosen[key] = match or text
        if not match:
            heads.append(key)
            names.append(text)
    return {text: chosen[label_key(text)] for text in counts}
