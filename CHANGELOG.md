# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Catalogue of all documents in the budget sections of the ten marz sites.
- Parsers for reports on community budgets, approved community budgets, staff and debts of communities, estimates and reports of institutions and of the marz administrations.
- DuckDB database with Armenian, English and Russian names, address of the source cell for every figure and automatic checks.
- Documentation and example notebooks in three languages, compressed copy of the database and Parquet export.
- Names of private persons are masked, lists of people and statements of treasury accounts are left out of the database.
- MIT License for the code, CC BY 4.0 for the data and the documentation.

### Changed

- All names of lines are translated, all machine translations in use have been read and corrected.

### Fixed

- Budgets of different years with the same form were taken for copies when their values stood twice in the table. About 650 sheets with 20 thousand figures are back in the database.
- Two builds of the same data give the same database.
