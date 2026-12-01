"""Keep existing SQL lineage assertions readable after grouping results by table."""

from analytics_query_analyzer import analyze as analyze_grouped


def analyze(*args, **kwargs):
    tables = analyze_grouped(*args, **kwargs)
    rows = []
    for table in tables:
        identity = {key: table[key] for key in ("database", "schema", "table")}
        for column in table["columns"]:
            rows.append({**identity, **column})
        if "suffix_lower" in table and (
            table["suffix_lower"] is not None or table["suffix_upper"] is not None
        ):
            rows.append(
                {
                    **identity,
                    "column": "_table_suffix",
                    "lower": table["suffix_lower"],
                    "upper": table["suffix_upper"],
                }
            )
        elif not table["columns"]:
            row = {**identity, "column": None}
            if "suffix_lower" in table:
                row.update(lower=None, upper=None)
            rows.append(row)
    return sorted(
        rows,
        key=lambda row: (
            row["database"],
            row["schema"],
            row["table"],
            row["column"] or "",
        ),
    )
