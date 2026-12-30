"""Names in these tests are invented."""

import pytest

from arm_reg_budgets import people


@pytest.mark.parametrize(("text", "expected"), [
    ("Պողոսյան Աննա Կարենի արձակուրդային", "ֆիզիկական անձ արձակուրդային"),
    ("1/Աննա Պողոսյան ԱՁ 12345678", "1/ֆիզիկական անձ ԱՁ"),
    ("թղթի վճար պողոսյան աննա", "թղթի վճար ֆիզիկական անձ"),
    ("Դավթյան Աննա", "ֆիզիկական անձ"),
    ("Մշակույթի տանը գյուղի բնակիչ Աննա Պողոսյանին տարածք հանձնելու մասին", "Մշակույթի տանը գյուղի բնակիչ ֆիզիկական անձ տարածք հանձնելու մասին"),
    ("1234567890Պողոսյան Աննա", "ֆիզիկական անձ"),
])
def test_name_is_masked(text, expected):
    assert people.mask(text) == expected


@pytest.mark.parametrize("text", [
    "Ա. Պողոսյան", "Երեկոյան ուսուցում", "Թումանյան-Երևան", "Հովհաննես Թումանյանի անվան դպրոց", "Տարեվերջյան ազատ մնացորդ", "Հաշվապահ` Ա.Պողոսյան", "Հայաստանի Հանրապետության Արարատի մարզ", None,
])
def test_other_texts_stay(text):
    assert people.mask(text) == text


def test_list_of_people():
    names = ["Պողոսյան Աննա", "Պետրոսյան Կարեն", "Սարգսյան Անի"]
    assert people.is_list(names)
    assert not people.is_list(names[:2])
    assert not people.is_list(names, rows=100)


def test_identity_numbers():
    assert people.has_identity(["Սոցիալական քարտի համարը"])
    assert people.has_identity(['Տեղեկանք "Client-Treasury" համակարգով'])
    assert not people.has_identity(["Սոցիալական վճարներ"])


def test_line_with_a_surname_only():
    assert people.mask_item("Պողոսյան") == "ֆիզիկական անձ"
    assert people.mask_item("Աբովյան") == "Աբովյան"
    assert people.mask_item("Ընդամենը") == "Ընդամենը"


def test_staff_list_with_initials():
    text = {(1, 2): "Հաստիքային միավոր"} | {(row, 2): f"{letter}. Պողոսյան" for row, letter in enumerate("ԱԲԳ", 5)}
    pay = {(row, col): 100.0 for row in (5, 6, 7) for col in (3, 4)}
    assert people.is_staff_list(text, pay)
    assert not people.is_staff_list(text, {(5, 3): 100.0})
