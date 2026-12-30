"""Names of places and institutions: cleaning, transliteration into English and Russian, rule-based translation of institution names.

Machine translation turns village names into common nouns («Դդմասար» -> "Cucumber field"), so proper names are transliterated by rules.
"""

import re

from .parsers.armscii import to_unicode
from .parsers.grid import fold, squash

EN = {
    "ա": "a", "բ": "b", "գ": "g", "դ": "d", "ե": "e", "զ": "z", "է": "e", "ը": "y", "թ": "t", "ժ": "zh", "ի": "i", "լ": "l", "խ": "kh", "ծ": "ts", "կ": "k",
    "հ": "h", "ձ": "dz", "ղ": "gh", "ճ": "ch", "մ": "m", "յ": "y", "ն": "n", "շ": "sh", "ո": "o", "չ": "ch", "պ": "p", "ջ": "j", "ռ": "r", "ս": "s", "վ": "v",
    "տ": "t", "ր": "r", "ց": "ts", "ւ": "v", "փ": "p", "ք": "k", "օ": "o", "ֆ": "f", "և": "ev",
}
RU = {
    "ա": "а", "բ": "б", "գ": "г", "դ": "д", "ե": "е", "զ": "з", "է": "э", "ը": "ы", "թ": "т", "ժ": "ж", "ի": "и", "լ": "л", "խ": "х", "ծ": "ц", "կ": "к",
    "հ": "", "ձ": "дз", "ղ": "г", "ճ": "ч", "մ": "м", "յ": "й", "ն": "н", "շ": "ш", "ո": "о", "չ": "ч", "պ": "п", "ջ": "дж", "ռ": "р", "ս": "с", "վ": "в",
    "տ": "т", "ր": "р", "ց": "ц", "ւ": "в", "փ": "п", "ք": "к", "օ": "о", "ֆ": "ф", "և": "ев",
}
VOWELS = "աեէըիոօու"


def _word(word: str, lang: str) -> str:
    low = word.lower().replace("եւ", "և")
    table = EN if lang == "en" else RU
    out, i = [], 0
    while i < len(low):
        pair, char = low[i: i + 2], low[i]
        before = low[i - 1] if i else ""
        if pair == "ու":
            out.append("u" if lang == "en" else "у")
            i += 2
            continue
        if char == "յ" and lang == "ru" and i + 1 < len(low) and low[i + 1] in "աեո":
            if low[i + 1: i + 3] == "ու":
                out.append("ю")
                i += 3
                continue
            out.append({"ա": "я", "ե": "е", "ո": "йо"}[low[i + 1]])
            i += 2
            continue
        if char == "և":
            out.append({"en": "yev" if not i else "ev", "ru": "ев"}[lang])
        elif char == "ե" and lang == "en" and (not i or (before in "աեէիոօ")):
            out.append("ye")
        elif char == "ո" and not i:
            out.append("vo" if lang == "en" else "во")
        elif char == "է" and i and lang == "ru":
            out.append("е" if before not in VOWELS else "э")
        else:
            out.append(table.get(char, char))
        i += 1
    text = "".join(out)
    if word[:1].isupper() or word.isupper():
        text = text[:1].upper() + text[1:]
    return text


def transliterate(text: str, lang: str) -> str:
    def one(match: re.Match) -> str:
        # an initial: «Հ.» has no letter in Russian
        return "Г" if lang == "ru" and match.group() == "Հ" else _word(match.group(), lang)

    return re.sub(r"[Ա-Ֆա-և]+", one, text)


def capitalise(text: str) -> str:
    """ԳԵՂԱՆԻՍՏ -> Գեղանիստ, keeping the other capitals of mixed-case names."""

    def one(match: re.Match) -> str:
        word = match.group()
        if word.isupper() and len(word) > 1:
            # in capitals «և» is written «ԵՎ»: ՍԵՎԱՆ -> Սևան
            return word[:1] + word[1:].lower().replace("եվ", "և")
        return word[:1].upper() + word[1:]

    text = re.sub(r"[Ա-Ֆա-և]+", one, text)
    return re.sub(r"(?<=\s)(?:Եվ|և|Եւ)(?=\s)", "և", text)


SHORT = (
    (r"^Ն\s*[.․]\s*Կ\s*[.․]\s*Աղբյուր$", "Ներքին Կարմիրաղբյուր"), (r"^Վ\s*[.․]\s*Կ\s*[.․]\s*Աղբյուր$", "Վերին Կարմիրաղբյուր"),
    (r"^(?:Պ|Պար)\s*[.․]\s*Սևակ$", "Պարույր Սևակ"), (r"^(?:Փ|Փոք)\s*[.․]?\s+(?=[Ա-Ֆ])|^Փ[.․]\s*", "Փոքր "), (r"^(?:Մ)\s*[.․]\s*", "Մեծ "),
    (r"^(?:Վ|Վեր)(?:[.․]\s*|\s+)(?=[Ա-Ֆ])", "Վերին "), (r"^(?:Ն|Ներք)(?:[.․]\s*|\s+)(?=[Ա-Ֆ])", "Ներքին "),
)


def clean_community(text: str) -> tuple[str, bool | None]:
    """(name in title case without codes and prefixes, is a town by its prefix or suffix)."""
    name = squash(to_unicode(text)).replace("․", ".")
    name = re.sub(r"^[\d.\s]+(?=\D)", "", name)
    name = re.sub(r"[*՝`\"«»:]+", "", name).strip(" .,-")
    town = None
    if re.search(r"^ք(?:աղ)?\s*[.․]|^ք\s+(?=[Ա-Ֆ])|\sք\s*\.?$|^քաղաք\s", name, re.IGNORECASE):
        town = True
        name = re.sub(r"^ք(?:աղ)?\s*\.\s*|^ք\s+|\s+ք\s*\.?$|^քաղաք\s+", "", name, flags=re.IGNORECASE)
    elif re.search(r"^գ(?:յուղ)?\s*\.|\sգ\s*\.?$", name, re.IGNORECASE):
        town = False
        name = re.sub(r"^գ(?:յուղ)?\s*\.\s*|\s+գ\s*\.?$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s+(?:համայնք(?:ը|ի|ում)?|քաղաքային|գյուղական|համ\.)\s*.*$", "", name, flags=re.IGNORECASE)
    name = capitalise(name.strip(" .,-"))
    name = re.sub(r"\s*/\s*", "/", name)
    for pattern, full in SHORT:
        name = re.sub(pattern, full, name)
    if name.count("(") != name.count(")"):
        name = name.replace("(", " ").replace(")", " ")
    return re.sub(r"\s+", " ", name).strip(), town


def community_key(text: str) -> str:
    """Key of a community inside its marz: old names in brackets are dropped."""
    name, _ = clean_community(text)
    name = re.sub(r"[(/].*$", "", name) or name
    return fold(name)


INSTITUTION_TYPES = (
    (r"ավագ\s*դպրոց", "High School", "старшая школа"), (r"միջնակարգ\s*դպրոց|միջն?\s*[.․]?\s*դպրոց|մ/դ", "Secondary School", "средняя школа"),
    (r"հիմնական\s*դպրոց|հիմն\s*[.․]?\s*դպրոց|հ/դ", "Basic School", "основная школа"), (r"տարրական\s*դպրոց|տարր\s*[.․]?\s*դպրոց|տ/դ", "Primary School", "начальная школа"),
    (r"վարժարան", "Gymnasium", "гимназия"), (r"երաժշտական\s*դպրոց", "Music School", "музыкальная школа"), (r"արվեստի\s*դպրոց|արվեստների\s*դպրոց", "Art School", "школа искусств"),
    (r"մարզադպրոց", "Sports School", "спортивная школа"), (r"հատուկ\s*(?:կրթական\s*համալիր|դպրոց)", "Special School", "специальная школа"),
    (r"երեկոյան\s*դպրոց", "Evening School", "вечерняя школа"), (r"կրթահամալիր", "Educational Complex", "образовательный комплекс"),
    (r"քոլեջ", "College", "колледж"), (r"ուսումնարան", "Vocational School", "училище"), (r"մանկապարտեզ|մսուր", "Kindergarten", "детский сад"),
    (r"թանգարան", "Museum", "музей"), (r"պատկերասրահ", "Art Gallery", "картинная галерея"), (r"գրադարան", "Library", "библиотека"), (r"թատրոն", "Theatre", "театр"),
    (r"մշակույթի\s*(?:տուն|պալատ|կենտրոն)", "Culture House", "дом культуры"), (r"նվագախ[ու]*մբ|նվագախումբ", "Orchestra", "оркестр"), (r"երգչախումբ", "Choir", "хор"),
    (r"հիվանդանոց", "Hospital", "больница"), (r"պոլիկլինիկա", "Polyclinic", "поликлиника"), (r"բժշկական\s*կենտրոն|բկ", "Medical Centre", "медицинский центр"),
    (r"առողջության\s*(?:առաջնային\s*պահպանման\s*)?կենտրոն|աապկ", "Primary Health Care Centre", "центр первичной медико-санитарной помощи"),
    (r"բժշկական\s*ամբուլատորիա|ամբուլատորիա", "Outpatient Clinic", "амбулатория"), (r"պարարվեստի|պարի", "Dance Ensemble", "ансамбль танца"),
    (r"մանկավարժահոգեբանական\s*աջակցության\s*(?:տարածքային\s*)?կենտրոն", "Pedagogical and Psychological Support Centre", "центр педагогико-психологической поддержки"),
    (r"(?:միջն?\s*[.․]?|հանրակրթական)?\s*դպրոց", "School", "школа"),
)
LEGAL = ((r"պոակ", "SNCO", "ГНКО"), (r"հոակ", "CNCO", "ОНКО"), (r"փբը", "CJSC", "ЗАО"))


def clean_institution(text: str) -> str:
    text = squash(text).replace("<<", "«").replace(">>", "»").replace("“", "«").replace("”", "»").replace("­", "").replace("․", ".")
    text = re.sub(r'"([^"]+)"', r"«\1»", text)
    text = re.sub(r"\s*([«»])\s*", lambda m: " «" if m[1] == "«" else "» ", text)
    text = re.sub(r"^[\d.\s)]+(?=[«Ա-և])", "", text)
    text = re.sub(r"\s*[-–]\s*(?:ի|ը|ում|ների)\b", "", text)
    return re.sub(r"\s+", " ", text).strip(" -–.,:_՝`")


KEY_TYPES = (
    ("ավագ", r"ավագ\s*(?:դպրոց\w*|դպ\b\.?)?"), ("միջն", r"միջնակարգ\s*(?:դպրոց\w*|դպ\b\.?)?|միջն\s*\.?\s*(?:դպրոց\w*|դպ\b\.?)|մ/դ"), ("հիմն", r"հիմնական\s*(?:դպրոց\w*|դպ\b\.?)?|հիմն\s*\.?\s*(?:դպրոց\w*|դպ\b\.?)|հ/դ"),
    ("տարր", r"տարրական\s*(?:դպրոց\w*|դպ\b\.?)?|տարր\s*\.?\s*(?:դպրոց\w*|դպ\b\.?)|տ/դ"), ("հատուկ", r"հատուկ\s*(?:դպրոց\w*|դպ\b\.?)"), ("ԱԱՊԿ", r"առողջության\s+առաջնային\s+պահպանման\s+կենտրոն\w*|աապկ"),
    ("դպրոց", r"դպրոց\w*|դպ\b\.?"),
)


def institution_key(text: str) -> str:
    """Key of an institution: place and name without endings, type, number; «Ակունք մ/դ բ/լ» = «Ակունքի միջնակարգ դպրոց» ՊՈԱԿ."""
    low = clean_institution(text).lower().replace("hատուկ", "հատուկ")
    low = re.sub(r"[«»\"]", " ", low)
    low = re.sub(r"հայաստանի\s+հանրապետության\s+|հհ\s+|(?:արագածոտնի|արարատի|արմավիրի|գեղարքունիքի|կոտայքի|լոռու|շիրակի|սյունիքի|վայոց\s*ձորի|տավուշի)\s+մարզի\s*", "", low)
    low = re.sub(r"պետական\s+ոչ\s+առևտրային\s+կազմակերպություն\w*|(?:պոակ|հոակ)\w*|\bանվ(?:ան|\.)?(?=\s|$|n)", " ", low)
    # remarks on mountain and border settlements
    low = re.sub(r"\bբ/լ|\bա/լ|\bսահմ\w*|\bլեռ\w*|\+", " ", low)
    number = ""
    if match := re.search(r"(?:թիվ|№|n[օo]?)\s*\.?\s*(\d+)|(?<!\d)(\d{1,3})(?:-րդ|-ին)?(?!\d)", low):
        number = match[1] or match[2]
        low = low[: match.start()] + " " + low[match.end():]
    kind = ""
    for name, pattern in KEY_TYPES:
        if match := re.search(pattern, low):
            kind, low = name, low[: match.start()] + " " + low[match.end():]
            break
    stems = [re.sub(r"(?<=\w{3})(?:ի|ու)$", "", word) for word in re.findall(r"[ա-և]+", low)]
    return "|".join((fold("".join(stems)), kind, number))


def _nominative(word: str) -> str:
    """Genitive of a place name to its base form: Գավառի -> Գավառ, Գյումրու -> Գյումրի."""
    if word.endswith("ու") and len(word) > 4:
        return word[:-2] + "ի"
    if word.endswith(("այի", "ոյի")):
        return word[:-2]
    if word.endswith("ի") and len(word) > 4:
        return word[:-1]
    return word


def translate_institution(text: str, lang: str, places: dict[str, tuple[str, str]] | None = None) -> str:
    """«Գավառի N 5 հիմնական դպրոց» ՊՈԱԿ -> "Gavar Basic School No. 5" SNCO."""
    index = 0 if lang == "en" else 1
    name = clean_institution(text)
    legal = next((v[index] for p, *v in LEGAL if re.search(p, name, re.IGNORECASE)), "")
    core = re.sub(r"\b(?:ՊՈԱԿ|ՀՈԱԿ|ՓԲԸ)\w*|պետական\s+ոչ\s+առևտրային\s+կազմակերպություն\w*", "", name, flags=re.IGNORECASE)
    core = re.sub(r"[«»]", " ", core)
    core = re.sub(r"ՀՀ\s+|(?:Արագածոտնի|Արարատի|Արմավիրի|Գեղարքունիքի|Կոտայքի|Լոռու|Շիրակի|Սյունիքի|Վայոց\s*ձորի|Տավուշի)\s+մարզի\s*", "", core, flags=re.IGNORECASE)
    kind = None
    for pattern, *titles in INSTITUTION_TYPES:
        if match := re.search(pattern + r"\w*", core, re.IGNORECASE):
            kind = titles[index]
            core = core[: match.start()] + " " + core[match.end():]
            break
    number = ""
    if match := re.search(r"(?:թիվ|№|N[օoO]?|No)\s*\.?\s*(\d+)(?:-?(?:րդ|ին)(?![ա-և]))?|(?<!\d)(\d{1,3})(?:-րդ|-ին)?(?!\d)", core, re.IGNORECASE):
        number = match[1] or match[2]
        core = core[: match.start()] + " " + core[match.end():]
    named = ""
    if match := re.search(r"([Ա-Ֆ][^«»]*?)\s*անվ(?:ան|\.)?(?=\s|$)", core):
        named = match[1].strip()
        core = core[: match.start()] + " " + core[match.end():]
        words = named.split()
        # «Հրազդանի Պ. Սևակի անվան»: the first word is the place
        if len(words) > 1 and words[0].endswith(("ի", "ու")) and not re.search(r"[.․]$", words[0]):
            core = words[0] + " " + core
            named = " ".join(words[1:])
        elif match2 := re.match(r"(\S+(?:ի|ու))\s+(.+)", named):
            core, named = match2[1] + " " + core, match2[2]
        named = " ".join(_nominative(w) if i == len(named.split()) - 1 else w for i, w in enumerate(named.split()))
    place = " ".join(_nominative(w) if i == len(core.split()) - 1 else w for i, w in enumerate(core.split()))
    place = capitalise(squash(place).strip(" .,-–՝/"))
    known = (places or {}).get(fold(place))
    place_out = known[index] if known else transliterate(place, lang)
    named_out = re.sub(r"\.(?=\w)", ". ", transliterate(capitalise(named), lang))
    if lang == "ru" and re.search(r"[бвгджзклмнпрстфхцчшщ]$", named_out):
        named_out += "а"
    if not kind:
        base = transliterate(capitalise(squash(re.sub(r"[«»]", " ", name))), lang)
        return base
    if lang == "en":
        result = " ".join(x for x in (place_out, kind, f"No. {number}" if number else "", f"named after {named_out}" if named_out else "") if x)
    else:
        kind = kind[:1].upper() + kind[1:]
        result = " ".join(x for x in (kind, f"№ {number}" if number else "", f"имени {named_out}" if named_out else "", f"({place_out})" if place_out else "") if x)
    return f"{result}, {legal}" if legal else result
