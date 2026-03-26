from functools import reduce
from itertools import product
from typing import TYPE_CHECKING

import polars as pl

from metis.utils.dates import get_time_difference, minutes_to_hm, time_to_minutes


if TYPE_CHECKING:
    from metis.models.stages.internships import Internship


def format_percentage(value: float, total: float, default: str = "0%") -> str:
    """Format a percentage based on a value and a total."""
    if value == 0 or total == 0:
        return default
    percentage = (value / total) * 100
    return f"{percentage:.1f}%"


def get_stageoverzicht_context(internship: "Internship", config: dict) -> dict:
    """Get the stageoverzicht context.

    This helper goes through the timesheets for a given Audio / Logo internship and combines the
    extra data to a dictionary that can be used in the PDF template.

    :param internship: The internship to get the stageoverzicht context for.
    :param config: The configuration for the timesheets (TimesheetsConfig).
    """
    field_codes = ["stoornis", "kv", "dt", "oz"]
    field_full_options = {}
    field_options = {}

    for fieldset in config["form"]["fieldsets"]:
        for field in fieldset["fields"][0]["fields"]:  # dagboek
            if field["code"] in field_codes:
                field_full_options[field["code"]] = field.get("options", [])
                field_options[field["code"]] = [option["value"] for option in field.get("options", [])]

    # Generate all possible combinations of "dt", "kv", and "oz" to create column keys
    combinations = list(product(field_options["dt"], field_options["kv"], field_options["oz"]))
    column_keys = [f"{dt}_{kv}_{oz}" for dt, kv, oz in combinations] + ["missing_combination"]

    rows = []
    effective_hours_spent = 0
    detailed_hours = 0
    ignored_activities = 0

    for timesheet in internship.timesheets.all():  # type: ignore
        effective_hours_spent += time_to_minutes(timesheet.duration)

        if timesheet.data:
            for entry in timesheet.data.get("dagboek", []):
                start_time, end_time = entry.get("beginuur"), entry.get("einduur")

                if not start_time or not end_time:
                    # If either start_time or end_time is missing, skip this entry
                    ignored_activities += 1
                    continue

                try:
                    time_spent = get_time_difference(start_time, end_time)
                    stoornis = entry.get("stoornis", "-")  # "-" for missing stoornis
                    dt = entry.get("dt")
                    kv = entry.get("kv")
                    oz = entry.get("oz")
                    combination = f"{dt}_{kv}_{oz}" if dt and kv and oz else "missing_combination"
                    rows.append({"stoornis": stoornis, "combination": combination, "time_spent": time_spent})
                    detailed_hours += time_spent
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid times in timesheet: id={timesheet.id} start_time={start_time}, end_time={end_time}"
                    ) from exc

    # Add missing combinations to the rows
    if detailed_hours < effective_hours_spent:
        rows.append(
            {
                "stoornis": "-",
                "combination": "missing_combination",
                "time_spent": effective_hours_spent - detailed_hours,
            }
        )

    if not rows:
        return {
            "stoornissen": {
                option["value"]: option["label"]["nl"] for option in field_full_options.get("stoornis", [])
            },
            "stageoverzicht": [],
            "column_keys": column_keys + ["total", "percentage"],
            "footer_totals": {k: "-" for k in column_keys + ["total"]},
            "footer_percentages": {k: "-" for k in column_keys + ["total"]},
            "ignored_activities": ignored_activities,
        }

    df = pl.DataFrame(rows)

    df_aggregated = df.group_by(["stoornis", "combination"]).agg(pl.sum("time_spent").alias("total_time_spent"))
    df_pivoted = df_aggregated.pivot(
        "combination", index="stoornis", values="total_time_spent", aggregate_function="sum"
    ).fill_null(0)

    # Ensure all columns from column_keys are present in df_pivoted, filling missing ones with 0
    for key in column_keys:
        if key not in df_pivoted.columns:
            df_pivoted = df_pivoted.with_columns(pl.lit(0).alias(key))

    df_pivoted = df_pivoted.with_columns(reduce(lambda a, b: a + b, [pl.col(c) for c in column_keys]).alias("total"))
    grand_total = df_pivoted["total"].sum()

    base_df = pl.DataFrame({"stoornis": field_options["stoornis"] + ["-"]})
    final_df = base_df.join(df_pivoted, on="stoornis", how="left").fill_null(0)

    transformed_data = [
        {k: minutes_to_hm(v, "-") if k != "stoornis" else v for k, v in row.items()}
        | {"percentage": format_percentage(row["total"], grand_total, "-")}
        for row in final_df.to_dicts()
    ]

    # Calculate column totals for the footer row
    column_totals = final_df.select([pl.sum(col).alias(col) for col in column_keys])
    column_totals = column_totals.with_columns(
        reduce(lambda a, b: a + b, [pl.col(col) for col in column_keys]).alias("total")
    )

    # Convert final DataFrames to dictionaries for Django template
    footer_totals = footer_totals = {
        k: minutes_to_hm(v[0], "-") for k, v in column_totals.to_dict(as_series=False).items()
    }
    footer_percentages = {k: format_percentage(column_totals[k][0], grand_total, "-") for k in column_totals.columns}

    return {
        "stoornissen": {option["value"]: option["label"]["nl"] for option in field_full_options["stoornis"]},
        "stageoverzicht": transformed_data,
        "column_keys": column_keys + ["total", "percentage"],
        "footer_totals": footer_totals,
        "footer_percentages": footer_percentages,
        "ignored_activities": ignored_activities,
    }
