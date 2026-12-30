"""Step 6: translation memory hy -> en, ru.

data/translations/overrides.csv   translations written or checked by a person, they always win
data/translations/dictionary.csv  official wording taken from related projects (Yerevan budget)
data/translations/labels.csv      everything else, translated by the local LM Studio server

Labels «A > B» are translated part by part. Nothing is sent to external services: the endpoint is http://127.0.0.1:1234.
"""

import csv
import functools
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor

import requests

from . import config
from .catalog import read_reference
from .labels import label_key

log = logging.getLogger(__name__)

FOLDER = config.DATA_DIR / "translations"
LABELS, OVERRIDES, DICTIONARY = FOLDER / "labels.csv", FOLDER / "overrides.csv", FOLDER / "dictionary.csv"
TERMS = FOLDER / "terms.csv"  # hy, en, ru: regular expressions for key terms, a check of the machine translation
FIELDS = ("hy", "en", "ru", "method", "reviewed")
URL = os.environ.get("LMSTUDIO_URL", "http://127.0.0.1:1234/v1")
MODEL = os.environ.get("LMSTUDIO_MODEL", "translategemma-12b-it")
WORKERS = int(os.environ.get("LMSTUDIO_WORKERS", "2"))
METHOD = "lmstudio_" + re.sub(r"[^a-z0-9]+", "_", MODEL.lower()).strip("_")
NAMES = {"en": "English", "ru": "Russian"}
MARKER_RE = re.compile(r"^\s*@@(\d+)@@\s*(.*)$")
ARMENIAN_RE = re.compile(r"[Ա-Ֆա-և]")
# the model answers the question or repeats the prompt instead of translating
BAD_RE = re.compile(r"professional .{0,40}translat|профессиональн\w* перевод|unable to translate|cannot translate|не могу перевести|@@", re.IGNORECASE)
# terms and abbreviations of the reports: only those that occur in the text are added to the request
GLOSSARY = (
    (r"ՊՈԱԿ", "ՊՈԱԿ = SNCO / ГНКО (state non-commercial organisation)"),
    (r"ՀՈԱԿ", "ՀՈԱԿ = CNCO / ОНКО (community non-commercial organisation)"),
    (r"ՓԲԸ", "ՓԲԸ = CJSC / ЗАО"),
    (r"ԲԲԸ", "ԲԲԸ = OJSC / ОАО"),
    (r"ՍՊԸ", "ՍՊԸ = LLC / ООО"),
    (r"ՏԻՄ", "ՏԻՄ = local self-government bodies / органы местного самоуправления"),
    (r"Բ[ՏԴ]Ճ?Մ?\b", "ԲՏՃ, ԲՏՃՄ, ԲԴՃՄ = STEM subjects / предметы STEM"),
    (r"ՀԾ", "ՀԾ = accounting software / бухгалтерская программа"),
    (r"ՍԾՏԿ|ՍԾՏԳ", "ՍԾՏԿ = territorial centre of social services / территориальный центр социальных услуг"),
    (r"ԱԱՀ", "ԱԱՀ = VAT / НДС"),
    (r"ՄԱԿ", "ՄԱԿ = UN / ООН"),
    (r"ՓՄՁ", "ՓՄՁ = SME / малые и средние предприятия"),
    (r"(?i)մարզ", "մարզ = marz / марз; մարզպետարան = regional administration / администрация марза; մարզպետ = governor / губернатор"),
    (r"(?i)համայնք", "համայնք = community / община"),
    (r"(?i)սոց", "սոց. վճար = social contribution / социальный взнос"),
    (r"(?i)դրույք", "դրույք = staff position / штатная единица"),
    (r"(?i)նախահաշ", "նախահաշիվ = estimate / смета"),
)


def glossary(text: str) -> str:
    found = [meaning for pattern, meaning in GLOSSARY if re.search(pattern, text)]
    return f"Glossary: {'; '.join(found)}. " if found else ""


def read_csv(path) -> dict[str, dict]:
    """Records by label key; a later line of the file wins."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {label_key(row["hy"]): row for row in csv.DictReader(stream) if row.get("hy")}


def write_csv(path, records: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for key in sorted(records):
            writer.writerow({field: records[key].get(field) or "" for field in FIELDS})


def place_names() -> dict[str, dict]:
    """Communities and marzes: the model would translate Ashotsk as «shares»."""
    rows = [row for name in ("communities.csv", "regions.csv") for row in read_reference(name)]
    return {label_key(row["name_hy"]): {"hy": row["name_hy"], "en": row["name_en"], "ru": row["name_ru"], "method": "place", "reviewed": "true"} for row in rows}


def memory() -> dict[str, dict]:
    out = {k: {**v, "method": v["method"] + "_checked"} if v["reviewed"] == "true" else v for k, v in read_csv(LABELS).items()}
    out.update(place_names())
    out.update({k: {**v, "method": "dictionary", "reviewed": "true"} for k, v in read_csv(DICTIONARY).items()})
    out.update({k: {**v, "method": "manual", "reviewed": "true"} for k, v in read_csv(OVERRIDES).items()})
    return out


def needs_translation(text: str | None) -> bool:
    return bool(text and ARMENIAN_RE.search(text))


def parts_of(text: str) -> list[str]:
    return [part.strip() for part in text.split(" > ") if part.strip()]


def route(records: dict[str, dict], text: str) -> dict | None:
    """«Վանաձոր-Թումանյան»: two places of the reference tables, a line of the travel expenses."""
    ends = [records.get(label_key(end)) for end in re.split(r"\s*[-–]\s*", text)]
    if len(ends) < 2 or not all(end and end["method"] == "place" for end in ends):
        return None
    return {**ends[0], "hy": text, **{lang: "-".join(end[lang] for end in ends) for lang in NAMES}}


def lookup(records: dict[str, dict], text: str | None, lang: str) -> tuple[str | None, str | None]:
    """(translation, method); None when a part is still missing."""
    if not text:
        return None, None
    whole = records.get(label_key(text))
    if whole and whole.get(lang):
        return whole[lang], whole["method"]
    out, methods = [], []
    for part in parts_of(text):
        if not needs_translation(part):
            out.append(part)
            continue
        record = records.get(label_key(part)) or route(records, part)
        if not record or not record.get(lang):
            return None, None
        out.append(record[lang])
        methods.append(record["method"])
    return " > ".join(out) or None, "+".join(sorted(set(methods))) or "copied"


@functools.lru_cache
def terms() -> list[tuple[re.Pattern, dict[str, re.Pattern]]]:
    with TERMS.open(encoding="utf-8", newline="") as stream:
        return [(re.compile(f"(?<![ա-և])(?:{row['hy']})", re.IGNORECASE), {lang: re.compile(row[lang], re.IGNORECASE) for lang in NAMES}) for row in csv.DictReader(stream)]


def off_topic(source: str, value: str, lang: str) -> bool:
    """None of the key terms of the source is in the translation: it belongs to another string."""
    expected = [target[lang] for pattern, target in terms() if pattern.search(source)]
    return bool(expected) and not any(pattern.search(value) for pattern in expected)


def suspicious(source: str, value: str | None, lang: str) -> bool:
    if not value or BAD_RE.search(value) or ARMENIAN_RE.search(value) or len(value) > 3 * len(source) + 40:
        return True
    if value.rstrip().endswith("?") and not re.search(r"[?՞]", source):
        return True
    return lang == "ru" and bool(re.search(r"[a-z]{3}", value, re.IGNORECASE)) and not re.search(r"[а-яё]", value, re.IGNORECASE)


def tidy(source: str, value: str) -> str:
    value = re.sub(r"\s+", " ", value.replace("\u0301", "").replace("**", "")).strip()
    if value.endswith(".") and not source.rstrip().endswith((".", "։")):
        value = value[:-1].rstrip()
    first = next((ch for ch in source if ch.isalpha()), "")
    if first.isupper() and value[:1].islower():
        value = value[:1].upper() + value[1:]
    return value


def ask(prompt: str, limit: int) -> str:
    response = requests.post(URL + "/chat/completions", json={
        "model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": limit, "stream": False,
    }, timeout=240)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def translate_batch(batch: list[str], lang: str) -> list[str | None]:
    target = NAMES[lang]
    body = "\n".join(f"@@{number}@@ {text}" for number, text in enumerate(batch, 1))

    def base(text: str) -> str:
        return (f"You are a professional Armenian (hy) to {target} ({lang}) translator of public finance documents. {glossary(text)}"
                "Transliterate names of places and people instead of translating them. ")

    def single(text: str) -> str | None:
        try:
            value = ask(f"{base(text)}Produce only the {target} translation, without explanations. Translate the following text:\n\n{text}", min(2048, 80 + 2 * len(text)))
        except (requests.RequestException, KeyError, ValueError):
            return None
        return None if suspicious(text, value, lang) else value

    found: dict[int, str] = {}
    try:
        answer = ask(f"{base(body)}Translate each numbered item. Return one line per item with the same @@number@@ marker and only its translation, no explanations.\n\n{body}",
                     min(4096, 200 + 2 * len(body)))
        found = {int(m[1]): m[2] for line in answer.splitlines() if (m := MARKER_RE.match(line))}
    except (requests.RequestException, KeyError, ValueError) as error:
        log.warning("Batch of %d failed: %s", len(batch), error)
    values = [found.get(number) for number in range(1, len(batch) + 1)]
    bad = [suspicious(text, value, lang) or off_topic(text, value, lang) for text, value in zip(batch, values, strict=True)]
    # the model sometimes joins two lines, and all answers after them move: then only the answers confirmed by a key term are kept
    moved = any(not suspicious(text, value, lang) and off_topic(text, value, lang) for text, value in zip(batch, values, strict=True))
    for i, text in enumerate(batch):
        if bad[i] or moved and not any(pattern.search(text) for pattern, _ in terms()):
            values[i] = single(text)
    return [tidy(text, value) if value else None for text, value in zip(batch, values, strict=True)]


def batches(texts: list[str], size: int = 8, chars: int = 900):
    batch, length = [], 0
    for text in texts:
        if batch and (len(batch) >= size or length + len(text) > chars):
            yield batch
            batch, length = [], 0
        batch.append(text)
        length += len(text)
    if batch:
        yield batch


def translate_texts(texts: list[str]) -> int:
    """Add the missing translations to labels.csv; returns the number of strings that are still without one."""
    known, labels = memory(), read_csv(LABELS)
    wanted: dict[str, str] = {}
    for text in texts:
        whole = known.get(label_key(text))
        if whole and whole.get("en") and whole.get("ru"):
            continue
        for part in parts_of(text):
            if needs_translation(part):
                wanted.setdefault(label_key(part), part[:600])
    failed = 0
    for lang in ("en", "ru"):
        pending = [(key, text) for key, text in wanted.items() if not (known.get(key) or labels.get(key) or {}).get(lang)]
        log.info("%s: %d strings to translate", lang, len(pending))
        groups = list(batches([text for _, text in pending]))
        done = 0
        with ThreadPoolExecutor(WORKERS) as pool:
            for batch, values in zip(groups, pool.map(lambda b, lang=lang: translate_batch(b, lang), groups)):
                for text, value in zip(batch, values):
                    record = labels.setdefault(label_key(text), {"hy": text, "method": METHOD, "reviewed": "false"})
                    if value:
                        record[lang] = value
                    else:
                        failed += 1
                done += len(batch)
                if done % 280 < len(batch) or done == len(pending):
                    write_csv(LABELS, labels)
                    log.info("%s: %d of %d", lang, done, len(pending))
    write_csv(LABELS, labels)
    return failed


def run() -> None:
    """Translate the labels the last build left without a translation, the frequent ones first. The step can be stopped and started again."""
    path = config.INTERIM_DIR / "untranslated.csv"
    if not path.exists():
        raise SystemExit("run the build step first: it writes the list of labels")
    with path.open(encoding="utf-8", newline="") as stream:
        texts = [row["hy"] for row in csv.DictReader(stream)]
    try:
        requests.get(URL + "/models", timeout=5).raise_for_status()
    except requests.RequestException:
        log.warning("LM Studio does not answer at %s: %d labels stay without translation", URL, len(texts))
        return
    for start in range(0, len(texts), 300):
        failed = translate_texts(texts[start:start + 300])
        log.info("%d of %d labels done, %d failed in this part", min(start + 300, len(texts)), len(texts), failed)
