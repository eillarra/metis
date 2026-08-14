import math
from collections import Counter
from datetime import date, datetime, time, timedelta
from hashlib import sha256
from math import ceil
from typing import TYPE_CHECKING, NamedTuple, Optional
from uuid import uuid4

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone
from pydantic import BaseModel as PydanticBaseModel
from pydantic import ConfigDict, RootModel, field_validator, model_validator
from pydantic import ValidationError as PydanticValidationError

from metis.utils.dates import minutes_to_hm, sum_times

from ..base import BaseModel, TagsMixin
from ..disciplines import Discipline
from ..rel.files import FilesMixin, SecretFileMixin, _absolute_url, append_files_tags
from ..rel.remarks import RemarksMixin, append_remarks_tags
from .evaluations import EvaluationForm


if TYPE_CHECKING:
    from ..educations import Education
    from ..places import Place
    from ..rel.signatures import Signature
    from .programs import Program


class InternshipBreak(PydanticBaseModel):
    """A break in an internship."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    start_date: date
    end_date: date

    @field_validator("start_date", "end_date")
    def validate_date(cls, value: date | str) -> date:
        """If we get a string, convert it to a date."""
        if isinstance(value, str):
            return datetime.strptime(value, "%Y-%m-%d").date()
        return value

    @model_validator(mode="after")
    def check_dates(self) -> "InternshipBreak":  # noqa: D102
        if self.start_date > self.end_date:
            raise ValueError("The start date should be before the end date.")
        return self


class InternshipBreaks(RootModel):
    """A list of breaks in an internship."""

    root: list[InternshipBreak]

    def __iter__(self):
        return iter(self.root)


class InternshipConfig(PydanticBaseModel):
    """Configuration for an internship."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    intermediate_evaluations: int | None = None

    @field_validator("intermediate_evaluations")
    def validate_intermediate_evaluations(cls, value: int | None) -> int | None:
        """Validate intermediate evaluations count."""
        if value is not None and value < 0:
            raise ValueError("intermediate_evaluations must be non-negative")
        return value


class EvaluationPeriod(NamedTuple):
    """A named tuple for an evaluation period."""

    intermediate: int
    start_at: datetime
    end_at: datetime
    official_deadline: date

    def is_final(self) -> bool:
        """Check if the evaluation period is the final one."""
        return self.intermediate == 0

    def number(self) -> int:
        """Get the number of the evaluation period."""
        return self.intermediate


class InternshipDatePeriod(NamedTuple):
    """A named tuple for an internship time period."""

    start_date: date
    end_date: date


def get_cached_evaluation_form(
    project_id: int, period_id: int | None = None, discipline_id: int | None = None
) -> Optional["EvaluationForm"]:
    """Get the evaluation form for a period and discipline.

    This checks a cache of evaluation forms for the project, period and discipline to reduce database queries.
    Necessary when requesting long lists of internships with the evaluation periods for the new UI.

    :param project_id: The ID of the project.
    :param period_id: The ID of the period.
    :param discipline_id: The ID of the discipline.
    :returns: The evaluation form for the period and discipline.
    """
    cache_key = f"evaluation_form_{project_id}_{period_id}_{discipline_id}"
    evaluation_form = cache.get(cache_key)

    if evaluation_form:
        return evaluation_form if evaluation_form != "EvaluationForm.NotFound" else None

    qs = EvaluationForm.objects.filter(project_id=project_id)

    if period_id and qs.filter(period_id=period_id).exists():
        qs = qs.filter(period_id=period_id)

    if discipline_id and qs.filter(discipline_id=discipline_id).exists():
        qs = qs.filter(discipline_id=discipline_id)

    evaluation_form = qs.first()
    cache.set(cache_key, evaluation_form or "EvaluationForm.NotFound", 5)

    return evaluation_form


def get_actual_internship_periods(
    start_date: date, end_date: date, breaks: list[InternshipBreak]
) -> list[InternshipDatePeriod]:
    """Get the actual internship periods based on the start and end date and breaks.

    If we know start and end dates, and we have breaks, we return a list of date periods.
    E.g. if we start on 2023-01-01 and end on 2023-06-30, with a break from 2023-03-01 to 2023-03-15,
    we return two date periods:
    - from 2023-01-01 to 2023-02-28
    - from 2023-03-16 to 2023-06-30

    :param start_date: The start date of the internship.
    :param end_date: The end date of the internship.
    :param breaks: A list of breaks in the internship.
    :returns: A list of InternshipDatePeriod tuples with the start and end date of the internship periods.
    """
    if isinstance(start_date, datetime):
        start_date = start_date.date()
    if isinstance(end_date, datetime):
        end_date = end_date.date()

    if not breaks:
        return [InternshipDatePeriod(start_date=start_date, end_date=end_date)]

    try:
        validated_breaks_model = InternshipBreaks.model_validate(breaks)
        breaks_list = sorted(validated_breaks_model.root, key=lambda b: b.start_date)
    except (TypeError, PydanticValidationError) as exc:
        raise ValidationError("Breaks should be a list of objects with start_date and end_date.") from exc

    periods = []
    current_period_start_date = start_date

    for break_item in breaks_list:
        if break_item.start_date > current_period_start_date:
            segment_end_date = break_item.start_date - timedelta(days=1)
            if segment_end_date >= current_period_start_date:
                periods.append(InternshipDatePeriod(start_date=current_period_start_date, end_date=segment_end_date))
        current_period_start_date = max(current_period_start_date, break_item.end_date + timedelta(days=1))

    if current_period_start_date <= end_date:
        periods.append(InternshipDatePeriod(start_date=current_period_start_date, end_date=end_date))

    return periods


def get_evaluation_periods(
    start_date: date, end_date: date, intermediates: int = 0, breaks: list[InternshipBreak] | None = None
) -> list[EvaluationPeriod]:
    """Get the evaluation periods based on the start and end date of the internship and a number of intermediates.

    Smart logic:
    1. Skip first 7 days (acclimatization)
    2. Get all workable days (excluding breaks)
    3. If multiple actual periods exist, distribute evaluations proportionally
    4. Calculate official deadlines and adjust intermediates to Wednesdays
    5. Create evaluation periods around deadlines (Sat before to Thu after)

    :param start_date: The nominal start date of the internship.
    :param end_date: The nominal end date of the internship.
    :param intermediates: The number of intermediate evaluations.
    :param breaks: A list of breaks in the internship.
    :returns: A list of EvaluationPeriod tuples with the start and end date of the evaluation periods.
    """
    grace_period_before = 2  # Monday before
    grace_period_after = 1  # Thursday after
    raw_breaks = breaks or []

    # Get actual internship periods (excluding breaks)
    actual_periods = get_actual_internship_periods(start_date, end_date, raw_breaks)
    if not actual_periods:
        return []

    # Get workable days (skip first 7 days for acclimatization)
    first_workable_day = actual_periods[0].start_date + timedelta(days=7)
    workable_days = _get_workable_days(actual_periods, first_workable_day)

    if not workable_days:
        return []

    total_evaluations = intermediates + 1  # intermediates + final

    # If multiple periods with significant breaks, distribute evaluations proportionally
    if len(actual_periods) > 1:
        return _distribute_evaluations_across_periods(
            actual_periods, workable_days, first_workable_day, intermediates, grace_period_before, grace_period_after
        )

    # Single period logic (original simple approach)
    block_size = len(workable_days) // total_evaluations

    if block_size == 0:
        # Not enough days for multiple evaluations, just return final
        deadline = workable_days[-1]  # Final evaluation uses last workable day, no Wednesday adjustment
        period_start = deadline - timedelta(days=grace_period_before)
        period_end = deadline + timedelta(days=grace_period_after)
        return [_create_evaluation_period(0, period_start, period_end, deadline)]

    evaluation_periods = []

    # Create intermediate evaluations
    for i in range(intermediates):
        deadline_idx = (i + 1) * block_size - 1
        raw_deadline = workable_days[min(deadline_idx, len(workable_days) - 1)]
        deadline = _adjust_deadline_to_wednesday(raw_deadline)  # Only intermediates get Wednesday adjustment

        # All intermediates: deadline with grace periods
        period_start = deadline - timedelta(days=grace_period_before)
        period_end = deadline + timedelta(days=grace_period_after)

        evaluation_periods.append(_create_evaluation_period(i + 1, period_start, period_end, deadline))

    # Create final evaluation
    final_deadline = workable_days[-1]  # Final evaluation uses last workable day, no Wednesday adjustment
    final_start = final_deadline - timedelta(days=grace_period_before)
    final_end = final_deadline + timedelta(days=grace_period_after)
    evaluation_periods.append(_create_evaluation_period(0, final_start, final_end, final_deadline))

    return evaluation_periods


def _distribute_evaluations_across_periods(
    actual_periods: list[InternshipDatePeriod],
    workable_days: list[date],
    first_workable_day: date,
    intermediates: int,
    grace_period_before: int,
    grace_period_after: int,
) -> list[EvaluationPeriod]:
    """Distribute evaluations proportionally across multiple internship periods."""
    # Calculate workable days for each period
    period_workable_days = []
    total_workable_days = len(workable_days)

    for period in actual_periods:
        period_days = []
        current_day = max(period.start_date, first_workable_day)
        while current_day <= period.end_date:
            if current_day in workable_days:
                period_days.append(current_day)
            current_day += timedelta(days=1)
        period_workable_days.append(period_days)

    # Calculate how many evaluations each period should get (proportionally)
    total_evaluations = intermediates + 1  # intermediates + final
    period_evaluations = []

    for i, period_days in enumerate(period_workable_days):
        if not period_days:
            period_evaluations.append(0)
            continue

        # Calculate proportion of total workable days in this period
        proportion = len(period_days) / total_workable_days

        # Allocate evaluations proportionally
        if i == len(period_workable_days) - 1:  # Last period gets remaining evaluations
            remaining = total_evaluations - sum(period_evaluations)
            period_evaluations.append(max(1, remaining))  # At least final evaluation
        else:
            allocated = max(0, round(proportion * total_evaluations))
            period_evaluations.append(allocated)

    # Ensure we have at least the final evaluation
    if sum(period_evaluations) == 0:
        period_evaluations[-1] = 1

    # Generate evaluation periods for each period
    evaluation_periods = []
    intermediate_counter = 1

    for period_idx, (period_days, num_evals) in enumerate(zip(period_workable_days, period_evaluations, strict=True)):
        if num_evals == 0 or not period_days:
            continue

        is_last_period = period_idx == len(period_workable_days) - 1

        if num_evals == 1 and is_last_period:
            # Only final evaluation in this period
            raw_deadline = period_days[-1]
            deadline = raw_deadline  # Final evaluation uses last day, no Wednesday adjustment
            period_start = deadline - timedelta(days=grace_period_before)
            period_end = deadline + timedelta(days=grace_period_after)
            evaluation_periods.append(_create_evaluation_period(0, period_start, period_end, deadline))
        else:
            # Distribute evaluations within this period
            block_size = len(period_days) // num_evals

            for i in range(num_evals):
                deadline_idx = (i + 1) * block_size - 1
                if i == num_evals - 1:  # Last evaluation in period
                    deadline_idx = len(period_days) - 1

                raw_deadline = period_days[min(deadline_idx, len(period_days) - 1)]

                # Determine if this is intermediate or final
                if is_last_period and i == num_evals - 1:
                    # Final evaluation - use last day, no Wednesday adjustment
                    deadline = raw_deadline
                    evaluation_periods.append(
                        _create_evaluation_period(
                            0,
                            deadline - timedelta(days=grace_period_before),
                            deadline + timedelta(days=grace_period_after),
                            deadline,
                        )
                    )
                else:
                    # Intermediate evaluation - adjust to Wednesday
                    deadline = _adjust_deadline_to_wednesday(raw_deadline)
                    evaluation_periods.append(
                        _create_evaluation_period(
                            intermediate_counter,
                            deadline - timedelta(days=grace_period_before),
                            deadline + timedelta(days=grace_period_after),
                            deadline,
                        )
                    )
                    intermediate_counter += 1

    return evaluation_periods


def _adjust_deadline_to_wednesday(deadline: date) -> date:
    """Adjust a deadline to the nearest appropriate Wednesday.

    - If deadline falls on Thu-Sun (3-6), move to Wednesday before
    - If deadline falls on Mon-Tue (0-1), move to next Wednesday
    - If deadline is already Wednesday (2), keep it
    """
    weekday = deadline.weekday()  # Monday is 0, Sunday is 6

    if weekday == 2:  # Already Wednesday
        return deadline
    elif weekday in (3, 4, 5, 6):  # Thu-Sun, move to Wednesday before
        days_back = weekday - 2
        return deadline - timedelta(days=days_back)
    else:  # Mon-Tue, move to next Wednesday
        days_forward = 2 - weekday
        return deadline + timedelta(days=days_forward)


def _get_workable_days(actual_periods: list[InternshipDatePeriod], first_workable_day: date) -> list[date]:
    """Get all workable days after acclimatization period."""
    workable_days = []
    for period in actual_periods:
        current_day = period.start_date
        while current_day <= period.end_date:
            if current_day >= first_workable_day:
                workable_days.append(current_day)
            current_day += timedelta(days=1)
    return workable_days


def _create_evaluation_period(intermediate: int, start_date: date, end_date: date, deadline: date) -> EvaluationPeriod:
    """Create an EvaluationPeriod with timezone-aware datetimes."""
    start_at = timezone.make_aware(datetime.combine(start_date, time(6, 0)), timezone.get_current_timezone())
    end_at = timezone.make_aware(datetime.combine(end_date, time(23, 59)), timezone.get_current_timezone())
    return EvaluationPeriod(
        intermediate=intermediate,
        start_at=start_at,
        end_at=end_at,
        official_deadline=deadline,
    )


def get_internship_tags(obj: "Internship", *, type: str = "all") -> list[str]:
    """For an internship, process the tags.

    :param obj: An instance of the Internship class.
    :param type: The type of tags to process.
    :returns: A list of tags.
    """
    obj.refresh_from_db()
    tags = obj.tags

    # certificate
    if type in {"all", "certificate"}:
        tags = [tag for tag in tags if not tag.startswith("certificate:")]

        try:
            certificate_data = obj.certificate_data  # type: ignore
        except AttributeError:
            certificate_data = None

        if certificate_data:
            if certificate_data.is_approved:  # type: ignore
                tags.append("certificate:approved")
            else:
                tags.append("certificate:pending")

    # evaluations
    if type in {"all", "evaluations"} and obj.pk and obj.evaluation_form:
        tags = [tag for tag in tags if not tag.startswith("intermediate.")]
        evaluations = obj.evaluations.all()  # type: ignore

        intermediate_evaluations = obj.configuration.intermediate_evaluations

        if intermediate_evaluations is None:
            intermediate_evaluations = obj.evaluation_form.definition["intermediate_evaluations"]

        for i in range(0, intermediate_evaluations + 1):
            if evaluations.filter(intermediate=i, is_self_evaluation=False, is_approved=True).exists():
                tags.append(f"intermediate.{i}:approved")
            elif evaluations.filter(intermediate=i, is_self_evaluation=False, is_approved=False).exists():
                tags.append(f"intermediate.{i}:not_approved")
            else:
                tags.append(f"intermediate.{i}:pending")

            if obj.evaluation_form.has_self_evaluations:
                if evaluations.filter(intermediate=i, is_self_evaluation=True, is_approved=True).exists():
                    tags.append(f"intermediate.{i}.self:approved")
                elif evaluations.filter(intermediate=i, is_self_evaluation=True, is_approved=False).exists():
                    tags.append(f"intermediate.{i}.self:not_approved")
                else:
                    tags.append(f"intermediate.{i}.self:pending")

    # hours
    if type in {"all", "hours"}:
        tags = [tag for tag in tags if not tag.startswith("hours.")]
        accepted_minutes = obj.get_total_minutes(approved_only=True)
        tags.append(f'hours.total:"{obj.total_hm}"')
        tags.append(f'hours.approved:"{minutes_to_hm(accepted_minutes)}"')

    # files
    if type in {"all", "files"}:
        tags = append_files_tags(obj, tags=tags)

    # remarks
    if type in {"all", "remarks"}:
        tags = append_remarks_tags(obj, tags=tags)

    return list(set(tags))


def get_remaining_discipline_constraints(obj: "Internship") -> list[dict]:
    """Calculate the remaining discipline constraints based on the track constraints.

    :param obj: An instance of the Internship class.
    :returns: A list of remaining DisciplineConstraint objects.
    """
    covered_counts = obj.get_counter_for_disciplines()
    remaining_constraints = []

    # check internship contraints

    if obj.track:
        for constraint in obj.track.constraints.all():  # type: ignore
            constraint_discipline_ids = list(constraint.disciplines.values_list("id", flat=True))
            remaining_min_count = constraint.min_count
            remaining_max_count = constraint.max_count or math.inf
            remaining_max_repeat = constraint.max_repeat or math.inf

            for discipline_id, count in covered_counts.items():
                if discipline_id in constraint_discipline_ids:
                    remaining_min_count = remaining_min_count - count
                    remaining_max_count = remaining_max_count - count
                    remaining_max_repeat = remaining_max_repeat - 1

            remaining_constraint = {
                "min_count": max(0, remaining_min_count),
                "max_count": max(0, remaining_max_count),
                "max_repeat": max(0, remaining_max_repeat),
                "disciplines": constraint.disciplines.all(),
            }

            remaining_constraints.append(remaining_constraint)

    return remaining_constraints


def validate_breaks(obj: "Internship") -> None:
    """Validate the breaks for an internship.

    This function checks whether the breaks are valid for the given internship.
    Raises a ValidationError if the breaks are invalid.

    :param obj: An instance of the Internship class.
    :raises ValidationError: If the breaks are invalid
    """
    try:
        breaks = InternshipBreaks.model_validate(obj.breaks)
    except (TypeError, PydanticValidationError) as exc:
        raise ValidationError("Breaks should be a list of objects with start_date and end_date.") from exc

    start_date = (
        obj.start_date if isinstance(obj.start_date, date) else datetime.strptime(obj.start_date, "%Y-%m-%d").date()
    )
    end_date = obj.end_date if isinstance(obj.end_date, date) else datetime.strptime(obj.end_date, "%Y-%m-%d").date()

    for break_ in breaks:
        if break_.start_date < start_date or break_.end_date > end_date:
            raise ValidationError("Breaks should be within the start and end date of the internship.")


def validate_discipline_choice(obj: "Internship") -> None:
    """TODO: this needs refactoring."""
    """
    Validate if the chosen discipline for an internship is available and meets the constraints.

    This function checks whether the chosen discipline is one of the available disciplines
    for the given internship program, and if it meets the remaining constraints for the student.
    Raises a ValidationError if the chosen discipline is invalid.

    :param obj: An instance of the Internship class.
    :raises ValidationError: If the chosen discipline is not available for the internship program
        or does not meet the remaining constraints for the student.
    """
    if obj.discipline not in obj.get_available_disciplines():
        extra_info = f": {obj.period.program_internship}" if obj.period else "."
        raise ValidationError(f"Chosen discipline is not available for this internship{extra_info}")

    if obj.track:
        max_repeat = obj.track.constraints.first().max_repeat
        if max_repeat and obj.get_counter_for_disciplines()[obj.discipline_id] >= max_repeat:
            raise ValidationError(
                "Chosen discipline does not meet the remaining constraints for this internship: "
                f"{obj.track}, {obj.student}"
            )

    for constraint in get_remaining_discipline_constraints(obj):
        if constraint["max_count"] == 0:
            raise ValidationError("Chosen discipline does not meet the remaining constraints for this internship.")


class Internship(FilesMixin, RemarksMixin, TagsMixin, SecretFileMixin, BaseModel):
    """An internship for a student."""

    PREPLANNING = "preplanning"
    CONCEPT = "concept"
    DEFINITIVE = "definitive"
    CANCELLED = "cancelled"
    UNSUCCESSFUL = "unsuccessful"
    STATUS_CHOICES = [
        (PREPLANNING, "Preplanning"),
        (CONCEPT, "Concept"),
        (DEFINITIVE, "Definitive"),
        (CANCELLED, "Cancelled"),
        (UNSUCCESSFUL, "Unsuccessful"),
    ]

    project = models.ForeignKey("metis.Project", related_name="internships", on_delete=models.PROTECT)
    period = models.ForeignKey("metis.Period", related_name="internships", null=True, on_delete=models.SET_NULL)
    track = models.ForeignKey("metis.Track", related_name="internships", null=True, on_delete=models.SET_NULL)

    student = models.ForeignKey("metis.Student", related_name="internships", null=True, on_delete=models.PROTECT)
    project_place = models.ForeignKey(
        "metis.ProjectPlace", related_name="internships", null=True, on_delete=models.PROTECT
    )
    start_date = models.DateField()
    end_date = models.DateField()
    breaks = models.JSONField(default=list)
    is_approved = models.BooleanField(default=False)

    discipline = models.ForeignKey("metis.Discipline", related_name="internships", null=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=CONCEPT)
    config = models.JSONField(default=dict)

    uuid = models.UUIDField(default=uuid4, editable=False, unique=True)

    # evaluation_deadline = models.DateField()  # this can be used for cases > reviews
    # reviewers (beoordelaars)

    def __str__(self) -> str:
        return f"{self.student} - {self.place} ({self.discipline})"

    def clean(self) -> None:
        """Validate the internship data.

        - only if status is `preplanning`, the place can be None  # TODO
        - the place is one of the places available for the project
        - the selected student is part of the selected project
        - the selected period is part of the selected project
        - the selected period.program_internship is part of the selected track (if a track is selected)
        - the dates are within the selected period, and valid
        - if the student has previous internships in same Track, check if DisciplineConstraint allows it
        - TODO: if Education has place rules, check if the place is allowed
        """
        if self.student and self.student.project_id != self.project_id:
            raise ValidationError("The chosen student is not part of the chosen project.")
        if self.period and self.period.project_id != self.project_id:
            raise ValidationError("The chosen period is not part of the chosen project.")
        if self.project_place and self.project_place.project_id != self.project_id:
            raise ValidationError("The chosen place is not part of the chosen project.")
        if (
            self.period
            and self.track
            and not self.track.program_internships.filter(id=self.period.program_internship_id).count()
        ):
            raise ValidationError("The chosen program internship is not part of the chosen track.")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError("The chosen start date is after the chosen end date.")
        if not self.project_place and self.status != self.PREPLANNING:
            raise ValidationError("A place is required if the internship is not in preplanning status.")

        validate_breaks(self)
        validate_discipline_choice(self)

        try:
            InternshipConfig.model_validate(self.config)
        except PydanticValidationError as exc:
            raise ValidationError({"config": str(exc)}) from exc

        return super().clean()

    def save(self, *args, **kwargs) -> None:
        """Save the internship.

        Some fields are automatically filled in when the internship is created:
        - start_date and end_date are filled in based on the period (if not already set)
        - is_approved is set to True if the education has automatic_internship_approval enabled
        """
        if not self.pk and self.period:
            if not self.start_date:
                self.start_date = self.period.start_date
            if not self.end_date:
                self.end_date = self.period.end_date

        if not self.pk and self.education.configuration["automatic_internship_approval"]:
            self.is_approved = self.status != self.PREPLANNING

        super().save(*args, **kwargs)

    @property
    def configuration(self) -> InternshipConfig:
        """Get the validated configuration as a Pydantic model."""
        return InternshipConfig.model_validate(self.config)

    @classmethod
    def approve(cls, internship: "Internship", signature: "Signature") -> None:
        """Approve an internship, without calling clean() on the model. A signature is required.

        This is done by the Place admin.
        """
        if not signature or not signature.content_object == internship:
            raise ValidationError("A signature is required to approve an internship.")

        if not internship.is_approved:
            cls.objects.filter(id=internship.id).update(is_approved=True)  # type: ignore

    @classmethod
    def update_tags(cls, internship: "Internship", *, type: str = "all") -> None:
        """Update tags for an internship, without calling clean() on the model."""
        tags = get_internship_tags(internship, type=type)
        cls.objects.filter(id=internship.id).update(tags=tags)

    def can_be_managed_by(self, user) -> bool:
        """Check if the user can manage this internship."""
        return self.project.can_be_managed_by(user)

    def can_be_viewed_by(self, user) -> bool:
        """Check if the user can view this internship."""
        return (
            self.student.user == user  # type: ignore
            or self.mentors.filter(user=user).exists()  # type: ignore
            or self.project.supervisors.filter(user=user).exists()  # type: ignore
            or (self.place.can_be_managed_by(user) if self.place else False)
        )

    @property
    def is_active(self) -> bool:
        """A boolean indicating whether the internship is active or not."""
        return self.start_date <= timezone.localtime().date() <= self.end_date

    @property
    def is_successful(self) -> bool:
        """A boolean indicating whether the internship is successful or not."""
        return self.status == self.DEFINITIVE

    @property
    def actual_dates(self) -> list[InternshipDatePeriod]:
        """Get the actual date periods of the internship, taking into account breaks."""
        return get_actual_internship_periods(self.start_date, self.end_date, self.breaks)

    @property
    def block_name(self) -> str:
        """The name of the block of the internship."""
        return self.period.program_internship.block.name if self.period else ""

    @property
    def duration_weeks(self) -> int:
        """The duration of the internship in weeks."""
        return ceil((self.end_date - self.start_date).days / 7)

    @property
    def education(self) -> "Education":
        """The education of the internship."""
        return self.project.education

    @property
    def evaluation_form(self) -> Optional["EvaluationForm"]:
        """The evaluation form for this internship."""
        return get_cached_evaluation_form(self.project_id, self.period_id, self.discipline_id)  # type: ignore

    @property
    def evaluation_periods(self) -> list[EvaluationPeriod]:
        """The evaluation periods for the internship."""
        if not self.evaluation_form:
            return []

        return self.get_evaluation_periods(self.evaluation_form)

    @property
    def place(self) -> Optional["Place"]:
        """The place of the internship."""
        return self.project_place.place if self.project_place else None

    @property
    def program(self) -> Optional["Program"]:
        """The program of the internship."""
        return self.period.program_internship.block.program if self.period else None

    @property
    def total_minutes(self) -> int:
        """The total amount of minutes worked during the internship."""
        return self.get_total_minutes()

    @property
    def total_hm(self) -> str:
        """The total amount of hours worked during the internship."""
        return minutes_to_hm(self.total_minutes)

    @property
    def approved_hm(self) -> str:
        """The total amount of hours worked during the internship, excluding unapproved timesheets."""
        approved_minutes = self.get_total_minutes(approved_only=True)
        return minutes_to_hm(approved_minutes)

    @property
    def certificate_hm(self) -> str:
        """The total amount of hours worked during the internship, including certificate_data items."""
        approved_minutes = self.get_total_minutes(approved_only=True)

        if not self.certificate_data or not self.certificate_data.is_approved:  # type: ignore
            return minutes_to_hm(approved_minutes)

        total_minutes = approved_minutes + sum_times([item for item in self.certificate_data.data.values()])

        return minutes_to_hm(total_minutes)

    @property
    def final_score(self) -> float | None:
        """The final score for the internship."""
        from metis.services.evaluator import get_evaluator

        return get_evaluator(self).evaluate()

    @property
    def secret(self) -> str:
        """A secret string for the internship."""
        return sha256(f"{self.uuid}{settings.SECRET_KEY}".encode()).hexdigest()

    def accepts_cases(self) -> bool:
        """Check if the internship accepts cases."""
        raise NotImplementedError

    def get_available_disciplines(self) -> models.QuerySet["Discipline"]:
        """Return a set of all available disciplines included in the constraints.

        :returns: A QuerySet of Discipline objects.
        """
        if self.period and self.period.program_internship:
            program_disciplines = self.period.program_internship.get_available_disciplines()
            if program_disciplines.exists():
                return program_disciplines

        return self.track.get_available_disciplines() if self.track else Discipline.objects.none()

    def get_covered_disciplines(self) -> models.QuerySet["Discipline"]:
        """If a track exists, it returns a list of disciplines that have already been covered by this student.

        :returns: A QuerySet of Discipline objects.
        """
        if self.track is None or self.student is None:
            return Discipline.objects.none()

        skip = {self.CANCELLED, self.UNSUCCESSFUL}
        past_internships = (
            self.student.internships.exclude(pk=self.pk)
            .exclude(status__in=skip)
            .filter(track=self.track, start_date__lt=self.start_date)
        )
        return Discipline.objects.filter(internships__in=past_internships)

    def get_counter_for_disciplines(self) -> Counter:
        """Return a dictionary of discipline IDs and their count for this internship.

        :returns: A dictionary of disciplines and their count for this internship.
        """
        if not self.track:
            return Counter()

        return Counter(self.get_covered_disciplines().values_list("id", flat=True))

    def get_intermediate_evaluations_count(self, evaluation_form: "EvaluationForm") -> int:
        """Get the number of intermediate evaluations for the internship.

        Checks the custom configuration first, falls back to form default.

        :param evaluation_form: The evaluation form to get the default count from.
        :returns: The number of intermediate evaluations.
        """
        intermediate_evaluations = self.configuration.intermediate_evaluations

        if intermediate_evaluations is None:
            intermediate_evaluations = evaluation_form.definition["intermediate_evaluations"]

        return intermediate_evaluations

    def get_evaluation_periods(self, evaluation_form: "EvaluationForm") -> list[EvaluationPeriod]:
        """Get the evaluation periods for the internship."""
        intermediate_evaluations = self.get_intermediate_evaluations_count(evaluation_form)
        return get_evaluation_periods(self.start_date, self.end_date, intermediate_evaluations, self.breaks)

    def get_total_minutes(self, *, approved_only: bool = False) -> int:
        """Get the total amount of minutes worked during the internship."""
        qs = self.timesheets.all()  # type: ignore

        if approved_only:
            qs = qs.filter(is_approved=True)

        return sum_times([timesheet.duration for timesheet in qs])

    def __getattr__(self, name: str) -> object:
        """Handle dynamic method calls for generated document URLs.

        Supports patterns:
        - get_shared_document_url_{template_code}: Returns URL for generated documents

        This takes precedence over SecretFileMixin's __getattr__ for generated documents.

        :param name: The method name being accessed.
        :returns: The dynamically generated method.
        :raises AttributeError: If the method name doesn't match expected patterns.
        """
        if name.startswith("get_shared_document_url_"):
            template_code = name.replace("get_shared_document_url_", "")
            return lambda: self._get_shared_document_url(template_code)

        return super().__getattr__(name)

    def _get_shared_document_url(self, template_code: str) -> str:
        """Get the shared URL for a generated document.

        Generated PDFs (e.g. ``affiche``, ``infofiche_student``, ``logboek``) are
        declared per education in the ``generated_document_types`` configuration
        list. Unlike uploaded files (``DocumentType`` rows), they are rendered
        on-the-fly from HTML templates by ``InternshipPdfSecretView``.

        When the given ``template_code`` is not declared in the education's
        ``generated_document_types`` config, a ``#not-found-{template_code}``
        placeholder is returned instead of a URL. The ``#``-prefixed format
        avoids conflicts with markdown link syntax (``[text]({{ tag }})`` would
        otherwise render as ``[text]([code])`` — a broken link).

        The URL is absolute (built from the current Django ``Site``) so email
        templates render clickable links without a manual ``{{ base_url }}``
        prefix.

        :param template_code: The code of the generated document type.
        :returns: The absolute URL to access the generated document, or a
            ``#not-found-{template_code}`` placeholder.
        """
        generated_types = self.education.configuration.get("generated_document_types", [])
        codes = {gdt["code"] for gdt in generated_types if gdt.get("code")}

        if template_code not in codes:
            return f"#not-found-{template_code}"

        return _absolute_url(reverse("internship_shared_document", args=[self.uuid, self.secret, template_code]))


class Mentor(BaseModel):
    """A Mentor is a User that is linked to an Internship."""

    internship = models.ForeignKey("metis.Internship", related_name="mentors", on_delete=models.CASCADE)
    user = models.ForeignKey("metis.User", related_name="mentorships", on_delete=models.PROTECT)
    is_primary = models.BooleanField(default=False)

    class Meta:  # noqa: D106
        db_table = "metis_internship_mentors"
        unique_together = ["internship", "user"]

    def clean(self) -> None:
        """Validate the mentor.

        - The user must be a mentor for the place of the internship.
        """
        if not self.internship.place.contacts.filter(user_id=self.user_id, is_mentor=True).exists():  # type: ignore
            raise ValidationError("The chosen user is not a valid mentor for the chosen place.")
        return super().clean()


class Supervisor(BaseModel):
    """An supervisor is the university contact for an internship."""

    internship = models.ForeignKey("metis.Internship", related_name="supervisors", on_delete=models.CASCADE)
    user = models.ForeignKey("metis.User", related_name="supervisions", on_delete=models.PROTECT)
    is_primary = models.BooleanField(default=False)

    class Meta:  # noqa: D106
        db_table = "metis_internship_supervisors"
        unique_together = ["internship", "user"]

    def clean(self) -> None:
        """Validate the supervisor.

        - The user must be a supervisor for the project of the internship.
        """
        if not self.internship.project.supervisors.filter(user_id=self.user_id).exists():  # type: ignore
            raise ValidationError("The chosen user is not a valid supervisor for the chosen project.")
        return super().clean()


@receiver(post_save, sender=Internship)
def post_save_internship(sender, instance: Internship, created: bool, **kwargs) -> None:
    """Post-save signal handler for the Internship model.

    This function automatically assigns mentors.
    """
    if created and instance.place:
        assignment_mode = instance.education.configuration.get("automatic_mentor_assignment", "none")

        if assignment_mode != "none":
            qs = instance.place.contacts.filter(is_mentor=True)
            if assignment_mode == "admin":
                qs = qs.filter(is_admin=True)

            user_ids = qs.values_list("user_id", flat=True)  # type: ignore
            Mentor.objects.bulk_create(
                [Mentor(internship=instance, user_id=user_id) for user_id in user_ids],
                ignore_conflicts=True,
            )
