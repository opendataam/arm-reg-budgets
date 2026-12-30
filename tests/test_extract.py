from arm_reg_budgets import translations
from arm_reg_budgets.extract import read_xml_workbook
from arm_reg_budgets.fetch import detect_format
from arm_reg_budgets.translations import glossary, lookup, off_topic, suspicious

XML = """<?xml version="1.0"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
 <Worksheet ss:Name="Հատված 1"><Table>
  <Row><Cell ss:MergeAcross="1"><Data ss:Type="String">Եկամուտներ</Data></Cell><Cell><Data ss:Type="Number">1000</Data></Cell></Row>
  <Row ss:Index="4"><Cell ss:Index="3"><Data ss:Type="Number">2.5</Data></Cell></Row>
 </Table></Worksheet>
 <Worksheet ss:Name="Old"><Table><Row><Cell><Data ss:Type="Number">1</Data></Cell></Row></Table>
  <WorksheetOptions xmlns="urn:schemas-microsoft-com:office:excel"><Visible>SheetHidden</Visible></WorksheetOptions></Worksheet>
</Workbook>"""


def test_xml_workbook(tmp_path):
    path = tmp_path / "book.xls"
    path.write_text(XML, encoding="utf-8")
    assert detect_format(path.read_bytes()[:4096]) == "xml_spreadsheet"
    cells, merged = read_xml_workbook(path)
    assert [(c["sheet_no"], c["row_no"], c["col_no"], c["value_num"] or c["value_text"], c["sheet_visible"]) for c in cells] == [
        (1, 1, 1, "Եկամուտներ", True), (1, 1, 3, 1000.0, True), (1, 4, 3, 2.5, True), (2, 1, 1, 1.0, False)]
    assert merged == [{"sheet_no": 1, "r1": 1, "c1": 1, "r2": 1, "c2": 2}]


def test_glossary_has_only_the_terms_of_the_text():
    assert "ЗАО" in glossary("Վեոլիա ջուր ՓԲԸ")
    assert "STEM" in glossary("ԲՏՃՄ հավելավճար")
    assert glossary("Սեղան") == ""


def test_lookup_joins_the_levels_of_a_name():
    records = {"սեղան": {"hy": "Սեղան", "en": "Table", "ru": "Стол", "method": "manual"}}
    assert lookup(records, "Սեղան > 5", "en") == ("Table > 5", "manual")
    assert lookup(records, "Աթոռ", "en") == (None, None)


def test_answers_that_are_not_translations():
    assert suspicious("Սեղան", "I am a professional Armenian translator", "en")
    assert suspicious("Սեղան", "Սեղան", "en")
    assert not suspicious("Սեղան", "Table", "en")


def test_answers_that_moved_to_another_line():
    assert off_topic("Լուսավորության ծախս", "Текущий ремонт зданий", "ru")
    assert not off_topic("Լուսավորության ծախս", "Расходы на освещение", "ru")
    assert not off_topic("Սպունգ", "Губка", "ru")


def test_moved_batch_is_translated_one_by_one(monkeypatch):
    single = {"Բնական գազ": "Natural gas", "Սպունգ": "Sponge", "Վառելիք": "Fuel"}

    def ask(prompt, limit):
        if "@@1@@" in prompt:
            return "@@1@@ Natural gas\n@@2@@ Fuel\n@@3@@ Chairs"
        return single[prompt.rsplit("\n", 1)[1]]

    monkeypatch.setattr(translations, "ask", ask)
    assert translations.translate_batch(["Բնական գազ", "Սպունգ", "Վառելիք"], "en") == ["Natural gas", "Sponge", "Fuel"]


def test_place_names_come_from_the_reference_tables():
    record = translations.memory()[translations.label_key("Աշոցք")]
    assert (record["en"], record["ru"]) == ("Ashotsk", "Ашоцк")


def test_route_between_two_places():
    records = translations.memory()
    assert lookup(records, "Վանաձոր-Թումանյան", "ru")[0] == "Ванадзор-Туманян"
    assert lookup(records, "Վանաձոր-գրասենյակ", "ru")[0] is None


def test_only_checked_machine_translations_are_marked():
    labels, records = translations.read_csv(translations.LABELS), translations.memory()
    for key, record in records.items():
        if record["method"].startswith("lmstudio"):
            assert record["method"].endswith("_checked") == (labels[key]["reviewed"] == "true")
