"""Write docs/{en,hy,ru}/examples.ipynb from one template, without outputs. Run scripts/run_notebook.py afterwards.

A code cell is shared by the three notebooks: `_xx` becomes the language suffix of a column, and T("en", "hy", "ru") in
double angle brackets, <<en | hy | ru>>, becomes the text of the language.
"""

import re
import textwrap
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "hy", "ru")
CELLS: list[tuple[str, object]] = []


def md(en: str, hy: str, ru: str) -> None:
    CELLS.append(("md", {"en": en, "hy": hy, "ru": ru}))


def code(text: str) -> None:
    CELLS.append(("code", textwrap.dedent(text).strip()))


md(
    """# Budgets of the marzes and communities of Armenia: examples

The notebook works with `data/arm_reg_budgets.duckdb`: what the ten marz administrations (all of Armenia except Yerevan) publish about the budgets of their communities, of schools and other institutions, and of the administrations themselves.

The saved outputs can be read without running anything. To run the notebook, use `make lab LANG=en` and **Run → Run All Cells**.

See also: [database](database.md), [sources](sources.md), [data quality](data_quality.md), [data dictionary](data_dictionary.md).""",
    """# Հայաստանի մարզերի և համայնքների բյուջեները․ օրինակներ

Նոթբուքն աշխատում է `data/arm_reg_budgets.duckdb` բազայի հետ․ այն ամենը, ինչ տասը մարզպետարանները (ամբողջ Հայաստանը՝ բացի Երևանից) հրապարակում են իրենց համայնքների, դպրոցների և այլ հաստատությունների, ինչպես նաև հենց մարզպետարանների բյուջեների մասին։

Պահպանված արդյունքները կարելի է կարդալ առանց գործարկելու։ Գործարկելու համար օգտագործեք `make lab LANG=hy` և **Run → Run All Cells**։

Տես նաև՝ [տվյալների բազա](database.md), [աղբյուրներ](sources.md), [տվյալների որակ](data_quality.md), [տվյալների բառարան](data_dictionary.md)։""",
    """# Бюджеты марзов и общин Армении: примеры

Тетрадка работает с базой `data/arm_reg_budgets.duckdb`. В ней собрано то, что десять администраций марзов (вся Армения, кроме Еревана) публикуют о бюджетах своих общин, школ и других учреждений и о собственных бюджетах.

Сохранённые результаты можно читать, ничего не запуская. Для запуска используйте `make lab LANG=ru` и **Run → Run All Cells**.

См. также: [база данных](database.md), [источники](sources.md), [качество данных](data_quality.md), [словарь данных](data_dictionary.md).""",
)

md(
    """## 1. Connection

The database is opened read-only. `query()` runs SQL and returns a DataFrame. Every view has names in three languages in columns `*_en`, `*_hy`, `*_ru`.

If the file is missing, run `make decompress`.""",
    """## 1. Միացում

Բազան բացվում է միայն ընթերցման համար։ `query()`-ն կատարում է SQL հարցումը և վերադարձնում DataFrame։ Յուրաքանչյուր դիտում (view) ունի անվանումներ երեք լեզվով՝ `*_hy`, `*_en`, `*_ru` սյունակներում։

Եթե ֆայլը բացակայում է, կատարեք `make decompress`։""",
    """## 1. Подключение

База открывается только для чтения. `query()` выполняет SQL и возвращает DataFrame. В каждом представлении есть названия на трёх языках: колонки `*_ru`, `*_en`, `*_hy`.

Если файла базы нет, выполните `make decompress`.""",
)
code('''
    from pathlib import Path

    import duckdb
    import matplotlib.pyplot as plt
    import pandas as pd

    root = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "pyproject.toml").exists())
    con = duckdb.connect(str(root / "data" / "arm_reg_budgets.duckdb"), read_only=True)


    def query(sql, params=None):
        return con.execute(sql, params or []).df()


    pd.set_option("display.max_colwidth", 90, "display.max_rows", 60, "display.float_format", "{:,.1f}".format)
    BLUE, ORANGE, AQUA, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e4"
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8, "lines.linewidth": 2, "legend.frameon": False, "figure.dpi": 110,
    })
    query("SELECT key, value FROM meta_build")
''')

md(
    """## 2. What is collected

`v_document` is the catalogue of all links found on the sites. `in_scope` marks financial documents: they were downloaded and read. `loaded_sheets` is the number of sheets whose numbers are in the fact tables.""",
    """## 2. Ինչ է հավաքված

`v_document`-ը կայքերում գտնված բոլոր հղումների ցանկն է։ `in_scope`-ը նշում է ֆինանսական փաստաթղթերը․ դրանք ներբեռնվել և կարդացվել են։ `loaded_sheets`-ն այն թերթերի քանակն է, որոնց թվերը կան փաստերի աղյուսակներում։""",
    """## 2. Что собрано

`v_document` — каталог всех ссылок, найденных на сайтах. `in_scope` отмечает финансовые документы: они скачаны и прочитаны. `loaded_sheets` — число листов, числа которых попали в таблицы фактов.""",
)
code('''
    query("""
        SELECT kind_xx, count(*) AS links, count(*) FILTER (WHERE in_scope) AS in_scope, count(*) FILTER (WHERE in_scope AND http_status = 200) AS downloaded,
               sum(loaded_sheets)::BIGINT AS loaded_sheets
        FROM v_document GROUP BY 1 ORDER BY links DESC""")
''')
code('''
    coverage = query("""
        SELECT region_xx AS region, fiscal_year, max(months) AS months FROM v_community_annual
        WHERE line_code = '1000' AND fiscal_year >= 2015 GROUP BY ALL""").pivot(index="region", columns="fiscal_year", values="months")

    fig, ax = plt.subplots(figsize=(9, 3.9))
    ax.imshow(coverage.fillna(0), cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#f4f4f4", "#cce3fd", "#338ced", "#0f4a96"]), vmin=0, vmax=12, aspect="auto")
    ax.set_xticks(range(len(coverage.columns)), coverage.columns)
    ax.set_yticks(range(len(coverage.index)), coverage.index)
    ax.set_xticks([x - 0.5 for x in range(1, len(coverage.columns))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(coverage.index))], minor=True)
    ax.grid(False)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    for y, row in enumerate(coverage.to_numpy()):
        for x, value in enumerate(row):
            ax.text(x, y, "–" if pd.isna(value) else int(value), ha="center", va="center", color="white" if value > 5 else INK)
    ax.set_title("<<Months covered by the latest revenue report of the year | Տարվա վերջին եկամուտների հաշվետվության ընդգրկած ամիսները | Сколько месяцев охватывает последний отчёт о доходах за год>>")
    plt.show()
''')

md(
    """## 3. Lines of the budget in three languages

`dim_budget_line` holds the lines of the official forms: 1xxx revenue, 2xxx functions, 4xxx–6xxx economic classes, 8xxx financing. Lines `M01`–`M12` are additional columns of the marz reports, for example own revenues.""",
    """## 3. Բյուջեի տողերը երեք լեզվով

`dim_budget_line`-ը պարունակում է պաշտոնական ձևերի տողերը՝ 1xxx եկամուտներ, 2xxx գործառական, 4xxx–6xxx տնտեսագիտական դասակարգում, 8xxx ֆինանսավորում։ `M01`–`M12` տողերը մարզային հաշվետվությունների լրացուցիչ սյունակներն են, օրինակ՝ սեփական եկամուտները։""",
    """## 3. Строки бюджета на трёх языках

В `dim_budget_line` лежат строки официальных форм: 1xxx — доходы, 2xxx — функции, 4xxx–6xxx — экономические статьи, 8xxx — финансирование. Строки `M01`–`M12` — дополнительные колонки отчётов марзов, например собственные доходы.""",
)
code('''
    query("""
        SELECT line_code, classification, name_hy, name_en, name_ru FROM dim_budget_line
        WHERE line_code IN ('1000', '1100', '1200', '1300', 'M01', '2100', '2400', '2600', '2900', '4000', '4100', '5000', '8010') ORDER BY classification DESC, line_code""")
''')

md(
    """## 4. Revenues of community budgets by marz

Reports are **cumulative from 1 January**: `months = 12` is the whole year. Do not add up the months. The values are in thousand AMD, the chart shows billion AMD, not adjusted for inflation. Only complete years are drawn, so gaps mean that the marz has not published the annual report.""",
    """## 4. Համայնքների բյուջեների եկամուտներն ըստ մարզերի

Հաշվետվությունները **աճողական են՝ հունվարի 1-ից**․ `months = 12`-ը ամբողջ տարին է։ Ամիսները չի կարելի գումարել։ Արժեքները հազար դրամով են, գծապատկերում՝ միլիարդ դրամով, առանց գնաճի ճշգրտման։ Պատկերված են միայն ամբողջական տարիները․ բացերը նշանակում են, որ մարզը տարեկան հաշվետվություն չի հրապարակել։""",
    """## 4. Доходы бюджетов общин по марзам

Отчёты составлены **нарастающим итогом с 1 января**: `months = 12` — это целый год. Складывать месяцы нельзя. Значения даны в тысячах драмов, на графике — в миллиардах, без поправки на инфляцию. Показаны только полные годы: пропуск означает, что марз не опубликовал годовой отчёт.""",
)
code('''
    revenue = query("""
        SELECT region_code, region_xx AS region, fiscal_year, sum(actual_thousand_amd) / 1e6 AS billion_amd, count(DISTINCT community_id) AS communities
        FROM v_community_annual WHERE line_code = '1000' AND part = 'total' AND months = 12 AND fiscal_year >= 2015 GROUP BY ALL ORDER BY region, fiscal_year""")

    fig, axes = plt.subplots(2, 5, figsize=(12, 4.6), sharex=True, sharey=True)
    for ax, (region, part) in zip(axes.flat, revenue.groupby("region")):
        ax.bar(part["fiscal_year"], part["billion_amd"], width=0.7, color=BLUE)
        last = part.iloc[-1]
        ax.annotate(f"{last['billion_amd']:.1f}", (last["fiscal_year"], last["billion_amd"]), ha="center", va="bottom", xytext=(0, 2), textcoords="offset points")
        ax.set_title(region)
        ax.grid(axis="x", visible=False)
        ax.set_xticks([2015, 2020, 2025])
    fig.suptitle("<<Actual revenues of community budgets, billion AMD | Համայնքների բյուջեների փաստացի եկամուտները, մլրդ դրամ | Фактические доходы бюджетов общин, млрд драмов>>", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    plt.show()
    revenue.pivot(index="region", columns="fiscal_year", values="billion_amd")
''')

md(
    """## 5. Own revenues and grants

Own revenues (`M01`) are taxes, duties, rent and fees. The rest of line `1000` is mostly the equalisation dotation and subventions from the state budget. The table takes the latest complete year of every marz.""",
    """## 5. Սեփական եկամուտներ և դրամաշնորհներ

Սեփական եկամուտները (`M01`) հարկերն են, տուրքերը, վարձավճարները և վճարները։ `1000` տողի մնացած մասը հիմնականում պետական բյուջեից ստացվող համահարթեցման դոտացիան է և սուբվենցիաները։ Յուրաքանչյուր մարզի համար վերցված է վերջին ամբողջական տարին։""",
    """## 5. Собственные доходы и трансферты

Собственные доходы (`M01`) — это налоги, пошлины, аренда и сборы. Остальная часть строки `1000` — в основном дотация на выравнивание и субвенции из государственного бюджета. Для каждого марза взят последний полный год.""",
)
code('''
    own = query("""
        WITH t AS (SELECT region_xx AS region, fiscal_year, sum(own_revenue_actual) AS own, sum(revenue_actual) AS total FROM v_community_summary WHERE revenue_months = 12 GROUP BY ALL HAVING own > 0)
        SELECT region, fiscal_year, own / 1e6 AS own_bn, (total - own) / 1e6 AS other_bn, 100 * own / total AS own_share_percent
        FROM t QUALIFY row_number() OVER (PARTITION BY region ORDER BY fiscal_year DESC) = 1 ORDER BY total""")

    fig, ax = plt.subplots(figsize=(9, 4))
    labels = own["region"] + ", " + own["fiscal_year"].astype(str)
    ax.barh(labels, own["own_bn"], height=0.6, color=BLUE, edgecolor="white", linewidth=1.5, label="<<Own revenues | Սեփական եկամուտներ | Собственные доходы>>")
    ax.barh(labels, own["other_bn"], left=own["own_bn"], height=0.6, color=ORANGE, edgecolor="white", linewidth=1.5, label="<<Grants and other | Դրամաշնորհներ և այլ | Трансферты и прочее>>")
    for y, row in enumerate(own.itertuples()):
        ax.text(row.own_bn + row.other_bn, y, f"  {row.own_share_percent:.0f}%", va="center")
    ax.set_title("<<Revenues, billion AMD, and the share of own revenues | Եկամուտները, մլրդ դրամ, և սեփական եկամուտների բաժինը | Доходы, млрд драмов, и доля собственных доходов>>", pad=24)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncols=2)
    ax.grid(axis="y", visible=False)
    plt.show()
    own
''')

md(
    """## 6. How a budget is executed during the year

The choice of the marz and the year is in the first line: change it and run the cell again. The dashed line is the annual plan in the last report. The adjusted plan often grows during the year, because subventions are added to it.""",
    """## 6. Ինչպես է բյուջեն կատարվում տարվա ընթացքում

Մարզը և տարին ընտրված են առաջին տողում․ փոխեք դրանք և կրկին գործարկեք բջիջը։ Կետագիծը վերջին հաշվետվության տարեկան պլանն է։ Ճշտված պլանը տարվա ընթացքում հաճախ աճում է, քանի որ դրան ավելացվում են սուբվենցիաները։""",
    """## 6. Как бюджет исполняется в течение года

Марз и год выбраны в первой строке: измените их и запустите ячейку снова. Пунктир — годовой план из последнего отчёта. Уточнённый план в течение года часто растёт, потому что в него добавляют субвенции.""",
)
code('''
    REGION, YEAR = "AM-SH", 2025

    months = query("""
        SELECT months, sum(value_thousand_amd) FILTER (WHERE measure = 'actual') / 1e6 AS actual, sum(value_thousand_amd) FILTER (WHERE measure = 'plan_annual') / 1e6 AS plan
        FROM v_community_execution WHERE region_code = ? AND fiscal_year = ? AND line_code = '1000' AND part = 'total' GROUP BY 1 ORDER BY 1""", [REGION, YEAR])
    name = query("SELECT name_xx FROM dim_region WHERE region_code = ?", [REGION]).iloc[0, 0]

    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(months["months"], months["actual"], color=BLUE, marker="o", markersize=7, markeredgecolor="white", markeredgewidth=1.5)
    plan = months["plan"].dropna().iloc[-1]
    ax.axhline(plan, color=MUTED, linewidth=1.5, linestyle=(0, (4, 3)))
    ax.annotate(f"<<annual plan | տարեկան պլան | годовой план>>: {plan:.1f}", (1, plan), va="bottom", xytext=(0, 3), textcoords="offset points", color=MUTED)
    last = months.iloc[-1]
    ax.annotate(f"{last['actual']:.1f}", (last["months"], last["actual"]), va="top", ha="center", xytext=(0, -9), textcoords="offset points")
    ax.set_ylim(0, 1.15 * max(plan, months["actual"].max()))
    ax.set_xticks(range(1, 13))
    ax.set_xlabel("<<months from the beginning of the year | ամիսներ տարեսկզբից | месяцев с начала года>>")
    ax.set_title(f"{name}, {YEAR}: <<cumulative revenues, billion AMD | աճողական եկամուտներ, մլրդ դրամ | доходы нарастающим итогом, млрд драмов>>")
    plt.show()
''')

md(
    """## 7. What the money is spent on: functions

Expenditure is published separately for the administrative part (current expenditure) and the fund part (investment). Most lines have no `total`, so add the two parts. Sales of land and property are deducted from the fund part, which can make it negative.""",
    """## 7. Ինչի վրա է ծախսվում գումարը․ գործառական դասակարգում

Ծախսերը հրապարակվում են առանձին՝ վարչական մաս (ընթացիկ ծախսեր) և ֆոնդային մաս (կապիտալ ծախսեր)։ Տողերի մեծ մասը `total` չունի, ուստի գումարեք երկու մասերը։ Հողի և գույքի վաճառքը հանվում է ֆոնդային մասից, այդ պատճառով այն կարող է բացասական լինել։""",
    """## 7. На что тратятся деньги: функции

Расходы публикуются отдельно по административной части (текущие расходы) и фондовой (капитальные). У большинства строк нет `total`, поэтому части нужно сложить. Выручка от продажи земли и имущества вычитается из фондовой части, поэтому та может стать отрицательной.""",
)
code('''
    functions = query("""
        SELECT line_xx AS line, coalesce(sum(actual_thousand_amd) FILTER (WHERE part = 'admin'), 0) / 1e6 AS admin, coalesce(sum(actual_thousand_amd) FILTER (WHERE part = 'fund'), 0) / 1e6 AS fund
        FROM v_community_annual WHERE region_code = ? AND fiscal_year = ? AND line_code IN (SELECT line_code FROM dim_budget_line WHERE classification = 'functional' AND level = 1)
        GROUP BY ALL HAVING admin + fund <> 0 ORDER BY admin + fund""", [REGION, YEAR])

    fig, ax = plt.subplots(figsize=(9, 4.2))
    labels = [text if len(text) < 48 else text[:46] + "…" for text in functions["line"]]
    ax.barh(labels, functions["admin"], height=0.6, color=BLUE, edgecolor="white", linewidth=1.5, label="<<Administrative part | Վարչական մաս | Административная часть>>")
    ax.barh(labels, functions["fund"], left=functions["admin"].where(functions["fund"] > 0, 0), height=0.6, color=ORANGE, edgecolor="white", linewidth=1.5, label="<<Fund part | Ֆոնդային մաս | Фондовая часть>>")
    ax.axvline(0, color=MUTED, linewidth=0.8)
    ax.set_title(f"{name}, {YEAR}: <<expenditure, billion AMD | ծախսեր, մլրդ դրամ | расходы, млрд драмов>>", pad=24)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncols=2)
    ax.grid(axis="y", visible=False)
    plt.show()
    functions.iloc[::-1].reset_index(drop=True)
''')

md(
    """## 8. The same expenditure by economic class

Wages, services, materials, subsidies and grants. Kindergartens and other community organisations (CNCO, ՀՈԱԿ) are paid through lines 4400 and 4500, so their wages are not in line 4110.""",
    """## 8. Նույն ծախսերն ըստ տնտեսագիտական դասակարգման

Աշխատավարձ, ծառայություններ, նյութեր, սուբսիդիաներ և դրամաշնորհներ։ Մանկապարտեզները և համայնքային մյուս կազմակերպությունները (ՀՈԱԿ) ֆինանսավորվում են 4400 և 4500 տողերով, ուստի դրանց աշխատավարձը 4110 տողում չէ։""",
    """## 8. Те же расходы по экономическим статьям

Зарплата, услуги, материалы, субсидии и гранты. Детские сады и другие общинные организации (ՀՈԱԿ, ОНКО) финансируются через строки 4400 и 4500, поэтому их зарплаты нет в строке 4110.""",
)
code('''
    query("""
        SELECT line_code, line_xx, part_xx, sum(plan) / 1e6 AS plan_bn, sum(actual) / 1e6 AS actual_bn, 100 * sum(actual) / nullif(sum(plan), 0) AS percent
        FROM (SELECT line_code, a.line_xx, p.name_xx AS part_xx, plan_thousand_amd AS plan, actual_thousand_amd AS actual FROM v_community_annual a JOIN dim_part p USING (part)
              WHERE region_code = ? AND fiscal_year = ? AND classification = 'economic')
        GROUP BY ALL ORDER BY line_code, part_xx""", [REGION, YEAR])
''')

md(
    """## 9. Communities

`v_community_summary` has one row per community and year. Communities were merged in 2015–2022, so the list changes: `territory_code` is empty for a community that no longer exists.""",
    """## 9. Համայնքներ

`v_community_summary`-ում մեկ տողը մեկ համայնքն է մեկ տարում։ 2015–2022 թվականներին համայնքները խոշորացվել են, ուստի ցանկը փոխվում է․ `territory_code`-ը դատարկ է այն համայնքների համար, որոնք այլևս գոյություն չունեն։""",
    """## 9. Общины

В `v_community_summary` одна строка — это одна община за один год. В 2015–2022 годах общины укрупняли, поэтому их список меняется: `territory_code` пуст у общин, которых больше нет.""",
)
code('''
    top = query("""
        SELECT community_xx || ' (' || region_xx || ')' AS community, revenue_plan / 1e6 AS plan_bn, revenue_actual / 1e6 AS actual_bn, 100 * own_revenue_actual / revenue_actual AS own_share_percent,
               expenditure_actual / 1e6 AS expenditure_bn
        FROM v_community_summary WHERE fiscal_year = ? AND revenue_months = 12 ORDER BY revenue_actual DESC NULLS LAST LIMIT 15""", [YEAR])

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(top["community"][::-1], top["actual_bn"][::-1], height=0.6, color=BLUE)
    for y, value in enumerate(top["actual_bn"][::-1]):
        ax.text(value, y, f" {value:.1f}", va="center")
    ax.set_title(f"<<Largest community budgets | Ամենախոշոր համայնքային բյուջեները | Крупнейшие бюджеты общин>>, {YEAR}: <<revenues, billion AMD | եկամուտներ, մլրդ դրամ | доходы, млрд драмов>>")
    ax.grid(axis="y", visible=False)
    plt.show()
    top
''')
code('''
    communities = query("""
        SELECT region_xx AS region, fiscal_year, count(DISTINCT community_id) AS communities FROM v_community_summary
        WHERE revenue_actual <> 0 AND fiscal_year >= 2015 GROUP BY ALL""")
    communities.pivot(index="region", columns="fiscal_year", values="communities").astype("Int64")
''')

md(
    """## 10. Staff, wages and kindergartens

Columns of the monthly forms that are not budget lines are indicators: `fact_community_indicator`. The name keeps the hierarchy of the heading, its levels are separated by ` > `. Search by a word in your language.""",
    """## 10. Աշխատողներ, աշխատավարձ և մանկապարտեզներ

Ամսական ձևերի այն սյունակները, որոնք բյուջեի տողեր չեն, ցուցանիշներ են՝ `fact_community_indicator`։ Անվանումը պահպանում է վերնագրի հիերարխիան, մակարդակները բաժանված են ` > ` նշանով։ Որոնեք ձեր լեզվով բառով։""",
    """## 10. Персонал, зарплаты и детские сады

Колонки ежемесячных форм, которые не являются строками бюджета, хранятся как показатели: `fact_community_indicator`. Название сохраняет иерархию заголовка, уровни разделены знаком ` > `. Ищите по слову на своём языке.""",
)
code('''
    query("""
        SELECT indicator_xx, unit, count(*) AS facts, min(fiscal_year) AS from_year, max(fiscal_year) AS to_year, count(DISTINCT region_code) AS marzes
        FROM v_community_indicator WHERE indicator_xx ILIKE ? GROUP BY ALL ORDER BY facts DESC LIMIT 12""", ["%<<kindergarten | մանկապարտեզ | детск>>%"])
''')
code('''
    children = query("""
        -- some forms give two dates side by side: the later one counts
        WITH latest AS (SELECT region_xx AS region, community_id, fiscal_year, months, arg_max(value, coalesce(reference_year, 0)) AS value FROM v_community_indicator
                        WHERE indicator_hy LIKE '%Մանկապարտեզ հաճախող երեխաների թիվը' GROUP BY 1, 2, 3, 4)
        SELECT region, fiscal_year, months, sum(value) AS children, count(*) AS communities FROM latest GROUP BY 1, 2, 3
        QUALIFY row_number() OVER (PARTITION BY region, fiscal_year ORDER BY months DESC) = 1 ORDER BY region, fiscal_year""")

    regions = list(children["region"].unique())
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for region, color in zip(regions, (BLUE, ORANGE, AQUA)):
        part = children[children["region"] == region]
        ax.plot(part["fiscal_year"], part["children"], color=color, marker="o", markersize=7, markeredgecolor="white", markeredgewidth=1.5, label=region)
        ax.annotate(f"{part['children'].iloc[-1]:,.0f}", (part["fiscal_year"].iloc[-1], part["children"].iloc[-1]), xytext=(8, 0), textcoords="offset points", va="center")
    ax.set_ylim(0)
    ax.set_xticks(sorted(children["fiscal_year"].unique()))
    ax.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 1))
    ax.set_title("<<Children in community kindergartens | Համայնքային մանկապարտեզներ հաճախող երեխաներ | Дети в общинных детских садах>>", pad=24)
    plt.show()
''')

md(
    """## 11. Approved budgets of communities

`fact_community_budget` holds the budgets as the councils approved them, line by line of the official form. `version` tells the first version (`initial`) from the later ones. The example compares the approved revenue with the annual result in the marz report.""",
    """## 11. Համայնքների հաստատված բյուջեները

`fact_community_budget`-ը պարունակում է ավագանիների հաստատած բյուջեները՝ պաշտոնական ձևի ամեն տողով։ `version`-ը տարբերում է սկզբնական տարբերակը (`initial`) հետագաներից։ Օրինակը համեմատում է հաստատված եկամուտը մարզային հաշվետվության տարեկան արդյունքի հետ։""",
    """## 11. Утверждённые бюджеты общин

В `fact_community_budget` лежат бюджеты в том виде, в каком их утвердил совет общины, построчно по официальной форме. `version` отличает первую редакцию (`initial`) от следующих. Пример сравнивает утверждённые доходы с годовым итогом в отчёте марза.""",
)
code('''
    query("""
        SELECT b.region_xx, b.fiscal_year, count(*) AS communities, sum(b.value_thousand_amd) / 1e6 AS approved_bn, sum(s.revenue_actual) / 1e6 AS actual_bn, 100 * sum(s.revenue_actual) / sum(b.value_thousand_amd) AS percent
        FROM v_community_budget b JOIN v_community_summary s ON s.community_id = b.community_id AND s.fiscal_year = b.fiscal_year AND s.revenue_months = 12
        WHERE b.line_code = '1000' AND b.part = 'total' AND b.measure = 'plan_annual' AND b.version = 'initial' AND b.article_code IS NULL AND s.revenue_actual > 0
        GROUP BY ALL HAVING communities >= 10 ORDER BY 1, 2""")
''')
code('''
    query("""
        WITH pick AS (SELECT community_id, fiscal_year FROM v_community_budget JOIN dim_community USING (community_id) WHERE is_town AND version = 'initial' AND classification = 'revenue' GROUP BY ALL ORDER BY fiscal_year DESC, count(*) DESC, 1 LIMIT 1)
        SELECT b.community_xx, b.fiscal_year, b.line_code, repeat('   ', b.level) || b.line_xx AS line, b.part_xx, b.value_thousand_amd
        FROM (SELECT v.*, p.name_xx AS part_xx FROM v_community_budget v JOIN dim_part p USING (part)) b JOIN pick USING (community_id, fiscal_year)
        WHERE b.version = 'initial' AND b.measure = 'plan_annual' AND b.part = 'total' AND b.classification = 'revenue' ORDER BY b.line_code LIMIT 30""")
''')

md(
    """## 12. Schools and other institutions

Schools, clinics and museums subordinate to the marzes publish estimates and annual reports. The chart shows the operating expenditure of one ordinary school of Gegharkunik, because this marz has published the reports of the same schools every year. The median protects from single wrong values.""",
    """## 12. Դպրոցներ և այլ հաստատություններ

Մարզային ենթակայության դպրոցները, ամբուլատորիաները և թանգարանները հրապարակում են նախահաշիվներ և տարեկան հաշվետվություններ։ Գծապատկերը ցույց է տալիս Գեղարքունիքի մեկ սովորական դպրոցի գործառնական ծախսը, որովհետև այս մարզը ամեն տարի հրապարակել է նույն դպրոցների հաշվետվությունները։ Մեդիանը պաշտպանում է առանձին սխալ արժեքներից։""",
    """## 12. Школы и другие учреждения

Школы, амбулатории и музеи марзового подчинения публикуют сметы и годовые отчёты. График показывает операционные расходы одной обычной школы Гегаркуника, потому что этот марз каждый год публиковал отчёты одних и тех же школ. Медиана защищает от отдельных ошибочных значений.""",
)
code('''
    query("""
        SELECT statement_xx, count(DISTINCT institution_id) AS institutions, count(DISTINCT region_code) AS marzes, min(fiscal_year) AS from_year, max(fiscal_year) AS to_year, count(*) AS facts
        FROM v_institution_budget GROUP BY ALL ORDER BY facts DESC""")
''')
code('''
    schools = query("""
        SELECT fiscal_year, median(value_thousand_amd) / 1e3 AS million_amd, count(*) AS schools FROM (
            SELECT institution_id, fiscal_year, max(value_thousand_amd) AS value_thousand_amd FROM v_institution_budget
            WHERE region_code = 'AM-GR' AND statement = 'financial_results' AND months = 12 AND measure = 'cash' AND NOT suspicious
              AND item_hy = 'Ընդամենը գործառնական ծախսեր' AND institution_type ILIKE '%school%'
            GROUP BY ALL) GROUP BY 1 HAVING schools >= 30 ORDER BY 1""")

    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.bar(schools["fiscal_year"], schools["million_amd"], width=0.5, color=BLUE)
    for row in schools.itertuples():
        ax.text(row.fiscal_year, row.million_amd, f"{row.million_amd:.0f}", ha="center", va="bottom")
    ax.set_xticks(schools["fiscal_year"])
    ax.grid(axis="x", visible=False)
    ax.set_title("<<Gegharkunik: median operating expenditure of a school, million AMD a year | Գեղարքունիք․ դպրոցի գործառնական ծախսերի մեդիանը, մլն դրամ տարեկան | Гегаркуник: медиана операционных расходов школы, млн драмов в год>>")
    plt.show()
    schools
''')

md(
    """## 13. The administrations of the marzes

`fact_region_budget` holds estimates, budget requests and reports of the administrations. The tables differ from marz to marz, so the name of the column (`column_label_hy`) and the unit are kept with every number. Check `unit` before adding up.""",
    """## 13. Մարզպետարանները

`fact_region_budget`-ը պարունակում է մարզպետարանների նախահաշիվները, բյուջետային հայտերը և հաշվետվությունները։ Աղյուսակները մարզից մարզ տարբեր են, ուստի ամեն թվի հետ պահվում են սյունակի անվանումը (`column_label_hy`) և չափման միավորը։ Գումարելուց առաջ ստուգեք `unit`-ը։""",
    """## 13. Администрации марзов

В `fact_region_budget` лежат сметы, бюджетные заявки и отчёты самих администраций. Таблицы в разных марзах разные, поэтому с каждым числом хранятся название колонки (`column_label_hy`) и единица. Перед сложением проверяйте `unit`.""",
)
code('''
    query("""
        SELECT region_xx, kind_xx, min(fiscal_year) AS from_year, max(fiscal_year) AS to_year, count(DISTINCT sheet_id) AS sheets, count(*) AS facts
        FROM v_region_budget GROUP BY ALL ORDER BY facts DESC""")
''')
code('''
    query("""
        SELECT region_xx, fiscal_year, months, article_code, item_xx, measure, value, unit FROM v_region_budget
        WHERE article_code IS NOT NULL AND kind = 'admin_budget' AND unit = 'thousand_amd' AND value > 1000 ORDER BY fiscal_year DESC, region_xx, sheet_id, row_no, col_no LIMIT 15""")
''')

md(
    """## 14. From a number to the document

Every fact keeps `sheet_id`, `row_no` and `col_no`, that is the cell of the workbook. `v_source` gives the link to the document on the site. Tables that the project could not recognise are kept cell by cell in `raw_cell`, where the text can be searched.""",
    """## 14. Թվից դեպի փաստաթուղթ

Յուրաքանչյուր փաստ պահպանում է `sheet_id`, `row_no` և `col_no`, այսինքն՝ գրքի բջիջը։ `v_source`-ը տալիս է կայքի փաստաթղթի հղումը։ Չճանաչված աղյուսակները բջիջ առ բջիջ պահվում են `raw_cell`-ում, որտեղ կարելի է որոնել տեքստը։""",
    """## 14. От числа к документу

Каждый факт хранит `sheet_id`, `row_no` и `col_no`, то есть ячейку книги. `v_source` даёт ссылку на документ на сайте. Таблицы, которые не удалось распознать, сохранены по ячейкам в `raw_cell`, где можно искать по тексту.""",
)
code('''
    query("""
        SELECT e.community_xx, e.line_xx, e.fiscal_year, e.months, e.value_thousand_amd, s.member_name, s.sheet_name, e.row_no, e.col_no, s.url
        FROM v_community_execution e JOIN v_source s USING (sheet_id)
        WHERE e.region_code = ? AND e.fiscal_year = ? AND e.line_code = '1000' AND e.part = 'total' AND e.measure = 'actual' AND e.months = 12 ORDER BY e.value_thousand_amd DESC LIMIT 3""", [REGION, YEAR]).T
''')
code('''
    query("""
        SELECT c.text_hy, count(*) AS cells, any_value(s.url) AS url FROM raw_cell c JOIN v_source s USING (sheet_id)
        WHERE c.text_hy ILIKE '%սուբվենցիա%' GROUP BY ALL ORDER BY cells DESC LIMIT 8""")
''')

md(
    """## 15. Quality of the data

The checks run with every build. A failed check is usually an error or an omission in the source document: the number stays as published, `qc_issue` lists it. Look at it before you quote a single number.""",
    """## 15. Տվյալների որակը

Ստուգումները կատարվում են ամեն կառուցման ժամանակ։ Չանցած ստուգումը սովորաբար աղբյուրի սխալ կամ բացթողում է․ թիվը մնում է այնպես, ինչպես հրապարակված է, իսկ `qc_issue`-ն նշում է այն։ Առանձին թիվ մեջբերելուց առաջ նայեք այդ ցանկը։""",
    """## 15. Качество данных

Проверки выполняются при каждой сборке. Непройденная проверка — это обычно ошибка или пропуск в самом документе: число остаётся таким, как опубликовано, а `qc_issue` его отмечает. Загляните туда, прежде чем цитировать отдельное число.""",
)
code('''
    query("SELECT check_name, description_xx, checked, passed, 100.0 * passed / nullif(checked, 0) AS percent FROM qc_summary")
''')
code('''
    query("""
        SELECT q.check_name, q.region_code, q.subject, q.expected, q.found, s.url FROM qc_issue q JOIN v_source s USING (sheet_id)
        WHERE q.check_name = 'region_total' ORDER BY abs(q.expected - q.found) DESC LIMIT 5""")
''')
code("con.close()")


def localise(text: str, lang: str) -> str:
    position = LANGS.index(lang)
    text = re.sub(r"<<(.+?)>>", lambda m: m[1].split(" | ")[position].strip(), text)
    return re.sub(r"_xx\b", f"_{lang}", text)


def main() -> None:
    for lang in LANGS:
        notebook = nbformat.v4.new_notebook()
        for number, (kind, body) in enumerate(CELLS):
            cell = nbformat.v4.new_markdown_cell(body[lang]) if kind == "md" else nbformat.v4.new_code_cell(localise(body, lang))
            cell["id"] = f"cell-{number:02d}"
            notebook.cells.append(cell)
        notebook.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
        path = ROOT / "docs" / lang / "examples.ipynb"
        path.parent.mkdir(parents=True, exist_ok=True)
        nbformat.write(notebook, path)
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
