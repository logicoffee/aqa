from datetime import date

from analytics_query_analyzer import analyze

SCHEMA = {"p": {"shop": {"events_*": {"id": "int64", "event_date": "date"}}}}


def test_suffix_reference_is_included_with_and_without_timebounds():
    sql = "select _table_suffix from `p.shop.events_*`"
    without_bounds = analyze("bigquery", sql, SCHEMA, "p")
    with_bounds = analyze("bigquery", sql, SCHEMA, "p", with_timebounds=True)
    assert without_bounds[0]["columns"] == [{"column": "_table_suffix"}]
    assert with_bounds[0]["columns"] == [
        {"column": "_table_suffix", "lower": None, "upper": None}
    ]


def test_table_groups_columns_without_bounds():
    result = analyze(
        "bigquery", "select id, event_date from `p.shop.events_*`", SCHEMA, "p"
    )
    assert result == [
        {
            "database": "p",
            "schema": "shop",
            "table": "events_*",
            "columns": [{"column": "event_date"}, {"column": "id"}],
        }
    ]


def test_table_groups_suffix_and_date_bounds_separately():
    sql = """select id from `p.shop.events_*`
        where _table_suffix between '20260101' and '20260131'
          and event_date >= date '2026-01-01'"""
    assert analyze("bigquery", sql, SCHEMA, "p", with_timebounds=True) == [
        {
            "database": "p",
            "schema": "shop",
            "table": "events_*",
            "suffix_lower": "20260101",
            "suffix_upper": "20260131",
            "columns": [
                {"column": "_table_suffix", "lower": None, "upper": None},
                {"column": "event_date", "lower": date(2026, 1, 1), "upper": None},
                {"column": "id", "lower": None, "upper": None},
            ],
        }
    ]


def test_count_star_keeps_table_with_empty_columns():
    assert analyze(
        "bigquery", "select count(*) from `p.shop.events_*`", SCHEMA, "p"
    ) == [{"database": "p", "schema": "shop", "table": "events_*", "columns": []}]


def test_count_star_with_suffix_reports_suffix_reference_and_bounds():
    rows = analyze(
        "bigquery",
        "select count(*) from `p.shop.events_*` where _table_suffix = 'abc'",
        SCHEMA,
        "p",
        with_timebounds=True,
    )
    assert rows == [
        {
            "database": "p",
            "schema": "shop",
            "table": "events_*",
            "suffix_lower": "abc",
            "suffix_upper": "abc",
            "columns": [{"column": "_table_suffix", "lower": None, "upper": None}],
        }
    ]


def test_repeated_wildcard_reads_include_unbounded_branch():
    sql = """select id from `p.shop.events_*` where _table_suffix >= '20260101'
             union all select id from `p.shop.events_*`"""
    row = analyze("bigquery", sql, SCHEMA, "p", with_timebounds=True)[0]
    assert (row["suffix_lower"], row["suffix_upper"]) == (None, None)


def test_repeated_wildcard_reads_combine_bounded_branches():
    sql = """select id from `p.shop.events_*` where _table_suffix = '20260101'
             union all select id from `p.shop.events_*` where _table_suffix = '20260131'"""
    row = analyze("bigquery", sql, SCHEMA, "p", with_timebounds=True)[0]
    assert (row["suffix_lower"], row["suffix_upper"]) == ("20260101", "20260131")


def test_regular_table_has_null_suffix_bounds():
    schema = {"p": {"shop": {"orders": {"id": "int64"}}}}
    row = analyze("bigquery", "select id from shop.orders", schema, "p", with_timebounds=True)[0]
    assert (row["suffix_lower"], row["suffix_upper"]) == (None, None)
    assert row["columns"] == [{"column": "id", "lower": None, "upper": None}]


def test_different_wildcard_names_remain_separate():
    schema = {
        "p": {"shop": {"events_*": {"id": "int64"}, "events_2026*": {"id": "int64"}}}
    }
    sql = """select id from `p.shop.events_*` where _table_suffix = '20260101'
             union all select id from `p.shop.events_2026*` where _table_suffix = '0102'"""
    rows = analyze("bigquery", sql, schema, "p", with_timebounds=True)
    assert [(r["table"], r["suffix_lower"], r["suffix_upper"]) for r in rows] == [
        ("events_*", "20260101", "20260101"),
        ("events_2026*", "0102", "0102"),
    ]
