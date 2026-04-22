from datetime import date

from metis.models import (
    Discipline,
    Education,
    Faculty,
    Program,
    ProgramBlock,
    ProgramInternship,
    Track,
    TrackInternship,
)


def create_revaki_program() -> Program:
    """Create a REVAKI program with the following structure.

    - Program has internships: 1A, 2A, 3A
    - Internships are distributed across 3 blocks: Ba3, Ma1, Ma2
    - There is one track: A (1A, 2A, 3A)

    Track discipline constraints:
    - Track A: 3 times logopedics

    :returns: An instance of program with the specified structure.
    """
    # Create Education
    faculty, _ = Faculty.objects.get_or_create(name="Faculty of Medicine and Health Sciences")
    education, _ = Education.objects.get_or_create(faculty=faculty, name="Rehabilitation Sciences and Physiotherapy")

    # Create Program
    program = Program.objects.create(
        education=education, name="REVAKI", valid_from=date(2020, 1, 1), valid_until=date(2030, 12, 31)
    )

    # Create Program Blocks
    ba3 = ProgramBlock.objects.create(program=program, name="Ba3", position=1)
    ma1 = ProgramBlock.objects.create(program=program, name="Ma1", position=2)
    ma2 = ProgramBlock.objects.create(program=program, name="Ma2", position=3)

    # Create Disciplines
    mss, _ = Discipline.objects.get_or_create(name="mss")
    pcv, _ = Discipline.objects.get_or_create(name="pcv")
    n, _ = Discipline.objects.get_or_create(name="n")
    psy, _ = Discipline.objects.get_or_create(name="psy")
    ger, _ = Discipline.objects.get_or_create(name="ger")
    ng, _ = Discipline.objects.get_or_create(name="ng")

    # Create Program Internships
    for i, code in enumerate(["1A", "2A", "3A", "4A", "1B", "2B", "3B"]):
        block = [ba3, ma1, ma1, ma2, ba3, ma1, ma2][i]
        ProgramInternship.objects.create(block=block, name=f"Internship {code}")

    internships = ProgramInternship.objects.order_by("id")

    # Create Tracks and constraints  # TODO: this needs to be fixed with the actual programme
    track_a = Track.objects.create(program=program, name="Track A")
    track_b = Track.objects.create(program=program, name="Track B")

    track_a.constraints.create(min_count=4, max_count=4, max_repeat=2)
    track_a.constraints.first().disciplines.set([mss, pcv])

    track_b.constraints.create(min_count=3, max_count=3, max_repeat=2)
    track_b.constraints.first().disciplines.set([mss, pcv])

    # Create Track Internships
    for i, internship in enumerate(internships[:4], start=1):
        TrackInternship.objects.create(track=track_a, internship=internship, position=i)

    for i, internship in enumerate(internships[4:], start=1):
        TrackInternship.objects.create(track=track_b, internship=internship, position=i)

    # Create internship constraints
    for internship in internships:
        if "1B" in internship.name or "3B" in internship.name:
            internship.add_required_discipline(mss)

        elif "2B" in internship.name:
            internship.add_required_discipline(pcv)

        else:
            internship.constraints.create(min_count=1, max_count=1)
            internship.constraints.first().disciplines.set([mss, pcv])

    return program
