"""Legacy Armenian 8-bit font encoding (ArmSCII-8, "Arial Armenian" layout) -> Unicode.

Many workbooks were typed in legacy fonts that draw Armenian letters in place of the Latin-1 characters 0xA2-0xFE, so a
cell holds ``Ð³Ù³ÛÝù`` instead of ``Համայնք``. Some cells mix both encodings, therefore the text is converted word by word:
a word is converted when it has legacy letters and no Unicode Armenian letter.
"""

import re

_PUNCT = {
    0xA2: "և", 0xA3: "։", 0xA4: ")", 0xA5: "(", 0xA6: "»", 0xA7: "«", 0xA8: "և", 0xA9: ".", 0xAA: "՝", 0xAB: ",", 0xAC: "-", 0xAD: "֊",
    0xAE: "…", 0xAF: "՜", 0xB0: "՛", 0xB1: "՞", 0xFE: "՚",
}
# 0xB2.. pairs (capital, small) in the order of the Armenian alphabet
_LETTERS = "ԱաԲբԳգԴդԵեԶզԷէԸըԹթԺժԻիԼլԽխԾծԿկՀհՁձՂղՃճՄմՅյՆնՇշՈոՉչՊպՋջՌռՍսՎվՏտՐրՑցՒւՓփՔքՕօՖֆ"
TABLE = {**_PUNCT, **{0xB2 + i: letter for i, letter in enumerate(_LETTERS)}}
_LEGACY = re.compile(r"[\xb2-\xba\xbc-\xfd]")
_ARMENIAN = re.compile(r"[Ա-և]")
_WORD = re.compile(r"\S+")


def is_legacy(text: str | None) -> bool:
    return bool(text) and any(_LEGACY.search(w) and not _ARMENIAN.search(w) for w in _WORD.findall(text))


def to_unicode(text: str) -> str:
    """Convert the legacy words of a string; Unicode text is returned unchanged."""
    if not text or not _LEGACY.search(text):
        return text
    whole = not _ARMENIAN.search(text)

    def fix(match: re.Match) -> str:
        word = match.group()
        if _ARMENIAN.search(word) and len(_LEGACY.findall(word)) > 1:
            # «²ÝÇավան»: only a part of the word was retyped
            return word.translate(TABLE)
        if _ARMENIAN.search(word) or not (whole or _LEGACY.search(word)):
            return word
        # a Latin word with a single accented letter is not Armenian
        if sum(c.isascii() and c.isalpha() for c in word) > len(_LEGACY.findall(word)):
            return word
        return word.translate(TABLE)

    return _WORD.sub(fix, text)
