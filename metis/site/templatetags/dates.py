from django.template.defaultfilters import register


@register.filter(name="hm_to_text")
def hm_to_text(value: str) -> str:
    """Convert a HH:mm string to 'HH uur mm min'."""
    if not value:
        return ""
    try:
        hours, minutes = map(int, value.split(":"))
        return f"{hours} uur {minutes} min"
    except ValueError:
        return "Ongeldige tijdsindeling"


@register.filter(name="semester_info")
def semester_info(internship) -> str:
    """Generate semester text for internship based on start and end dates."""
    if not internship or not internship.start_date or not internship.end_date:
        return ""

    start_date = internship.start_date
    end_date = internship.end_date

    months_nl = {
        1: "januari",
        2: "februari",
        3: "maart",
        4: "april",
        5: "mei",
        6: "juni",
        7: "juli",
        8: "augustus",
        9: "september",
        10: "oktober",
        11: "november",
        12: "december",
    }

    # Determine semester based on start month
    # Semester 1: September to February (months 9-12 and 1-2)
    # Semester 2: February to June/July (months 2-7)
    start_month = start_date.month

    semester = "1ste" if start_month >= 9 or start_month <= 2 else "2de"

    start_month_text = months_nl[start_month]
    end_month_text = months_nl[end_date.month]

    start_year = start_date.strftime("'%y")
    end_year = end_date.strftime("'%y")

    return (
        f"In de loop van het {semester} semester van het academiejaar "
        f"({start_month_text} {start_year} – {end_month_text} {end_year})"
    )
