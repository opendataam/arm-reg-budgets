# Տվյալների բառարան

[English](../en/data_dictionary.md) | **Հայերեն** | [Русский](../ru/data_dictionary.md)

Այս էջը ստեղծում է `make docs` հրամանը։ Մի խմբագրեք այն ձեռքով։

## Աղյուսակներ

### `dim_region`

Հայաստանի մարզերը, ISO 3166-2 կոդերով։ Երևանը մարզ չէ և ընդգրկված չէ

Տողեր: 10

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `site` | VARCHAR | mtad.am-ի ենթադոմենը, որտեղ մարզի պաշտոնական կայքն է |
| `url` | VARCHAR | Հասցեն կայքում |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |
| `center_en` | VARCHAR | Մարզկենտրոնը |

### `dim_community`

Հաշվետվություններում հանդիպող համայնքներն ու բնակավայրերը, ներառյալ 2015–2022 թթ. խոշորացված համայնքները

Տողեր: 923

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `community_id` | VARCHAR | Համայնք, dim_community։ Բանալին կայուն է՝ մարզի կոդ և լատինատառ անվանում |
| `region_code` | VARCHAR | Մարզ, dim_region |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |
| `is_town` | BOOLEAN | true՝ քաղաքային համայնքների համար |
| `territory_code` | VARCHAR | Ներկայումս գոյություն ունեցող համայնքի կոդը (ինչպես arm-territories հավաքածուում), NULL՝ խոշորացված համայնքների համար |
| `former_names` | VARCHAR | Նախկին անվանումները՝ կետ-ստորակետով բաժանված |

### `dim_budget_line`

Համայնքների բյուջեի պաշտոնական ձևերի տողերը՝ 1xxx եկամուտներ, 2xxx գործառական, 4xxx–6xxx տնտեսագիտական, 8xxx ֆինանսավորում։ M.. կոդերը և + նշանով կոդերը ավելացրել է նախագիծը ձևերից դուրս տողերի համար

Տողեր: 551

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `line_code` | VARCHAR | Բյուջեի ձևի տողը, dim_budget_line |
| `classification` | VARCHAR | revenue, functional, economic, financing կամ memo |
| `parent_code` | VARCHAR | Հիերարխիայի վերևի տողը |
| `level` | INTEGER | Հիերարխիայի մակարդակը, 0 = ընդամենը |
| `article_code` | VARCHAR | Բյուջետային դասակարգման հոդվածի կոդը, եթե ձևում կա |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |

### `dim_measure`

Ինչ է ցույց տալիս գումարը՝ պլան, փաստացի, մնացորդ

Տողեր: 16

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `sort_order` | INTEGER | Ցուցադրման հերթականությունը |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |

### `dim_part`

Համայնքի բյուջեի մասերը՝ վարչական և ֆոնդային

Տողեր: 3

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `part` | VARCHAR | Բյուջեի մասը՝ total, admin, fund (dim_part) |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |

### `dim_statement`

Հաստատությունների ֆինանսական հաշվետվությունների տեսակները

Տողեր: 9

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `statement` | VARCHAR | Հաշվետվության տեսակը, dim_statement |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |

### `dim_document_kind`

Փաստաթղթերի տեսակներն ըստ կայքի բաժնի

Տողեր: 12

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `kind` | VARCHAR | Փաստաթղթի տեսակը, dim_document_kind |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |

### `dim_indicator`

Համայնքների աղյուսակների այն սյունակները, որոնք բյուջեի տողեր չեն՝ հաստիքներ, աշխատավարձ, պարտքեր, ապառքներ, մանկապարտեզներ։ Անվանումներից հանված են ամսաթվերն ու համարակալումը

Տողեր: 454

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `indicator_id` | INTEGER | Ցուցանիշ, dim_indicator։ Համարները կարող են փոխվել բազան նորից կառուցելիս |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |
| `unit` | VARCHAR | thousand_amd կամ count՝ որոշված անվանման բառերով |
| `translation_method` | VARCHAR | manual (կազմված է այս բազայի համար այն ԱԲ գործակալի կողմից, որը հավաքել է բազան), dictionary (հարակից բազաներից), place (համայնքների անուններ), lmstudio_…_checked (մեքենայական թարգմանություն տեղային մոդելով, գործակալը կարդացել և ընդունել է), lmstudio_… առանց _checked-ի (ոչ ոք չի կարդացել, կարող է սխալ լինել) կամ NULL, երբ թարգմանություն չկա |

### `dim_item`

Հաստատությունների և մարզպետարանի նախահաշիվների ու հաշվետվությունների տողերը։ Գրության տարբերակները միավորված են

Տողեր: 6 493

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `item_id` | INTEGER | Հաշվետվության տողը, dim_item։ Համարները կարող են փոխվել բազան նորից կառուցելիս |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |
| `translation_method` | VARCHAR | manual (կազմված է այս բազայի համար այն ԱԲ գործակալի կողմից, որը հավաքել է բազան), dictionary (հարակից բազաներից), place (համայնքների անուններ), lmstudio_…_checked (մեքենայական թարգմանություն տեղային մոդելով, գործակալը կարդացել և ընդունել է), lmstudio_… առանց _checked-ի (ոչ ոք չի կարդացել, կարող է սխալ լինել) կամ NULL, երբ թարգմանություն չկա |

### `dim_institution`

Մարզային ենթակայության հաստատությունները՝ դպրոցներ, առողջության կենտրոններ, թանգարաններ։ Անգլերեն և ռուսերեն անվանումները կազմված են կանոններով

Տողեր: 2 012

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `institution_id` | VARCHAR | Հաստատություն, dim_institution |
| `region_code` | VARCHAR | Մարզ, dim_region |
| `name_hy` | VARCHAR | Հայերեն անվանում |
| `name_en` | VARCHAR | Անգլերեն անվանում |
| `name_ru` | VARCHAR | Ռուսերեն անվանում |
| `institution_type` | VARCHAR | Տեսակը՝ Secondary School, Primary Health Care Centre և այլն |
| `institution_key` | VARCHAR | Գրության տարբերակները միավորող բանալի՝ վայր և անվանում, տեսակ, համար |

### `meta_document`

Կայքերի բյուջետային բաժիններում գտնված բոլոր փաստաթղթերը։ in_scope = false՝ ավագանու որոշումներ և հաշվետվություններ, որոնք բյուջեի մասին չեն․ դրանք ցուցակագրված են, բայց չեն ներբեռնվել

Տողեր: 32 812

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `document_id` | VARCHAR | Փաստաթուղթ, meta_document (կայք և հասցեի հեշ) |
| `region_code` | VARCHAR | Մարզ, dim_region |
| `kind` | VARCHAR | Փաստաթղթի տեսակը, dim_document_kind |
| `in_scope` | BOOLEAN | Փաստաթուղթը ֆինանսական է և պահանջվել է կայքից |
| `title_hy` | VARCHAR | Վերնագիրն աղբյուրում |
| `label_en` | VARCHAR | Նկարագրություն՝ կազմված տեսակից, մարզից, համայնքից և ժամանակաշրջանից, ոչ թե վերնագրի թարգմանություն |
| `label_ru` | VARCHAR | Նույնը՝ ռուսերեն |
| `page_title_hy` | VARCHAR | Էջի վերնագիրը |
| `url` | VARCHAR | Հասցեն կայքում |
| `page_url` | VARCHAR | Էջի հասցեն |
| `extension` | VARCHAR | Ընդլայնումը հասցեում |
| `format` | VARCHAR | Ձևաչափն ըստ բովանդակության՝ xls, xlsx, doc, docx, pdf, zip… |
| `http_status` | INTEGER | 200՝ ներբեռնված, 404՝ կայքի չաշխատող հղում, NULL՝ չի պահանջվել |
| `bytes` | BIGINT | Չափը բայթերով |
| `sha256` | VARCHAR | Ֆայլի SHA-256 |
| `server_date` | DATE | Ֆայլի ամսաթիվը սերվերում, միայն եթե վերնագրում տարի չկա |

### `meta_document_link`

Էջերը, որտեղ հրապարակված է փաստաթուղթը․ մեկ փաստաթուղթը կարող է հղված լինել մի քանի էջից

Տողեր: 34 886

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `document_id` | VARCHAR | Փաստաթուղթ, meta_document (կայք և հասցեի հեշ) |
| `kind` | VARCHAR | Փաստաթղթի տեսակը, dim_document_kind |
| `page_url` | VARCHAR | Էջի հասցեն |
| `page_title_hy` | VARCHAR | Էջի վերնագիրը |
| `title_hy` | VARCHAR | Վերնագիրն աղբյուրում |
| `position` | INTEGER | Հղման հերթական համարն էջում |

### `meta_file`

Ֆայլեր՝ փաստաթղթեր և արխիվների անդամներ (file_id = document_id/համար)

Տողեր: 23 045

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `file_id` | VARCHAR | Ֆայլ, meta_file |
| `document_id` | VARCHAR | Փաստաթուղթ, meta_document (կայք և հասցեի հեշ) |
| `member_name` | VARCHAR | Ճանապարհն արխիվի ներսում |
| `format` | VARCHAR | Ձևաչափն ըստ բովանդակության՝ xls, xlsx, doc, docx, pdf, zip… |
| `bytes` | BIGINT | Չափը բայթերով |
| `sha256` | VARCHAR | Ֆայլի SHA-256 |
| `status` | VARCHAR | Ընթերցման արդյունքը |
| `sheet_count` | INTEGER | Թերթերի կամ աղյուսակների քանակը |
| `page_count` | INTEGER | Էջերի քանակը, PDF |
| `text_layer` | VARCHAR | PDF-ի համար՝ armenian, garbled (առանց Unicode տառատեսակ) կամ none (սկան) |
| `error` | VARCHAR | Ինչու ֆայլը չկարդացվեց |

### `meta_sheet`

Աղյուսակային գրքերի թերթերը և Word ու PDF ֆայլերի աղյուսակները՝ դրանց մասին նախագծի բոլոր որոշումներով

Տողեր: 48 921

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `file_id` | VARCHAR | Ֆայլ, meta_file |
| `document_id` | VARCHAR | Փաստաթուղթ, meta_document (կայք և հասցեի հեշ) |
| `sheet_no` | INTEGER | Թերթի համարը ֆայլում, 1-ից |
| `sheet_name` | VARCHAR | Թերթի անվանումը |
| `title_hy` | VARCHAR | Վերնագիրն աղբյուրում |
| `form` | VARCHAR | Ճանաչված ձևը՝ community_matrix, community_indicator, community_budget, item_table, institution_matrix, other, text, empty, hidden, personal_data |
| `classification` | VARCHAR | revenue, functional, economic, financing կամ memo |
| `unit` | VARCHAR | Չափման միավորը՝ thousand_amd, million_amd, amd, usd, count, percent, year կամ unknown |
| `region_code` | VARCHAR | Մարզ, dim_region |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `as_of_date` | DATE | Հաշվետու ժամանակաշրջանի վերջին օրը |
| `period_rule` | VARCHAR | Ինչպես է որոշվել ժամանակաշրջանը։ agreed՝ վերնագիրն ու գլխագիրը համընկնում են, heading կամ title՝ հայտնի է միայն մեկը, title_differs՝ գլխագիրը չի թարմացվել, heading_differs՝ վերցված է գլխագիրը, stale_sheet՝ գրքում մնացած հին թերթ, other_marz՝ այլ մարզի թերթ, page_or_cover՝ էջից կամ շապիկից, server_date՝ տարին վերցված է ֆայլի ամսաթվից |
| `source_rank` | INTEGER | Եթե մի քանի թերթ ունեն նույն ցուցանիշը, վերցվում է ամենաբարձր աստիճանը՝ 3 համընկնող, 2 մեկ աղբյուր, 1 լուծված հակասություն, 0 հին թերթ, −1 այլ մարզի թերթ |
| `community_id` | VARCHAR | Համայնք, dim_community։ Բանալին կայուն է՝ մարզի կոդ և լատինատառ անվանում |
| `institution_id` | VARCHAR | Հաստատություն, dim_institution |
| `statement` | VARCHAR | Հաշվետվության տեսակը, dim_statement |
| `version` | VARCHAR | initial (սկզբնական), amended (վերնագրում նշված է փոփոխված կամ ճշտված) կամ execution (ձևն ունի փաստացի թվեր) |
| `target` | VARCHAR | Փաստերի աղյուսակը, որտեղ են թերթի արժեքները, raw_cell կամ NULL, եթե դրանք բեռնված չեն |
| `status` | VARCHAR | loaded կամ չբեռնելու պատճառը՝ duplicate, stale_copy, foreign_template, personal_data, unstructured, double_breakdown, no_period, no_communities, text, empty, hidden |
| `value_count` | INTEGER | Ճանաչված գումարների քանակը |
| `suspicious` | BOOLEAN | Հաշվետվությունը հակասում է տարվա մյուս հաշվետվություններին․ մարզի ընդամենը նվազում է, թեև հաշվետվություններն աճողական են։ Թվերը բեռնված են, v_community_annual-ը դրանք բաց է թողնում |

### `meta_column`

Համայնքների աղյուսակների սյունակների սկզբնական վերնագրերը և դրանց մեկնաբանությունը

Տողեր: 214 427

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |
| `label_hy` | VARCHAR | Սյունակի վերնագիրն աղբյուրում |
| `line_code` | VARCHAR | Բյուջեի ձևի տողը, dim_budget_line |
| `part` | VARCHAR | Բյուջեի մասը՝ total, admin, fund (dim_part) |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `column_year` | INTEGER | Սյունակի վերնագրում նշված տարին |

### `meta_build`

Հավաքագրման ամսաթիվը, տարբերակները և կառուցման հաշվիչները

Տողեր: 2

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `key` | VARCHAR | Հատկության անվանումը |
| `value` | VARCHAR | Հրապարակված գումարը |

### `fact_community_execution`

Համայնքների բյուջեների կատարումն ըստ բյուջեի տողերի, աճողական՝ հունվարի 1-ից։ Հազար դրամ։ Զրոյական արժեքները չեն պահվում

Տողեր: 2 483 222

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `community_id` | VARCHAR | Համայնք, dim_community։ Բանալին կայուն է՝ մարզի կոդ և լատինատառ անվանում |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `as_of_date` | DATE | Հաշվետու ժամանակաշրջանի վերջին օրը |
| `line_code` | VARCHAR | Բյուջեի ձևի տողը, dim_budget_line |
| `part` | VARCHAR | Բյուջեի մասը՝ total, admin, fund (dim_part) |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `value` | DOUBLE | Հրապարակված գումարը |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |

### `fact_region_execution`

Նույն աղյուսակների «Ընդամենը» տողերը, ինչպես տպված են աղբյուրում։ Մի գումարեք համայնքների տողերի հետ։ Հազար դրամ

Տողեր: 117 752

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `as_of_date` | DATE | Հաշվետու ժամանակաշրջանի վերջին օրը |
| `line_code` | VARCHAR | Բյուջեի ձևի տողը, dim_budget_line |
| `part` | VARCHAR | Բյուջեի մասը՝ total, admin, fund (dim_part) |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `value` | DOUBLE | Հրապարակված գումարը |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |

### `fact_community_indicator`

Հաստիքներ, աշխատավարձի ֆոնդ, պարտքեր, ապառքներ, մանկապարտեզներ և բյուջեի տող չունեցող այլ սյունակներ։ Չափման միավորը dim_indicator-ում է

Տողեր: 217 994

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `community_id` | VARCHAR | Համայնք, dim_community։ Բանալին կայուն է՝ մարզի կոդ և լատինատառ անվանում |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `as_of_date` | DATE | Հաշվետու ժամանակաշրջանի վերջին օրը |
| `indicator_id` | INTEGER | Ցուցանիշ, dim_indicator։ Համարները կարող են փոխվել բազան նորից կառուցելիս |
| `reference_year` | INTEGER | Սյունակի վերնագրում նշված տարին, օրինակ՝ պարտքի տարին |
| `part` | VARCHAR | Բյուջեի մասը՝ total, admin, fund (dim_part) |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `value` | DOUBLE | Հրապարակված գումարը |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |

### `fact_community_budget`

Առանձին համայնքների հաստատված բյուջեները (պաշտոնական ձևի վեց հատված)։ Հազար դրամ

Տողեր: 412 806

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `community_id` | VARCHAR | Համայնք, dim_community։ Բանալին կայուն է՝ մարզի կոդ և լատինատառ անվանում |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `version` | VARCHAR | initial (սկզբնական), amended (վերնագրում նշված է փոփոխված կամ ճշտված) կամ execution (ձևն ունի փաստացի թվեր) |
| `line_code` | VARCHAR | Բյուջեի ձևի տողը, dim_budget_line |
| `article_code` | VARCHAR | Տնտեսագիտական հոդվածը 6-րդ հատվածում, որտեղ գործառական տողերը բաժանված են հոդվածների․ մյուս հատվածներում՝ NULL |
| `part` | VARCHAR | Բյուջեի մասը՝ total, admin, fund (dim_part) |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `value` | DOUBLE | Հրապարակված գումարը |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |

### `fact_institution_budget`

Դպրոցների, առողջության կենտրոնների և մարզային այլ հաստատությունների նախահաշիվներն ու ֆինանսական հաշվետվությունները։ Տողերի հերթականությունը՝ sheet_id, row_no

Տողեր: 1 241 081

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `institution_id` | VARCHAR | NULL, եթե թերթում հաստատություն նշված չէ կամ այն մարզի բոլոր հաստատությունների ամփոփումն է |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `statement` | VARCHAR | Հաշվետվության տեսակը, dim_statement |
| `item_id` | INTEGER | Հաշվետվության տողը, dim_item։ Համարները կարող են փոխվել բազան նորից կառուցելիս |
| `article_code` | VARCHAR | Տողում տպված տնտեսագիտական հոդվածի կոդը |
| `item_no` | VARCHAR | Տողի համարը, ինչպես տպված է |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `value` | DOUBLE | Հրապարակված գումարը |
| `unit` | VARCHAR | Թերթում գրված միավորը՝ thousand_amd, million_amd, amd կամ unknown (սովորաբար՝ հազար դրամ) |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |

### `fact_region_budget`

Մարզպետարանի պետական բյուջեի միջոցները՝ հայտեր, բաշխում ըստ ծրագրերի, ֆինանսավորման հաշվետվություններ։ Չափման միավորները տարբեր են ըստ սյունակների

Տողեր: 44 604

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `region_code` | VARCHAR | Մարզ, dim_region |
| `kind` | VARCHAR | Փաստաթղթի տեսակը, dim_document_kind |
| `fiscal_year` | INTEGER | Բյուջետային տարի |
| `months` | INTEGER | Հաշվետվության ընդգրկած ամիսները՝ 3 = առաջին եռամսյակ, 12 = ամբողջ տարի |
| `item_id` | INTEGER | Հաշվետվության տողը, dim_item։ Համարները կարող են փոխվել բազան նորից կառուցելիս |
| `article_code` | VARCHAR | Տողում տպված տնտեսագիտական հոդվածի կոդը |
| `program_code` | VARCHAR | Տողում տպված պետական բյուջեի ծրագրի կոդը |
| `item_no` | VARCHAR | Տողի համարը, ինչպես տպված է |
| `measure` | VARCHAR | Ինչ է ցույց տալիս գումարը, dim_measure |
| `column_year` | INTEGER | Սյունակի վերնագրում նշված տարին |
| `column_label_hy` | VARCHAR | Սյունակի վերնագիրն աղբյուրում |
| `value` | DOUBLE | Հրապարակված գումարը |
| `unit` | VARCHAR | Չափման միավորը՝ thousand_amd, million_amd, amd, usd, count, percent, year կամ unknown |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |

### `raw_cell`

Այն թերթերի բջիջները, որոնց ձևը չի ճանաչվել՝ հաստիքացուցակներ, միջնաժամկետ ծրագրի հաշվարկներ, հավելվածներ։ Թարգմանված չեն

Տողեր: 2 769 611

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `row_no` | INTEGER | Թերթի տողը, 1-ից |
| `col_no` | INTEGER | Թերթի սյունակը, 1-ից |
| `text_hy` | VARCHAR | Բջջի տեքստը |
| `number` | DOUBLE | Բջջի թիվը |

### `qc_issue`

Ավտոմատ ստուգումների արդյունքները։ Թվերը չեն ուղղվում, աղբյուրները մեջբերվում են այնպես, ինչպես կան

Տողեր: 5 361

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `check_name` | VARCHAR | Ստուգման անվանումը, qc_summary |
| `severity` | VARCHAR | info, warning կամ error |
| `region_code` | VARCHAR | Մարզ, dim_region |
| `sheet_id` | VARCHAR | Աղբյուր թերթ, meta_sheet (file_id#թերթի համար) |
| `subject` | VARCHAR | Ինչի մասին է դիտարկումը՝ համայնք, տարի, ամիսներ, տող |
| `expected` | DOUBLE | Ստուգման ակնկալած արժեքը |
| `found` | DOUBLE | Արժեքն աղբյուրում |

### `qc_summary`

Ավտոմատ ստուգումների ամփոփումը

Տողեր: 15

| Սյունակ | Տիպ | Նշանակություն |
|---|---|---|
| `check_name` | VARCHAR | Ստուգման անվանումը, qc_summary |
| `checked` | BIGINT | Ստուգված դեպքերի քանակը |
| `passed` | BIGINT | Հաջող դեպքերի քանակը |
| `description_hy` | VARCHAR | Ինչ է ստուգվում, հայերեն |
| `description_en` | VARCHAR | Ինչ է ստուգվում, անգլերեն |
| `description_ru` | VARCHAR | Ինչ է ստուգվում, ռուսերեն |

## Դիտումներ (views)

### `v_community_execution`

fact_community_execution՝ անվանումներով երեք լեզվով

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `part`, `part_hy`, `part_en`, `part_ru`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_region_execution`

Մարզերի ընդամենը գումարները, ինչպես տպված են հաշվետվություններում, անվանումներով

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `part`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_community_annual`

Յուրաքանչյուր մարզի և տարվա վերջին հաշվետվությունը՝ տարեկան պլանը և փաստացին կողք կողքի։ months = 12 նշանակում է, որ տարին ամբողջական է։ Մյուսներին հակասող հաշվետվությունները (meta_sheet.suspicious) բաց են թողնված

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `line_hy`, `line_en`, `line_ru`, `part`, `plan_thousand_amd`, `actual_thousand_amd`.

### `v_community_summary`

Մեկ տող՝ մեկ համայնք և մեկ տարի, վերջին հաշվետվությունից, հազար դրամ՝ եկամուտներ, սեփական եկամուտներ, ծախսեր և դրանց երկու մասերը

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `revenue_months`, `expenditure_months`, `revenue_plan`, `revenue_actual`, `own_revenue_actual`, `expenditure_plan`, `expenditure_actual`, `administrative_expenditure_actual`, `fund_expenditure_actual`.

### `v_community_indicator`

fact_community_indicator՝ անվանումներով երեք լեզվով

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `fiscal_year`, `months`, `as_of_date`, `indicator_id`, `indicator_hy`, `indicator_en`, `indicator_ru`, `unit`, `reference_year`, `part`, `measure`, `value`, `sheet_id`, `row_no`, `col_no`.

### `v_community_budget`

fact_community_budget՝ անվանումներով երեք լեզվով

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `fiscal_year`, `months`, `version`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `article_code`, `part`, `measure`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_institution_budget`

fact_institution_budget՝ անվանումներով երեք լեզվով և հազար դրամի վերածված արժեքով

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `institution_id`, `institution_hy`, `institution_en`, `institution_ru`, `institution_type`, `fiscal_year`, `months`, `statement`, `statement_hy`, `statement_en`, `statement_ru`, `item_id`, `item_hy`, `item_en`, `item_ru`, `article_code`, `item_no`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value`, `unit`, `value_thousand_amd`, `suspicious`, `sheet_id`, `row_no`, `col_no`.

### `v_region_budget`

fact_region_budget՝ անվանումներով երեք լեզվով

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `kind`, `kind_hy`, `kind_en`, `kind_ru`, `fiscal_year`, `months`, `item_id`, `item_hy`, `item_en`, `item_ru`, `article_code`, `program_code`, `item_no`, `measure`, `column_year`, `column_label_hy`, `value`, `unit`, `sheet_id`, `row_no`, `col_no`.

### `v_document`

Փաստաթղթերի ցանկը՝ բեռնված թերթերի քանակով

Սյունակներ: `document_id`, `region_code`, `region_hy`, `region_en`, `region_ru`, `kind`, `kind_hy`, `kind_en`, `kind_ru`, `in_scope`, `title_hy`, `label_en`, `label_ru`, `url`, `http_status`, `format`, `bytes`, `sheets`, `loaded_sheets`.

### `v_source`

Փաստերի ցանկացած աղյուսակի sheet_id-ից դեպի կայքի փաստաթուղթը

Սյունակներ: `sheet_id`, `sheet_name`, `sheet_title_hy`, `member_name`, `document_id`, `document_title_hy`, `label_en`, `label_ru`, `url`.

### `v_coverage`

Որ տարիներն ու ժամանակաշրջաններն են առկա յուրաքանչյուր մարզի և տվյալների հավաքածուի համար

Սյունակներ: `region_code`, `region_hy`, `region_en`, `region_ru`, `dataset`, `fiscal_year`, `periods`, `facts`.
