from datetime import datetime, time

from django.utils import timezone
from huey import crontab
from huey.contrib.djhuey import db_periodic_task

from metis.models.stages.internships import Internship
from metis.services.mailer.evaluations import schedule_evaluation_reminder
from metis.utils.dates import remind_deadline


@db_periodic_task(crontab(hour="8", minute="0"))
def schedule_evaluation_emails() -> None:
    """Check which evaluations need to happen and schedule the emails to mentors."""
    now = timezone.localtime()
    active_internships = Internship.objects.filter(
        status=Internship.DEFINITIVE, start_date__lte=now, end_date__gte=now
    ).prefetch_related("project__education")

    for internship in active_internships:
        remind_before = internship.education.configuration["email_remind_before"]

        for evaluation_period in internship.evaluation_periods:
            if not (evaluation_period.start_at <= now <= evaluation_period.end_at):
                continue

            # The reminder anchors on the official deadline of the period, not on the
            # end of the open window, so it can fire on the deadline day itself.
            deadline = timezone.make_aware(datetime.combine(evaluation_period.official_deadline, time(23, 59)))

            if not remind_deadline(
                now,
                deadline,
                remind_before=remind_before,
            ):
                continue

            # A self-evaluation by the student does not close the period for the
            # mentors: only a place evaluation does.
            if internship.evaluations.filter(  # type: ignore
                intermediate=evaluation_period.intermediate, is_self_evaluation=False
            ).exists():
                continue

            schedule_evaluation_reminder(internship, evaluation_period)
