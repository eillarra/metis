import pytest
from django.core.exceptions import ValidationError

from metis.models.stages import Evaluation
from metis.utils.factories import InternshipFactory, StudentFactory
from metis.utils.fixtures.forms.evaluations import get_audio_internship_evaluation_form_klinisch


@pytest.mark.django_db
class TestEvaluationCustomCount:
    """Tests for evaluations with custom intermediate_evaluations count."""

    def test_get_intermediate_evaluations_count_uses_custom_value(self, t_project):
        """Test that get_intermediate_evaluations_count returns custom value when set."""
        student = StudentFactory.create(project=t_project)
        period = t_project.periods.first()
        project_place = t_project.place_set.first()
        available_disciplines = period.program_internship.get_available_disciplines()

        # Create internship with custom intermediate evaluations count
        custom_count = 5
        internship = InternshipFactory.create(
            project=t_project,
            period=period,
            project_place=project_place,
            student=student,
            discipline=available_disciplines.first(),
            config={"intermediate_evaluations": custom_count},
        )

        evaluation_form = internship.evaluation_form
        assert evaluation_form is not None

        # Should return custom value
        assert internship.get_intermediate_evaluations_count(evaluation_form) == custom_count

    def test_get_intermediate_evaluations_count_uses_form_default(self, t_project):
        """Test that get_intermediate_evaluations_count returns form default when custom not set."""
        student = StudentFactory.create(project=t_project)
        period = t_project.periods.first()
        project_place = t_project.place_set.first()
        available_disciplines = period.program_internship.get_available_disciplines()

        # Create internship without custom intermediate evaluations count
        internship = InternshipFactory.create(
            project=t_project,
            period=period,
            project_place=project_place,
            student=student,
            discipline=available_disciplines.first(),
        )

        evaluation_form = internship.evaluation_form
        assert evaluation_form is not None

        # Should return form's default value
        form_default = evaluation_form.definition["intermediate_evaluations"]
        assert internship.get_intermediate_evaluations_count(evaluation_form) == form_default

    def test_evaluation_clean_validates_against_custom_count(self, t_project):
        """Test that Evaluation.clean() validates against custom intermediate_evaluations."""
        student = StudentFactory.create(project=t_project)
        period = t_project.periods.first()
        project_place = t_project.place_set.first()
        available_disciplines = period.program_internship.get_available_disciplines()

        # Create internship with custom count of 2
        custom_count = 2
        internship = InternshipFactory.create(
            project=t_project,
            period=period,
            project_place=project_place,
            student=student,
            discipline=available_disciplines.first(),
            config={"intermediate_evaluations": custom_count},
        )

        evaluation_form = internship.evaluation_form
        assert evaluation_form is not None

        # Get proper evaluation data structure
        form_data = get_audio_internship_evaluation_form_klinisch()
        data = {
            "global_score": "zg",
            "global_remarks": "test remarks",
            "sections": {},
        }

        for section in form_data["sections"]:
            data["sections"][section["code"]] = {
                "score": "zg",
                "scores": {},
                "remarks": "test",
            }
            for item in section["items"]:
                data["sections"][section["code"]]["scores"][item["value"]] = ("zg", None)

        # Creating evaluation with intermediate=2 should be valid
        evaluation = Evaluation(
            internship=internship,
            form=evaluation_form,
            intermediate=2,
            data=data,
        )
        evaluation.clean()  # Should not raise

        # Creating evaluation with intermediate=3 should fail
        evaluation_invalid = Evaluation(
            internship=internship,
            form=evaluation_form,
            intermediate=3,
            data=data,
        )

        with pytest.raises(ValidationError, match="Intermediate evaluation number is too high"):
            evaluation_invalid.clean()

    def test_evaluation_clean_validates_against_form_default_when_no_custom(self, t_project):
        """Test that Evaluation.clean() validates against form default when no custom count."""
        student = StudentFactory.create(project=t_project)
        period = t_project.periods.first()
        project_place = t_project.place_set.first()
        available_disciplines = period.program_internship.get_available_disciplines()

        # Create internship without custom count
        internship = InternshipFactory.create(
            project=t_project,
            period=period,
            project_place=project_place,
            student=student,
            discipline=available_disciplines.first(),
        )

        evaluation_form = internship.evaluation_form
        assert evaluation_form is not None
        form_default = evaluation_form.definition["intermediate_evaluations"]

        # Get proper evaluation data structure
        form_data = get_audio_internship_evaluation_form_klinisch()
        data = {
            "global_score": "zg",
            "global_remarks": "test remarks",
            "sections": {},
        }

        for section in form_data["sections"]:
            data["sections"][section["code"]] = {
                "score": "zg",
                "scores": {},
                "remarks": "test",
            }
            for item in section["items"]:
                data["sections"][section["code"]]["scores"][item["value"]] = ("zg", None)

        # Creating evaluation with intermediate <= form_default should be valid
        evaluation = Evaluation(
            internship=internship,
            form=evaluation_form,
            intermediate=min(form_default, 1),
            data=data,
        )
        evaluation.clean()  # Should not raise

        # Creating evaluation with intermediate > form_default should fail
        evaluation_invalid = Evaluation(
            internship=internship,
            form=evaluation_form,
            intermediate=form_default + 1,
            data=data,
        )

        with pytest.raises(ValidationError, match="Intermediate evaluation number is too high"):
            evaluation_invalid.clean()

    def test_evaluation_periods_respect_custom_count(self, t_project):
        """Test that evaluation periods are calculated with custom intermediate_evaluations."""
        student = StudentFactory.create(project=t_project)
        period = t_project.periods.first()
        project_place = t_project.place_set.first()
        available_disciplines = period.program_internship.get_available_disciplines()

        # Create internship with custom count of 3
        custom_count = 3
        internship = InternshipFactory.create(
            project=t_project,
            period=period,
            project_place=project_place,
            student=student,
            discipline=available_disciplines.first(),
            config={"intermediate_evaluations": custom_count},
        )

        evaluation_form = internship.evaluation_form
        assert evaluation_form is not None

        # Get evaluation periods
        periods = internship.get_evaluation_periods(evaluation_form)

        # Should have custom_count + 1 periods (intermediates + final)
        assert len(periods) == custom_count + 1

        # Check that we have the right intermediate numbers
        intermediate_numbers = [p.intermediate for p in periods]
        assert 1 in intermediate_numbers
        assert 2 in intermediate_numbers
        assert 3 in intermediate_numbers
        assert 0 in intermediate_numbers  # final
