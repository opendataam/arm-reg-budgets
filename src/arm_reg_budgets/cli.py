import argparse
import importlib
import logging

STEPS = {
    "catalog": "crawl the budget sections of the ten websites -> data/catalog/{pages,documents}.json",
    "fetch": "download the documents and unpack the archives -> data/raw",
    "extract": "read the cells and the text of every file -> data/interim",
    "parse": "recognise the forms and turn the sheets into uniform records -> data/interim/parsed",
    "resolve": "decide the marz, period, community and institution of every sheet -> data/interim/resolved",
    "build": "build data/arm_reg_budgets.duckdb and run the checks",
    "translate": "translate new labels with the local LM Studio server -> data/translations/labels.csv",
    "docs": "write the generated parts of the documentation",
    "snapshot": "compress the database and export the tables to Parquet",
    "qc": "print the results of the checks",
    "decompress": "unpack the compressed database of the repository",
}
MODULES = {"translate": "translations", "decompress": "snapshot"}


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-reg-budgets")
    parser.add_argument("-v", "--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in STEPS.items():
        commands.add_parser(name, help=text)
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    module = importlib.import_module(f"arm_reg_budgets.{MODULES.get(args.command, args.command)}")
    getattr(module, {"decompress": "decompress", "qc": "report"}.get(args.command, "run"))()
