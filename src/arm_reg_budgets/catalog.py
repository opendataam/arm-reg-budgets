"""Step 1: crawl the budget sections of the ten websites and list every linked document.

The sections are listed in data/reference/sections.csv. The crawler follows the sub-pages of a section (third-level
menus, community pages, /page/N/ pagination) but never leaves it: links of the site menu and news are ignored.
"""

import csv
import datetime as dt
import gzip
import hashlib
import json
import logging
import re
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urljoin, urlsplit

import lxml.html

from . import config, http, people

log = logging.getLogger(__name__)

DOC_EXTENSIONS = {"pdf", "xls", "xlsx", "xlsm", "xlsb", "doc", "docx", "rtf", "zip", "rar", "7z", "ods", "odt", "csv", "txt", "jpg", "jpeg", "png"}
MAX_DEPTH = 6
MAX_PAGES_PER_SECTION = 1500
# general sections (reports, council decisions, participatory budgeting) are only taken when the title speaks about money
FILTERED_KINDS = {"report", "council_decision"}
FINANCE_RE = re.compile(
    r"բ\s*յ\s*ու\s*ջ|ֆինանս|ծախս|եկամ[ու]|կատարողական|նախահաշիվ|հատկաց|դոտաց|սուբվենց|սուբսիդ|աշխատավարձ|դրամական|գանձապետ|մուտքեր", re.IGNORECASE
)


def read_reference(name: str) -> list[dict]:
    with (config.REFERENCE_DIR / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def clean_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", (value or "").replace("\xa0", " ")).strip()


def normalise(url: str) -> str:
    """One spelling per page: host in lower case, no fragment, trailing slash for pages."""
    parts = urlsplit(url)
    path = parts.path or "/"
    if "." not in path.rsplit("/", 1)[-1] and not path.endswith("/"):
        path += "/"
    return f"http://{parts.netloc.lower()}{path}" + (f"?{parts.query}" if parts.query else "")


def extension(url: str) -> str:
    name = unquote(urlsplit(url).path).rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def page_links(content: bytes, base: str) -> tuple[str, list[tuple[str, str, str]]]:
    """Title of the page and (url, text, size text) of the links of its content block."""
    tree = lxml.html.fromstring(content.decode("utf-8", "replace"))
    block = tree.xpath('//div[@id="content"]')
    block = block[0] if block else tree
    title = " / ".join(clean_text(x.text_content()) for x in block.xpath('.//*[contains(@class,"main-title") or contains(@class,"page-title")]'))
    links = []
    for link in block.xpath(".//a[@href]"):
        href = link.get("href").strip()
        if href.startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
        tail = clean_text(link.tail or "")
        try:
            links.append((urljoin(base, href), clean_text(link.text_content()), tail.strip("- ()")))
        except ValueError:
            log.warning("bad link %r on %s", href, base)
    return title, links


def menu_urls(content: bytes, base: str) -> set[str]:
    """Links outside the content block: the site menu, which must not be followed."""
    tree = lxml.html.fromstring(content.decode("utf-8", "replace"))
    for block in tree.xpath('//div[@id="content"]'):
        block.getparent().remove(block)
    out = set()
    for href in tree.xpath("//a/@href"):
        try:
            out.add(normalise(urljoin(base, href.strip())))
        except ValueError:
            continue
    return out


def crawl_site(site: str, region: str, sections: list[dict]) -> tuple[list[dict], list[dict]]:
    base = f"http://{site}.mtad.am/"
    home = http.get(base)
    home.raise_for_status()
    menu = menu_urls(home.content, base)
    pages, documents = [], []
    seen_pages: set[str] = set()
    pages_dir = config.PAGES_DIR / site
    pages_dir.mkdir(parents=True, exist_ok=True)
    (pages_dir / "index.html").write_bytes(home.content)

    for section in sections:
        start = normalise(urljoin(base, section["path"]))
        queue = deque([(start, "", 0, "")])
        count = 0
        while queue and count < MAX_PAGES_PER_SECTION:
            url, link_text, depth, parent = queue.popleft()
            if url in seen_pages:
                continue
            seen_pages.add(url)
            count += 1
            response = http.get(url)
            page_id = hashlib.sha1(url.encode()).hexdigest()[:12]
            record = {
                "page_id": page_id, "region_code": region, "site": site, "section": section["path"], "kind": section["kind"],
                "url": url, "parent_url": parent, "link_text": link_text, "depth": depth, "http_status": response.status_code,
            }
            if response.status_code != 200:
                pages.append({**record, "title": "", "documents": 0, "local_path": None})
                continue
            path = pages_dir / f"{page_id}.html"
            path.write_bytes(response.content)
            title, links = page_links(response.content, url)
            found = 0
            for target, text, size in links:
                ext = extension(target)
                same_host = urlsplit(target).netloc.lower() in (f"{site}.mtad.am", f"www.{site}.mtad.am", f"{site}.gov.am")
                if ext in DOC_EXTENSIONS:
                    found += 1
                    scope = section["kind"] not in FILTERED_KINDS or bool(FINANCE_RE.search(f"{text} {link_text} {title}" if section["kind"] == "report" else text))
                    documents.append({
                        "region_code": region, "site": site, "section": section["path"], "kind": section["kind"], "page_id": page_id,
                        "page_url": url, "page_title": title, "page_link_text": link_text, "url": target, "title_hy": text, "size_text": size,
                        "extension": ext, "in_scope": scope, "position": found,
                    })
                elif same_host and not ext:
                    target = normalise(target)
                    if target in seen_pages or target in menu or "/news/" in target or target == base or depth >= MAX_DEPTH:
                        continue
                    queue.append((target, link_text if "/page/" in target else (text or link_text), depth + 1, url))
            pages.append({**record, "title": title, "documents": found, "local_path": path.relative_to(config.ROOT).as_posix()})
        log.info("%s %s: %d pages, %d documents so far", site, section["path"], count, len(documents))
    return pages, documents


def merge_documents(documents: list[dict]) -> list[dict]:
    """One record per URL; every page that links it is kept in `links`."""
    merged: dict[str, dict] = {}
    for item in documents:
        # decisions about single residents carry their names in the title
        item = {**item, "title_hy": people.mask(item["title_hy"])}
        key = item["url"].replace(".gov.am/files/", ".mtad.am/files/")
        link = {k: item[k] for k in ("section", "kind", "page_id", "page_url", "page_title", "page_link_text", "title_hy", "position")}
        if key in merged:
            merged[key]["links"].append(link)
            merged[key]["in_scope"] = merged[key]["in_scope"] or item["in_scope"]
            continue
        merged[key] = {
            "document_id": f"{item['site']}-" + hashlib.sha1(key.encode()).hexdigest()[:10],
            "region_code": item["region_code"], "site": item["site"], "kind": item["kind"], "section": item["section"], "url": key,
            "title_hy": item["title_hy"], "page_title": item["page_title"], "page_link_text": item["page_link_text"], "page_url": item["page_url"],
            "extension": item["extension"], "size_text": item["size_text"], "in_scope": item["in_scope"], "links": [link],
        }
    return sorted(merged.values(), key=lambda d: (d["site"], d["url"]))


def write_json(path, payload) -> None:
    """JSON with one record per line: a changed document is one changed line in git."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for key, value in payload.items():
        if isinstance(value, list):
            body = ",\n".join(json.dumps(item, ensure_ascii=False, separators=(",", ":")) for item in value)
            lines.append(f"{json.dumps(key)}: [\n{body}\n]")
        else:
            lines.append(f"{json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}")
    text = "{\n" + ",\n".join(lines) + "\n}\n"
    if path.suffix == ".gz":
        path.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


def read_catalog(name: str) -> dict:
    """documents (gzip, 38 MB of text), pages, files, members, extraction."""
    path = config.CATALOG_DIR / f"{name}.json"
    if name == "documents":
        return json.loads(gzip.decompress(path.with_suffix(".json.gz").read_bytes()).decode("utf-8"))
    return json.loads(path.read_text(encoding="utf-8"))


def run() -> None:
    regions = read_reference("regions.csv")
    sections = read_reference("sections.csv")
    # two workers per site: the council decisions are by far the largest section and are read separately
    groups = []
    for region in regions:
        own = [s for s in sections if s["site"] == region["site"]]
        for part in ([s for s in own if s["kind"] != "council_decision"], [s for s in own if s["kind"] == "council_decision"]):
            if part:
                groups.append((region["site"], region["region_code"], part))
    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        results = [job.result() for job in [pool.submit(crawl_site, *group) for group in groups]]
    pages = [page for result in results for page in result[0]]
    documents = merge_documents([doc for result in results for doc in result[1]])
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    write_json(config.CATALOG_DIR / "pages.json", {"collected_at": stamp, "pages": pages})
    write_json(config.CATALOG_DIR / "documents.json.gz", {"collected_at": stamp, "documents": documents})
    log.info("%d pages, %d documents (%d in scope)", len(pages), len(documents), sum(d["in_scope"] for d in documents))
