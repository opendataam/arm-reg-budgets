import pytest

from arm_reg_budgets.labels import clean_label, sentence_case


@pytest.mark.parametrize(("raw", "dates", "clean"), [
    ("ԸՆԴԱՄԵՆԸ ԳՈՐԾԱՌՆԱԿԱՆ ԾԱԽՍԵՐ (տող 3.1+տող 3.2+տող 3.3+տող 3.4+տող 3.5)", False, "Ընդամենը գործառնական ծախսեր"),
    ("ընդամենը (6+7)", True, "ընդամենը"),
    ("աշխատա-վարձ", True, "աշխատավարձ"),
    ("2.1. Ընթացիկ նորոգում, որից՝", False, "Ընթացիկ նորոգում"),
    ("Պարտքի մնացորդը 01.10.2012 թ. դրությամբ > աշխատա-վարձ", True, "Պարտքի մնացորդը > աշխատավարձ"),
    ("Հաստիքների թիվը 01 փետրվարի 2013 թ. դրությամբ", True, "Հաստիքների թիվը"),
    ("5 ամիս", True, "5 ամիս"),
])
def test_clean_label(raw, dates, clean):
    assert sentence_case(clean_label(raw, dates)) == clean


def test_canonical_map_joins_spelling_variants_only():
    from arm_reg_budgets.labels import canonical_map

    counts = {
        "Ընդամենը դրամական միջոցների ելքեր": 10, "Ընդամենը դրամական միջոցների մուտքեր": 9, "Ընդամենը դրամական միջոցնէրի ելքեր": 1,
        "Գրասենյակային նյութեր": 5, "գրասենյակային  նյութեր": 1,
    }
    result = canonical_map(counts)
    assert result["Ընդամենը դրամական միջոցների մուտքեր"] == "Ընդամենը դրամական միջոցների մուտքեր"
    assert result["Ընդամենը դրամական միջոցնէրի ելքեր"] == "Ընդամենը դրամական միջոցների ելքեր"
    assert result["գրասենյակային  նյութեր"] == "Գրասենյակային նյութեր"
