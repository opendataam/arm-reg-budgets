import pytest

from arm_reg_budgets.names import clean_community, institution_key, translate_institution, transliterate


@pytest.mark.parametrize(("raw", "name", "town"), [
    ("ԳԵՂԱՆԻՍՏ", "Գեղանիստ", None), ("207001 Հրազդան ք.", "Հրազդան", True), ("ք.Տաշիր", "Տաշիր", True), ("Ն. ԴՎԻՆ", "Ներքին Դվին", None),
    ("Պ. ՍԵՎԱԿ", "Պարույր Սևակ", None), ("Ն.Կ.Աղբյուր", "Ներքին Կարմիրաղբյուր", None), ("Փ.ՎԵԴԻ", "Փոքր Վեդի", None), ("ՍԵՎԱՆ", "Սևան", None),
])
def test_clean_community(raw, name, town):
    assert clean_community(raw) == (name, town)


@pytest.mark.parametrize(("name", "en", "ru"), [
    ("Եղեգնաձոր", "Yeghegnadzor", "Егегнадзор"), ("Ոսկեվան", "Voskevan", "Воскеван"), ("Գեղանիստ", "Geghanist", "Геганист"),
    ("Նոր Հաճն", "Nor Hachn", "Нор Ачн"), ("Մասիս", "Masis", "Масис"), ("Ջրահովիտ", "Jrahovit", "Джраовит"),
])
def test_transliterate(name, en, ru):
    assert (transliterate(name, "en"), transliterate(name, "ru")) == (en, ru)


def test_institution():
    text = "«Հրազդանի Պ.Սևակի անվան N8 հիմնական դպրոց» ՊՈԱԿ-ի"
    assert translate_institution(text, "en") == "Hrazdan Basic School No. 8 named after P. Sevak, SNCO"
    assert translate_institution(text, "ru") == "Основная школа № 8 имени П. Севака (Раздан), ГНКО"
    assert institution_key("«Գավառի թիվ 5 հիմնական դպրոց» ՊՈԱԿ") == institution_key("Գավառի N 5 հիմնական դպրոց ՊՈԱԿ-ի")
