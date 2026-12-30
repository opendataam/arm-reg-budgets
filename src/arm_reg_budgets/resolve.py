"""Step 5: decide for every sheet what it is about -> data/interim/resolved/*.parquet.

For each sheet: marz, reporting period, community or institution, whether it is loaded and its rank among competing sources.

Period of a sheet. The title of the document (T) and the heading of the sheet (H) may disagree, because workbooks are copied from month
to month and old sheets stay in them:
  H = T, or only one of them is known   -> that period
  H <> T, another sheet of T exists     -> the sheet is a stale copy, it keeps its own period H with the lowest rank
  H <> T, values repeat the data of H   -> the same
  H <> T otherwise                      -> the heading was not updated, period T
"""

import csv
import functools
import json
import logging
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import PurePosixPath

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from . import config
from .catalog import read_catalog
from .names import clean_community, clean_institution, community_key, institution_key, transliterate
from .parse import PARSED_DIR, with_context
from .parsers.grid import fold, squash
from .parsers.period import MONTHS, dates_in, years_of
from .parsers.period import parse as parse_period

log = logging.getLogger(__name__)

RESOLVED_DIR = config.INTERIM_DIR / "resolved"
MATRIX = ("community_matrix", "community_indicator")
ITEMS = ("item_table", "institution_matrix")
REGION_KINDS = {"admin_budget", "report", "mtef"}
# rank of a sheet when several sheets report the same figure
FOREIGN, STALE, RESOLVED, SINGLE, AGREED = -1, 0, 1, 2, 3
AMENDED_RE = re.compile(r"փոփոխ|ճշտ|լրացում|popox|jshtv|chshtv|ճշգրտ", re.IGNORECASE)

SCHEMA = pa.schema([
    ("sheet_id", pa.string()), ("region_code", pa.string()), ("fiscal_year", pa.int32()), ("months", pa.int32()), ("as_of_date", pa.date32()),
    ("period_rule", pa.string()), ("rank", pa.int32()), ("community_id", pa.string()), ("institution_id", pa.string()), ("statement", pa.string()),
    ("version", pa.string()), ("target", pa.string()), ("status", pa.string()),
])

# kinds of institution statements by the heading of the sheet; the first match wins
STATEMENTS = (
    ("debts", r"դեբիտոր\w*\s*(պարտ|և|,|եվ)|կրեդիտորական.{0,20}պարտք|պարտքերի\s*(և|եվ)\s*պարտավ"),
    ("balance_sheet", r"հաշվեկշիռ|հաշվեկշռ"),
    ("cash_flow", r"դրամական\s*(միջոցների\s*)?հոսքեր"),
    ("financial_results", r"ֆինանսական\s*արդյունք|ֆինանսատնտեսական\s*գործունե"),
    ("subsidy_report", r"սուբսիդիայի\s*ծախս"),
    ("assets", r"գույքագր|հիմնական\s*միջոց|գույքի\s*(ցանկ|ցուցակ)|մնացորդային\s*արժեք"),
    ("execution", r"կատարողական|կատարման|դրամարկղային|տեղեկանք|հաշվետվություն|փաստացի"),
    ("estimate", r"նախահաշիվ|նախահաշվ|եկամուտների\s*(ու|և|եվ)\s*ծախսերի|բյուջե"),
)


def read_reference(name: str) -> list[dict]:
    with (config.REFERENCE_DIR / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class Places:
    """Communities of each marz by any spelling met in the sources."""

    def __init__(self) -> None:
        self.rows = read_reference("communities.csv")
        self.exact: dict[str, dict[str, str]] = defaultdict(dict)
        self.base: dict[str, dict[str, str]] = defaultdict(dict)
        self.latin: dict[str, list[tuple[str, str]]] = defaultdict(list)
        ids = {(row["region_code"], row["name_hy"]): row["community_id"] for row in self.rows}
        homonyms = Counter((row["region_code"], community_key(row["name_hy"])) for row in self.rows)
        for row in self.rows:
            region = row["region_code"]
            self.exact[region].setdefault(self._full(row["name_hy"]), row["community_id"])
            key = community_key(row["name_hy"])
            if homonyms[region, key] == 1:
                self.base[region].setdefault(key, row["community_id"])
            for name in [row["name_hy"], *[n for n in row["former_names"].split(";") if n.strip()]]:
                self.latin[region].append((skeleton(transliterate(name, "en")), row["community_id"]))
        # an old name never hides a community that has this name now
        for row in self.rows:
            for name in filter(None, map(str.strip, row["former_names"].split(";"))):
                self.exact[row["region_code"]].setdefault(self._full(name), row["community_id"])
        for row in read_reference("community_aliases.csv"):
            target = ids.get((row["region_code"], row["name_hy"]))
            if target is None:
                log.warning("Alias of an unknown community: %s", row)
                continue
            self.exact[row["region_code"]][self._full(row["alias_hy"])] = target
            self.latin[row["region_code"]].append((skeleton(transliterate(row["alias_hy"], "en")), target))

    @staticmethod
    def _full(text: str) -> str:
        return fold(clean_community(text)[0])

    @functools.cache  # noqa: B019 - one instance per run
    def find(self, region: str, text: str) -> str | None:
        key = community_key(text)
        found = self.exact[region].get(self._full(text)) or self.base[region].get(key) or self.exact[region].get(key)
        if not found and (inner := re.search(r"[(/]\s*([^()/]{3,})\s*[)/]?\s*$", text)):
            # «Խալաջ/Աճանան/»: the present name is in brackets
            found = self.exact[region].get(self._full(inner[1])) if "շրջ" not in inner[1].lower() else None
        return found

    def in_text(self, region: str, text: str) -> str | None:
        """«ՇՆՈՂ ՀԱՄԱՅՆՔԻ 2019 ԹՎԱԿԱՆԻ ԲՅՈՒՋԵ» -> Շնող."""
        text = squash(re.sub(r"[_*«»\"`՝,;:0-9]+", " ", text))
        for match in re.finditer(r"([Ա-Ֆա-և][Ա-Ֆա-և.\-/ ]{1,60}?)\s*(?:\([^)]*\)\s*)?(?:խոշորացված)?\s*(?:քաղաքային|գյուղական)?\s*(?:[հh]ամայնք|գյուղապետ|քաղաքապետ)", text, re.IGNORECASE):
            words = re.sub(r"(?i)\s+(?:քաղաքային|գյուղական)$", "", match[1].strip()).split()
            for count in (3, 2, 1):
                if len(words) < count:
                    continue
                for form in nominatives(" ".join(words[-count:])):
                    if found := self.find(region, form):
                        return found
        return None

    def by_file_name(self, region: str, name: str) -> str | None:
        """Latin file names: «Artashavan 2019 byuje.xls»."""
        stem = PurePosixPath(name.replace("\\", "/")).stem
        for piece in (stem, *reversed(PurePosixPath(name.replace("\\", "/")).parts[:-1])):
            for form in nominatives(re.sub(r"[\d_.\-()]+", " ", piece).strip()):
                if re.search(r"[ա-ֆ]", form.lower()) and (found := self.find(region, form) or self.in_text(region, form + " համայնք")):
                    return found
            latin = re.sub(r"(?i)^v[ ._]+", "verin", re.sub(r"(?i)^n[ ._]+", "nerkin", transliterate(piece, "en"))).lower()
            words = [w for w in re.split(r"[^a-z]+", latin) if len(w) > 2 and not re.match(r"b(y|i|j)*uj|b(y|i|j)*u(q|dj|ge)|hama[yj]|popox|tarek|hast|jsh|caxs|ekam|varch|fond|doc$|xls", w)]
            scored = []
            for word in [*words, "".join(words)]:
                key = skeleton(word)
                scored += [(SequenceMatcher(None, key, latin).ratio(), community) for latin, community in self.latin[region] if abs(len(latin) - len(key)) < 4]
            best = sorted(set(scored), reverse=True)[:2]
            if best and best[0][0] >= 0.82 and (len(best) == 1 or best[1][1] == best[0][1] or best[0][0] - best[1][0] >= 0.05):
                return best[0][1]
        return None


def skeleton(text: str) -> str:
    """Common spelling of Latin transliterations: Tsaghkahovit, Caxkahovit -> cxkhvt-like key with vowels kept."""
    low = re.sub(r"[^a-z]", "", text.lower())
    for old, new in (("tsv", "cv"), ("ts", "c"), ("dz", "z"), ("gh", "x"), ("kh", "x"), ("zh", "j"), ("sh", "s"), ("ch", "c"), ("ye", "e"), ("vo", "o"), ("ph", "p"), ("th", "t"), ("q", "k"), ("w", "v"), ("ou", "u"), ("y", "")):
        low = low.replace(old, new)
    return re.sub(r"(.)\1", r"\1", low)


def nominatives(text: str) -> list[str]:
    """Possible base forms of a name in the genitive, the text itself first."""
    out = [text]
    low = text.lower()
    if low.endswith(("այի", "ոյի")):
        out.append(text[:-2])
    if low.endswith("ու"):
        out += [text[:-2] + "ի", text[:-2]]
    if low.endswith("ի"):
        out.append(text[:-1])
    if low.endswith("ան"):
        out.append(text[:-2] + "ուն")
    return out


def add_dates(year: int | None, months: int | None):
    return parse_period(f"{year}թ. {months} ամիս").as_of if year and months else None


def statement_of(text: str) -> str:
    low = squash(text).lower()
    return next((name for name, pattern in STATEMENTS if re.search(pattern, low)), "other")


SCHOOL = r"դպրոց|վարժարան|մարզադպրոց|քոլեջ|ուսումնարան|կրթահամալիր|թանգարան|գրադարան|պատկերասրահ|կենտրոն|հիվանդանոց|պոլիկլինիկա|ամբուլատորիա|մանկապարտեզ|համալիր|թատրոն|անսամբլ|խումբ|մ/դ|հ/դ|տուն|պալատ"


def institution_in(text: str) -> str | None:
    text = squash(text).replace("<<", "«").replace(">>", "»").replace("“", "«").replace("”", "»").replace("„", "«").replace("\u00ad", "")
    text = re.sub(r'"([^"]{4,120})"', r"«\1»", text)
    for match in re.finditer(r"«\s*([^«»]{4,140}?)\s*»", text):
        if re.search(SCHOOL, match[1], re.IGNORECASE):
            return f"«{match[1]}» ՊՈԱԿ"
    text = re.sub(r"[_ß<>]+", " ", text)
    match = re.search(rf"(?:կատարող\w*\W+|անվանումը\W+|մարզի\s+)([Ա-Ֆ][Ա-Ֆա-և.\-0-9 NՆ№]{{3,90}}?(?:{SCHOOL})\w*)\W*(?:ՊՈԱԿ|պետական ոչ|$|6\.)", text, re.IGNORECASE)
    return f"«{match[1]}» ՊՈԱԿ" if match else None


def load() -> tuple[duckdb.DuckDBPyConnection, list[dict]]:
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order = false")
    con.execute(f"CREATE VIEW v AS FROM read_parquet('{(PARSED_DIR / 'values').as_posix()}/*.parquet')")
    con.execute(f"CREATE TABLE s AS FROM read_parquet('{(PARSED_DIR / 'sheets').as_posix()}/*.parquet')")
    documents = {d["document_id"]: d for d in read_catalog("documents")["documents"]}
    members = {m["file_id"]: m["member_name"] for m in read_catalog("members")["members"]}
    names = [d[0] for d in con.execute("SELECT * FROM s LIMIT 0").description]
    sheets = []
    for row in con.execute("SELECT * FROM s ORDER BY file_id, sheet_no").fetchall():
        sheet = dict(zip(names, row))
        doc = documents[sheet["document_id"]]
        kinds = sorted({link["kind"] for link in doc["links"]})
        sheets.append({
            **sheet, "site_region": doc["region_code"], "kinds": kinds, "doc_title": doc["title_hy"] or "", "page_title": doc["page_title"] or "",
            "link_text": doc.get("page_link_text") or "", "member": members.get(sheet["file_id"], ""),
            "region_code": doc["region_code"], "fiscal_year": None, "months": None, "period_rule": None, "rank": SINGLE, "community_id": None,
            "institution_id": None, "statement": None, "version": None, "target": None, "status": None,
        })
    return con, sheets


def resolve_regions(con: duckdb.DuckDBPyConnection, sheets: list[dict], places: Places) -> None:
    """Names of communities show the marz of a table, whatever its heading says."""
    con.execute("CREATE TABLE names AS SELECT DISTINCT sheet_id, row_no, entity FROM v SEMI JOIN (SELECT sheet_id FROM s WHERE form IN ('community_matrix', 'community_indicator')) USING (sheet_id) WHERE NOT is_total AND entity IS NOT NULL")
    regions = [row["region_code"] for row in read_reference("regions.csv")]
    pairs = [(region, name, found) for (name,) in con.execute("SELECT DISTINCT entity FROM names").fetchall() for region in regions if (found := places.find(region, name))]
    con.register("pairs", pa.table({"region_code": [p[0] for p in pairs], "entity": [p[1] for p in pairs], "community_id": [p[2] for p in pairs]}))
    con.execute("CREATE TABLE entity_map AS FROM pairs")
    totals = dict(con.execute("SELECT sheet_id, count(DISTINCT entity) FROM names GROUP BY 1").fetchall())
    hits: dict[str, dict[str, int]] = defaultdict(dict)
    for sheet_id, region, count in con.execute("SELECT sheet_id, region_code, count(DISTINCT entity) FROM names JOIN entity_map USING (entity) GROUP BY 1, 2").fetchall():
        hits[sheet_id][region] = count
    for sheet in sheets:
        if sheet["form"] not in MATRIX:
            continue
        found, own = hits[sheet["sheet_id"]], sheet["site_region"]
        best = max(found, key=found.get) if found else None
        total = totals.get(sheet["sheet_id"], 0)
        if not best or found[best] < 0.3 * total and found.get(own, 0) < 3:
            sheet["status"] = "no_communities"
        elif found.get(own, 0) >= 0.6 * found[best]:
            continue
        elif len([r for r, n in found.items() if n >= 10]) >= 5:
            sheet["status"] = "national"
        else:
            sheet["region_code"], sheet["status"] = best, "foreign_template"
            sheet["rank"] = FOREIGN


def server_period(sheet: dict, dates: dict[str, str]):
    """Tavush: monthly files without a year. The sheet name gives the month, the date of the file on the server gives the year."""
    if not (stamp := dates.get(sheet["document_id"])):
        return None
    year, month = int(stamp[:4]), int(stamp[5:7])
    low = f"{sheet['sheet_name']}".lower()
    own = next((int(m[1]) for m in [re.search(r"(?<!\d)(0?[1-9]|1[0-2])(?!\d)", low)] if m), None) or next((i for i, name in enumerate(MONTHS, 1) if name[:4] in low), None)
    if not own:
        own = month - 1 or 12
    return parse_period(f"{year if own <= month else year - 1}թ. {own} ամիս")


def resolve_periods(con: duckdb.DuckDBPyConnection, sheets: list[dict]) -> None:
    accepted: dict[tuple, set[str]] = defaultdict(set)
    disputed = []
    path = config.CATALOG_DIR / "server_dates.json"
    dates = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for sheet in sheets:
        if sheet["form"] not in MATRIX:
            continue
        title = (parse_period(sheet["member"]) if sheet["member"] else None) or parse_period(sheet["doc_title"]) or parse_period(sheet["page_title"])
        heading = (sheet["period_year"], sheet["period_months"]) if sheet["period_year"] else None
        title = (title.year, title.months) if title else None
        if title and heading != title and title in dates_in(sheet["title_hy"]):
            heading = title
        sheet["_title"], sheet["_heading"] = title, heading
        group = (sheet["region_code"], sheet["form"], sheet["classification"])
        if sheet["rank"] == FOREIGN:
            # a sheet of another marz left in the workbook: only its own heading counts
            if heading:
                sheet["fiscal_year"], sheet["months"], sheet["period_rule"] = *heading, "other_marz"
            continue
        if heading and title and heading != title:
            disputed.append(sheet)
            continue
        period = heading or title
        if not period and (found := server_period(sheet, dates)):
            sheet["fiscal_year"], sheet["months"], sheet["rank"], sheet["period_rule"] = found.year, found.months, SINGLE, "server_date"
            accepted[group, (found.year, found.months)].add(sheet["sheet_id"])
            continue
        if not period:
            sheet["status"] = sheet["status"] or "no_period"
            continue
        sheet["fiscal_year"], sheet["months"] = period
        sheet["rank"], sheet["period_rule"] = (AGREED, "agreed") if heading and title else (SINGLE, "heading" if heading else "title")
        accepted[group, period].add(sheet["sheet_id"])
    # share of equal amounts with the accepted sheets of the period in the heading
    rows = [(d["sheet_id"], a) for d in disputed for a in accepted.get(((d["region_code"], d["form"], d["classification"]), d["_heading"]), ())]
    same: dict[str, float] = {}
    if rows:
        con.register("rivals", pa.table({"sheet_id": [r[0] for r in rows], "other_id": [r[1] for r in rows]}))
        same = dict(con.execute("""
            WITH a AS (SELECT sheet_id, entity, coalesce(line_code, item) AS line, part, measure, max(value) AS value FROM v
                       SEMI JOIN rivals USING (sheet_id) WHERE value <> 0 AND NOT is_total GROUP BY ALL),
                 b AS (SELECT sheet_id AS other_id, entity, coalesce(line_code, item) AS line, part, measure, max(value) AS other_value FROM v
                       WHERE sheet_id IN (SELECT other_id FROM rivals) AND value <> 0 AND NOT is_total GROUP BY ALL),
                 shares AS (SELECT a.sheet_id, r.other_id, avg((abs(a.value - b.other_value) < 0.06)::INT) AS share, count(*) AS cells
                            FROM a JOIN rivals r USING (sheet_id) JOIN b ON b.other_id = r.other_id AND a.entity = b.entity AND a.line = b.line AND a.part = b.part AND a.measure = b.measure
                            GROUP BY ALL)
            SELECT sheet_id, max(share) FROM shares WHERE cells >= 20 GROUP BY 1""").fetchall())
    for sheet in disputed:
        group = (sheet["region_code"], sheet["form"], sheet["classification"])
        title, heading = sheet["_title"], sheet["_heading"]
        if sheet["form"] == "community_indicator":
            period, rank, rule = heading, RESOLVED, "heading_differs"
        elif accepted.get((group, title)) or same.get(sheet["sheet_id"], 0) >= 0.95:
            period, rank, rule = heading, STALE, "stale_sheet"
        else:
            period, rank, rule = title, RESOLVED, "title_differs"
        sheet["fiscal_year"], sheet["months"], sheet["rank"], sheet["period_rule"] = *period, rank, rule


def resolve_budgets(con: duckdb.DuckDBPyConnection, sheets: list[dict], places: Places) -> None:
    """Forms with the budget of one community: the name and the year are on the cover sheet, in the title or in the file name."""
    executed = {row[0] for row in con.execute("SELECT DISTINCT sheet_id FROM v JOIN s USING (sheet_id) WHERE form = 'community_budget' AND measure = 'actual' AND value <> 0").fetchall()}
    files = defaultdict(list)
    for sheet in sheets:
        files[sheet["file_id"]].append(sheet)
    for group in files.values():
        budgets = [s for s in group if s["form"] == "community_budget"]
        if not budgets:
            continue
        first, region = group[0], group[0]["site_region"]
        covers = [s["title_hy"] or "" for s in group if s["form"] in ("text", "empty")] + [s["title_hy"] or "" for s in budgets]
        votes = Counter(found for text in covers if (found := places.in_text(region, text)))
        community = (
            places.in_text(region, first["doc_title"]) or next((f for form in nominatives(first["doc_title"].strip(" -")) if (f := places.find(region, form))), None)
            or (votes.most_common(1)[0][0] if votes else None) or (places.by_file_name(region, first["member"]) if first["member"] else None)
            or places.in_text(region, first["link_text"]) or places.find(region, first["link_text"])
        )
        own = re.sub(r"(?<!\d)2\s*0\s*([12])\s*(\d)(?!\d)", r"20\1\2", " ".join(covers))
        # the budget «as of 1 January 2019» is the budget of 2019
        year = next((y[-1] for text in (first["doc_title"], first["member"], first["page_title"], own) if (y := years_of(text))), None)
        months = 12
        period = parse_period(first["doc_title"])
        amended = bool(AMENDED_RE.search(f"{first['doc_title']} {first['member']} {transliterate(first['member'], 'en')}"))
        for sheet in budgets:
            sheet["community_id"], sheet["fiscal_year"], sheet["months"] = community, year, months
            sheet["version"] = "amended" if amended else "initial"
            sheet["period_rule"] = "title" if years_of(first["doc_title"]) else "page_or_cover"
            if sheet["sheet_id"] in executed:
                sheet["version"] = "execution"
                if period:
                    sheet["fiscal_year"], sheet["months"] = period.year, period.months
            if not community:
                sheet["status"] = "unknown_community"
            elif not year:
                sheet["status"] = "no_period"


def statement_period(sheet: dict, statement: str | None = None) -> None:
    """Period of a statement. The title of the document is newer than the heading, which is often left from the last report."""
    heading = parse_period(sheet["title_hy"])
    names = [p for p in (parse_period(sheet["member"]), parse_period(sheet["doc_title"])) if p]
    title = next((p for p in names if p.kind != "year"), names[0] if names else parse_period(sheet["page_title"]))
    if heading and any((p.year, p.months) == (heading.year, heading.months) for p in names):
        title = heading
    period, rule = heading or title, "heading" if heading else "title"
    if heading and title:
        if (heading.year, heading.months) == (title.year, title.months):
            rule = "agreed"
        elif statement == "estimate":
            # a full date in the heading of an estimate is the day of approval
            period, rule = (heading, "heading_differs") if heading.kind == "year" else (title, "title_differs")
        elif title.kind == "year" and (title.year == heading.year or len(set(years_of(sheet["doc_title"]))) > 1):
            rule = "heading_differs"
        else:
            period, rule = title, "title_differs"
    if period:
        sheet["fiscal_year"], sheet["months"], sheet["period_rule"] = period.year, 12 if statement == "estimate" else period.months, rule


def keep_old_sheets(sheets: list[dict]) -> None:
    """A workbook with a sheet for the period of its title can also have older sheets: those keep the period of their headings."""
    current = {(s["file_id"], s["fiscal_year"], s["months"]) for s in sheets if s.get("period_rule") == "agreed" and "institution_budget" in s["kinds"]}
    for sheet in sheets:
        if sheet.get("period_rule") == "title_differs" and (sheet["file_id"], sheet["fiscal_year"], sheet["months"]) in current and "institution_budget" in sheet["kinds"]:
            heading = parse_period(sheet["title_hy"])
            sheet["fiscal_year"], sheet["months"], sheet["period_rule"] = heading.year, heading.months, "stale_sheet"


def resolve_institutions(con: duckdb.DuckDBPyConnection, sheets: list[dict]) -> list[dict]:
    """Name of the institution: heading of any sheet of the file, title of the document. Returns the list of institutions."""
    files = defaultdict(list)
    for sheet in sheets:
        files[sheet["file_id"]].append(sheet)
    names: dict[tuple[str, str], Counter] = defaultdict(Counter)
    keys: dict[str, tuple[str, str]] = {}
    for group in files.values():
        chosen = [s for s in group if s["form"] == "item_table" and "institution_budget" in s["kinds"]]
        if not chosen:
            continue
        region = group[0]["site_region"]
        votes: Counter = Counter()
        spelling: dict[str, str] = {}
        for text in [s["title_hy"] or "" for s in group] + [group[0]["doc_title"]]:
            if name := institution_in(text):
                key = institution_key(name)
                votes[key] += 1
                spelling.setdefault(key, name)
        for sheet in chosen:
            own = institution_in(sheet["title_hy"] or "")
            if not own and re.search(r"համակարգի\s+բոլոր", sheet["title_hy"] or "", re.IGNORECASE):
                # form N 2 can be filled for one institution or for all of them
                sheet["version"] = "all_institutions" if not votes else None
            key = institution_key(own) if own else (votes.most_common(1)[0][0] if votes else None)
            if key and len(key.split("|")[0]) > 2:
                keys[sheet["sheet_id"]] = (region, key)
                names[region, key][clean_institution(own or spelling[key])] += 1
            sheet["statement"] = statement_of(f"{sheet['title_hy']} {sheet['sheet_name']}")
            statement_period(sheet, sheet["statement"])
    # institutions in the columns or rows of summary tables
    matrix_names = con.execute("SELECT DISTINCT s.sheet_id, entity FROM v JOIN s USING (sheet_id) WHERE form = 'institution_matrix' AND entity IS NOT NULL").fetchall()
    by_id = {s["sheet_id"]: s for s in sheets}
    entity_rows = []
    merged: dict[tuple[str, str], tuple[str, str]] = {}
    for sheet_id, entity in matrix_names:
        name, key = clean_institution(entity), institution_key(entity)
        if len(key.split("|")[0]) < 3 or not re.search(rf"{SCHOOL}|ՊՈԱԿ|դպ\\.", name, re.IGNORECASE):
            continue
        region = by_id[sheet_id]["site_region"]
        names[region, key][name] += 1
        entity_rows.append((sheet_id, entity, region, key))
    # «Գավառի N1 դպ.» is the only school No. 1 of Gavar
    for region, key in list(names):
        stem, kind, number = key.split("|")
        if kind == "դպրոց":
            exact = [k for r, k in names if r == region and k != key and k.split("|")[0] == stem and k.split("|")[2] == number and k.split("|")[1] in ("ավագ", "միջն", "հիմն", "տարր")]
            if len(exact) == 1:
                names[region, exact[0]].update({n: 0 for n in names.pop((region, key))})
                merged[region, key] = (region, exact[0])
    institutions, ids = [], {}
    for (region, key), spellings in sorted(names.items()):
        name = max(spellings, key=lambda n: (spellings[n], len(n)))
        ids[region, key] = f"{region}.i{len(institutions) + 1:04d}"
        institutions.append({"institution_id": ids[region, key], "region_code": region, "name_hy": name, "institution_key": key})
    for sheet_id, pair in keys.items():
        by_id[sheet_id]["institution_id"] = ids[merged.get(pair, pair)]
    con.register("entity_rows", pa.table({"sheet_id": [r[0] for r in entity_rows], "entity": [r[1] for r in entity_rows], "institution_id": [ids[merged.get((r[2], r[3]), (r[2], r[3]))] for r in entity_rows]}))
    con.execute("CREATE TABLE institution_map AS FROM entity_rows")
    for sheet in sheets:
        if sheet["form"] == "institution_matrix" and "institution_budget" in sheet["kinds"]:
            sheet["statement"] = "financial_results"
            statement_period(sheet)
    keep_old_sheets(sheets)
    return institutions


TOWN_VILLAGE = {("AM-AV", "Արմավիր"): "AM-AV.armavir", ("AM-AV", "Մեծամոր"): "AM-AV.metsamor", ("AM-AR", "Մասիս"): "AM-AR.masis", ("AM-AR", "Արարատ"): "AM-AR.ararat",
                ("AM-GR", "Մարտունի"): "AM-GR.martuni", ("AM-SU", "Ագարակ"): "AM-SU.agarak", ("AM-SU", "Քաջարան"): "AM-SU.kajaran"}
TWO_VILLAGES = {("AM-AV", "Արաքս"): ("AM-AV.araks-armavir", "AM-AV.araks-ejmiatsin"), ("AM-AV", "Այգեշատ"): ("AM-AV.aygeshat-armavir", "AM-AV.aygeshat-ejmiatsin"),
                ("AM-SU", "Որոտան"): ("AM-SU.vorotan-goris", "AM-SU.vorotan-sisian")}


def homonym_rows(con: duckdb.DuckDBPyConnection, sheets: list[dict]) -> list[tuple[str, int, str]]:
    """Settlements with equal names in one marz are told apart by the other rows of the same table."""
    regions = {s["sheet_id"]: s["region_code"] for s in sheets}
    wanted = {name for _, name in (*TOWN_VILLAGE, *TWO_VILLAGES)}
    entities = {entity: clean_community(entity) for (entity,) in con.execute("SELECT DISTINCT entity FROM names").fetchall()}
    entities = {entity: pair for entity, pair in entities.items() if re.sub(r"\s*\(.*", "", pair[0]) in wanted}
    con.register("homonyms", pa.table({"entity": list(entities)}))
    groups: dict[tuple[str, str], list[tuple[int, str, bool | None]]] = defaultdict(list)
    for sheet_id, row, entity in con.execute("SELECT sheet_id, row_no, entity FROM names SEMI JOIN homonyms USING (entity) ORDER BY ALL").fetchall():
        name, town = entities[entity]
        groups[sheet_id, re.sub(r"\s*\(.*", "", name)].append((row, name, town))
    out = []
    for (sheet_id, name), rows in groups.items():
        region = regions[sheet_id]
        if (region, name) in TOWN_VILLAGE and len(rows) >= 2:
            # the row marked as a town or, without a mark, the first one is the town
            town = next((row for row, _, mark in rows if mark), rows[0][0])
            village = next(row for row, _, mark in rows if row != town)
            out.append((sheet_id, village, TOWN_VILLAGE[region, name] + "-village"))
        elif (region, name) in TWO_VILLAGES:
            first, second = TWO_VILLAGES[region, name]
            plain = [row for row, text, _ in rows if text == name]
            qualified = [text for _, text, _ in rows if text != name]
            if len(plain) >= 2:
                out += [(sheet_id, plain[0], first), (sheet_id, plain[1], second)]
            elif plain and qualified and name != "Որոտան":
                out.append((sheet_id, plain[0], second if any("արմ" in t.lower() for t in qualified) else first))
    return out


def set_targets(sheets: list[dict]) -> None:
    """Where the values of a sheet go: a fact table, raw_cell or nowhere."""
    own = {(s["region_code"], s["form"], s["classification"], s["fiscal_year"], s["months"]) for s in sheets if s["form"] in MATRIX and s["rank"] > STALE and s["fiscal_year"] and s["status"] is None}
    for sheet in sheets:
        form, status, kinds = sheet["form"], sheet["status"], set(sheet["kinds"])
        target = None
        if form in ("personal_data", "hidden", "empty", "text"):
            status = form
        elif form in MATRIX and sheet["rank"] <= STALE and (not sheet["fiscal_year"] or (sheet["region_code"], form, sheet["classification"], sheet["fiscal_year"], sheet["months"]) in own):
            # the period is covered by the reports of the marz itself
            status = "foreign_template" if sheet["rank"] == FOREIGN else "stale_copy"
        elif status == "foreign_template":
            target, status = form.replace("matrix", "execution"), None
        elif form == "community_matrix" and status in (None, "national"):
            target = "community_execution"
        elif form == "community_indicator" and status is None:
            target = "community_indicator"
        elif form == "community_budget" and status is None:
            target = "community_budget"
        elif form in ITEMS and "institution_budget" in kinds and sheet["fiscal_year"]:
            target = "institution_budget"
        elif form == "item_table" and kinds & REGION_KINDS:
            statement_period(sheet)
            target = "region_budget" if sheet["fiscal_year"] else None
        if target is None and status not in (form, "foreign_template", "stale_copy"):
            target, status = "raw_cell", status or "unstructured"
        sheet["target"], sheet["status"] = target, status or "loaded"
        if status == "national":
            sheet["rank"] = STALE
        sheet["as_of_date"] = add_dates(sheet["fiscal_year"], sheet["months"])


def run() -> None:
    RESOLVED_DIR.mkdir(parents=True, exist_ok=True)
    con, sheets = load()
    places = Places()
    resolve_regions(con, sheets, places)
    resolve_periods(con, sheets)
    resolve_budgets(con, sheets, places)
    institutions = resolve_institutions(con, sheets)
    set_targets(sheets)
    pq.write_table(pa.Table.from_pylist([{k: s.get(k) for k in SCHEMA.names} for s in sheets], SCHEMA), RESOLVED_DIR / "sheets.parquet")
    pq.write_table(pa.Table.from_pylist(institutions), RESOLVED_DIR / "institutions.parquet")
    rows = homonym_rows(con, sheets)
    pq.write_table(pa.table({"sheet_id": pa.array([r[0] for r in rows], pa.string()), "row_no": pa.array([r[1] for r in rows], pa.int32()), "community_id": pa.array([r[2] for r in rows], pa.string())}), RESOLVED_DIR / "homonyms.parquet")
    for table in ("entity_map", "institution_map"):
        con.execute(f"COPY {table} TO '{(RESOLVED_DIR / f'{table}.parquet').as_posix()}' (FORMAT parquet)")
    log.info("Sheets by target: %s", dict(Counter(s["target"] for s in sheets)))
    log.info("Sheets by status: %s", dict(Counter(s["status"] for s in sheets)))
    log.info("Period rules: %s; institutions: %d", dict(Counter(s["period_rule"] for s in sheets if s["target"])), len(institutions))


__all__ = ["RESOLVED_DIR", "Places", "run", "with_context"]
