from django.db import models


class SpartaManager(models.Manager):
    """A manager for the models using the SPARTA database."""

    def get_queryset(self) -> models.QuerySet:
        """Return a queryset for the SPARTA database."""
        return super().get_queryset().using("sparta")


class SpartaModel(models.Model):
    """A model using the SPARTA database."""

    objects = SpartaManager()

    class Meta:  # noqa: D106
        abstract = True

    def save(self, *args, **kwargs) -> None:
        """Raise an error when trying to save a SPARTA model."""
        raise ValueError("SPARTA database is not editable by Metis.")


class SpartaEducation(SpartaModel):
    """An education from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="EducationID")
    name = models.CharField(max_length=255, db_column="EducationName")

    class Meta:  # noqa: D106
        db_table = "Education"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaProject(SpartaModel):
    """A project from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingProjectID")
    name = models.CharField(max_length=255, db_column="TrainingProjectName")
    education = models.ForeignKey(
        SpartaEducation,
        on_delete=models.DO_NOTHING,
        db_column="TrainingProjectEducationID",
        related_name="projects",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingProject"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaDiscipline(SpartaModel):
    """A discipline from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingDisciplineID")
    code = models.CharField(max_length=255, db_column="TrainingDisciplineCode")
    name = models.CharField(max_length=255, db_column="TrainingDisciplineName")
    color = models.CharField(max_length=255, db_column="TrainingDisciplineBackgroundColor")
    education = models.ForeignKey(
        SpartaEducation,
        on_delete=models.DO_NOTHING,
        db_column="TrainingDisciplineEducationID",
        related_name="disciplines",
    )
    project = models.ForeignKey(
        SpartaProject,
        on_delete=models.DO_NOTHING,
        db_column="TrainingDisciplineTrainingProjectID",
        related_name="disciplines",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingDiscipline"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaStudentGroup(SpartaModel):
    """A student group from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingStudentGroupID")
    name = models.CharField(max_length=255, db_column="TrainingStudentGroupName")

    class Meta:  # noqa: D106
        db_table = "TrainingStudentGroup"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaStudent(SpartaModel):
    """A student from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingStudentID")
    first_name = models.CharField(max_length=255, db_column="TrainingStudentFirstname")
    last_name = models.CharField(max_length=255, db_column="TrainingStudentLastname")
    email = models.CharField(max_length=255, db_column="TrainingStudentEMail")
    number = models.CharField(max_length=255, db_column="TrainingStudentCode")
    project = models.ForeignKey(
        SpartaProject,
        on_delete=models.DO_NOTHING,
        db_column="TrainingStudentTrainingProjectID",
        related_name="students",
    )
    group = models.ForeignKey(
        SpartaStudentGroup,
        on_delete=models.DO_NOTHING,
        db_column="TrainingStudentTrainingStudentGroupID",
        related_name="students",
    )
    monitors = models.ManyToManyField(
        "SpartaMonitor",
        through="SpartaStudentMonitor",
    )

    # OASIS data to sync until we get a proper API access

    oasis_uuid = models.CharField(max_length=255, db_column="TrainingStudentOasisUUID")
    image_filename = models.CharField(max_length=255, db_column="TrainingStudentImageName")
    mobile = models.CharField(max_length=255, db_column="TrainingStudentMobile")
    address_street = models.CharField(max_length=255, db_column="TrainingStudentAddressStreetName")
    address_number = models.CharField(max_length=255, db_column="TrainingStudentAddressHouseNumber")
    address_postcode = models.CharField(max_length=255, db_column="TrainingStudentAddressPostalCode")
    address_city = models.CharField(max_length=255, db_column="TrainingStudentAddressCity")
    address_country = models.CharField(max_length=255, db_column="TrainingStudentAddressCountryID")
    address_alternative = models.CharField(max_length=255, db_column="TrainingStudentAlternativeAddress1")

    class Meta:  # noqa: D106
        db_table = "TrainingStudent"
        managed = False

    def __str__(self) -> str:
        return f"{self.name} ({self.number})"

    @property
    def name(self) -> str:
        """Return the full name of the student."""
        return f"{self.first_name} {self.last_name}"


class SpartaStudentMonitor(SpartaModel):
    """A link between a student and a monitor from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingStudentLinkTrainingMonitorID")
    student = models.ForeignKey(
        SpartaStudent,
        on_delete=models.DO_NOTHING,
        db_column="TrainingStudentLinkTrainingMonitorTrainingStudentID",
        related_name="monitor_links",
    )
    monitor = models.ForeignKey(
        "SpartaMonitor",
        on_delete=models.DO_NOTHING,
        db_column="TrainingStudentLinkTrainingMonitorTrainingMonitorID",
        related_name="student_links",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingStudentLinkTrainingMonitor"
        managed = False

    def __str__(self) -> str:
        return f"{self.student} - {self.monitor}"


class SpartaPlace(SpartaModel):
    """A place from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingPlaceID")
    name = models.CharField(max_length=255, db_column="TrainingPlaceName")
    code = models.CharField(max_length=255, db_column="TrainingPlaceCode")
    education = models.ForeignKey(
        SpartaEducation,
        on_delete=models.DO_NOTHING,
        db_column="TrainingPlaceEducationID",
        related_name="places",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingPlace"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaPeriod(SpartaModel):
    """An internship period from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingPeriodID")
    name = models.CharField(max_length=255, db_column="TrainingPeriodName")
    start_date = models.DateField(db_column="TrainingPeriodStartDate")
    end_date = models.DateField(db_column="TrainingPeriodEndDate")
    project = models.ForeignKey(
        SpartaProject,
        on_delete=models.DO_NOTHING,
        db_column="TrainingPeriodTrainingProjectID",
        related_name="periods",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingPeriod"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaInternship(SpartaModel):
    """An internship from the SPARTA application."""

    TYPE_CONCEPT = 1
    TYPE_DEFINITIVE = 2

    id = models.IntegerField(primary_key=True, db_column="TrainingID")
    project = models.ForeignKey(
        SpartaProject,
        on_delete=models.DO_NOTHING,
        db_column="TrainingTrainingProjectID",
        related_name="internships",
    )
    period = models.ForeignKey(
        SpartaPeriod,
        on_delete=models.DO_NOTHING,
        db_column="TrainingTrainingPeriodID",
        related_name="internships",
    )
    student = models.ForeignKey(
        SpartaStudent,
        on_delete=models.DO_NOTHING,
        db_column="TrainingTrainingStudentID",
        related_name="internships",
    )
    place = models.ForeignKey(
        SpartaPlace,
        on_delete=models.DO_NOTHING,
        db_column="TrainingTrainingPlaceID",
        related_name="internships",
    )
    discipline = models.ForeignKey(
        SpartaDiscipline,
        on_delete=models.DO_NOTHING,
        db_column="TrainingTrainingDisciplineID",
        related_name="internships",
    )
    start_date = models.DateField(db_column="TrainingStartDate", null=True)
    end_date = models.DateField(db_column="TrainingEndDate", null=True)
    updated_at = models.DateTimeField(db_column="TrainingLastChangeDate")
    is_active = models.BooleanField(db_column="TrainingIsActive")
    type = models.IntegerField(db_column="TrainingTrainingTypeID")

    class Meta:  # noqa: D106
        db_table = "Training"
        managed = False

    def __str__(self) -> str:
        return f"sparta.id: {self.id} => {self.student} ({self.start_date} - {self.end_date})"

    @property
    def evaluation(self) -> SpartaEvaluation | None:
        """Return the evaluations associated with this internship."""
        try:
            return SpartaEvaluation.objects.get(
                project=self.project,
                period=self.period,
                student=self.student,
                place=self.place,
                is_final=True,
                is_active=True,
            )
        except SpartaEvaluation.MultipleObjectsReturned:
            print(
                f"Multiple evaluations found for project {self.project.id}, period {self.period.id}, "
                f"student {self.student.id}"
            )
        except SpartaEvaluation.DoesNotExist:
            return None

    @property
    def evaluations(self) -> models.QuerySet[SpartaEvaluation]:
        """Return the evaluations associated with this internship."""
        try:
            return SpartaEvaluation.objects.filter(
                project=self.project,
                period=self.period,
                student=self.student,
                place=self.place,
                is_final=True,
                is_active=True,
            )
        except Exception:
            return models.QuerySet()


class SpartaEvaluationFormGrade(SpartaModel):
    """A grade from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="EvaluationScaleDetailID")
    name = models.CharField(max_length=255, db_column="EvaluationScaleDetailName")
    info = models.TextField(max_length=255, db_column="EvaluationScaleDetailInfo")
    scale_id = models.IntegerField(db_column="EvaluationScaleDetailEvaluationScaleID")
    order = models.IntegerField(db_column="EvaluationScaleDetailOrderNumber")

    class Meta:  # noqa: D106
        db_table = "EvaluationScaleDetail"
        managed = False
        ordering = ["-order"]

    def __str__(self) -> str:
        return self.clean_name

    @property
    def clean_name(self) -> str:
        """Return the clean name of the grade."""
        return self.name.strip().lower().replace(" ", "_")


class SpartaEvaluationForm(SpartaModel):
    """An evaluation form from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="EvaluationFormID")
    name = models.CharField(max_length=255, db_column="EvaluationFormName")
    scale_id = models.IntegerField(db_column="EvaluationFormEvaluationScaleID")

    class Meta:  # noqa: D106
        db_table = "EvaluationForm"
        managed = False

    def __str__(self) -> str:
        return self.name

    @property
    def scores(self) -> models.QuerySet:
        """Return the grades associated with this evaluation form."""
        return SpartaEvaluationFormGrade.objects.filter(scale_id=self.scale_id)

    def get_metis_config(self) -> dict:
        """Return a dictionary with the Metis equivalent configuration for this evaluation form."""
        # process details and build the questionaire
        sections = []
        section_code = "_"

        for detail in self.details.all():
            if detail.is_section:
                section_code = detail.metis_code
                sections.append(
                    {
                        "code": section_code,
                        "title": {
                            "en": detail.clean_name,
                            "nl": detail.clean_name,
                        },
                        "items": [],
                        "with_score": False,
                        "with_remarks": True,
                    }
                )
                continue

            # section with section code `section_code`

            sec = next((s for s in sections if s["code"] == section_code), None)

            if sec is None:
                continue

            if detail.level == 2:
                data = {
                    "value": detail.metis_code,
                    "label": {
                        "en": detail.clean_name,
                        "nl": detail.clean_name,
                    },
                }

                if detail.is_yes_no:
                    data["score_type"] = "yes_no"

                if detail.is_numeric:
                    data["score_type"] = "points"
                    data["score_config"] = {
                        "max": detail.numeric_max,
                        "min": detail.numeric_min,
                    }

                sec["items"].append(data)

            if detail.level == 3:
                last_level_2 = sec["items"][-1]

                if "description" not in last_level_2:
                    last_level_2["description"] = {
                        "en": "",
                        "nl": "",
                    }

                last_level_2["description"]["en"] += f"- {detail.clean_name}\n"
                last_level_2["description"]["nl"] += f"- {detail.clean_name}\n"

        return {
            "scores": [
                {
                    "label": {
                        "en": score.info.strip(),
                        "nl": score.info.strip(),
                    },
                    "value": score.clean_name,
                    "points": index + 1,  # Add an increasing points value
                }
                for index, score in enumerate(self.scores)
            ],
            "sections": [s for s in sections if s["items"]],
        }


class SpartaEvaluationFormDetail(SpartaModel):
    """An evaluation form detail from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="EvaluationFormDetailID")
    form = models.ForeignKey(
        SpartaEvaluationForm,
        on_delete=models.DO_NOTHING,
        db_column="EvaluationFormDetailEvaluationFormID",
        related_name="details",
    )
    level = models.SmallIntegerField(db_column="EvaluationFormDetailTreeOrderLevel")
    prefix = models.CharField(max_length=255, db_column="EvaluationFormDetailCode")
    name = models.CharField(max_length=255, db_column="EvaluationFormDetailName")
    info = models.TextField(db_column="EvaluationFormDetailInfo")
    has_remarks = models.BooleanField(db_column="EvaluationFormDetailIsEvaluationComment")
    order = models.IntegerField(db_column="EvaluationFormDetailOrderNumber")
    is_yes_no = models.BooleanField(db_column="EvaluationFormDetailIsEvaluationXYN")
    is_numeric = models.BooleanField(db_column="EvaluationFormDetailIsEvaluationNumeric")
    numeric_min = models.SmallIntegerField(db_column="EvaluationFormDetailNumericMinimum")
    numeric_max = models.SmallIntegerField(db_column="EvaluationFormDetailNumericMaximum")

    class Meta:  # noqa: D106
        db_table = "EvaluationFormDetail"
        managed = False
        ordering = ["order"]

    def __str__(self) -> str:
        return self.clean_name

    @property
    def is_section(self) -> bool:
        """Return whether the evaluation form detail is a section."""
        return self.level == 1 and self.has_remarks

    @property
    def clean_name(self) -> str:
        """Return the clean name of the evaluation form detail."""
        if self.is_section:
            clean = self.name.strip()

        clean = f"{self.prefix} {self.name.strip()}".strip()

        # remove <b> and </b> tags
        clean = clean.replace("<b>", "").replace("</b>", "")
        return clean

    @property
    def metis_code(self) -> str:
        """Return the Metis code for the evaluation form detail."""
        if self.is_section:
            return f"sparta_section_{self.id}"
        return f"sparta_item_{self.id}"


class SpartaEvaluation(SpartaModel):
    """An evaluation from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingEvaluationID")
    is_final = models.BooleanField(db_column="TrainingEvaluationIsFinal")
    is_active = models.BooleanField(db_column="TrainingEvaluationIsActive")
    project = models.ForeignKey(
        SpartaProject,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationTrainingProjectID",
        related_name="evaluations",
    )
    period = models.ForeignKey(
        SpartaPeriod,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationTrainingPeriodID",
        related_name="evaluations",
    )
    student = models.ForeignKey(
        SpartaStudent,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationTrainingStudentID",
        related_name="evaluations",
    )
    place = models.ForeignKey(
        SpartaPlace,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationTrainingPlaceID",
        related_name="evaluations",
    )
    alternative_result = models.FloatField(db_column="TrainingEvaluationAlternativeResult")

    created_at = models.DateTimeField(db_column="TrainingEvaluationInsertDate")
    updated_at = models.DateTimeField(db_column="TrainingEvaluationLastChangeDate")
    updated_by = models.ForeignKey(
        "SpartaUser",
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationLastChangeAccountID",
        related_name="evaluations",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingEvaluation"
        managed = False

    def __str__(self) -> str:
        return str(self.id)

    def get_metis_data(self) -> dict:
        """Return a dictionary with the Metis equivalent data for this evaluation."""
        data = {"sections": {}}
        section_code = "_"

        for item in self.items.all():
            res = None

            if "Algemeen" in item.detail.prefix:
                data["global_remarks"] = item.remarks.strip() if item.remarks else ""
                continue

            if item.detail.is_section:
                section_code = item.detail.metis_code
                if section_code not in data["sections"]:
                    data["sections"][section_code] = {
                        "score": None,
                        "scores": {},
                        "remarks": item.remarks.strip() if item.remarks else "",
                    }
            else:
                res = [item.grade, None]

            if res and isinstance(res, list):
                if item.detail.has_remarks:
                    res.append(item.remarks.strip() if item.remarks else "")
                else:
                    res.append(None)
                data["sections"][section_code]["scores"][item.detail.metis_code] = res

        return data


class SpartaEvaluationDetail(SpartaModel):
    """An evaluation detail from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingEvaluationDetailID")
    evaluation = models.ForeignKey(
        SpartaEvaluation,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationDetailTrainingEvaluationID",
        related_name="items",
    )
    detail = models.ForeignKey(
        SpartaEvaluationFormDetail,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationDetailEvaluationFormDetailID",
        related_name="evaluation_details",
    )
    scale_grade = models.ForeignKey(
        SpartaEvaluationFormGrade,
        on_delete=models.DO_NOTHING,
        db_column="TrainingEvaluationDetailEvaluationScaleDetailID",
        related_name="evaluation_details",
        null=True,
    )
    xyn_grade = models.SmallIntegerField(db_column="TrainingEvaluationDetailXYN", null=True)
    points = models.DecimalField(max_digits=5, decimal_places=2, db_column="TrainingEvaluationDetailRating", null=True)
    remarks = models.TextField(db_column="TrainingEvaluationDetailComment")

    class Meta:  # noqa: D106
        db_table = "TrainingEvaluationDetail"
        managed = False

    def __str__(self) -> str:
        return f"{self.detail.metis_code} - {self.grade}"

    @property
    def grade(self):
        """Return the grade of the evaluation detail."""
        if self.scale_grade:
            return self.scale_grade.name.lower()
        if self.detail.is_yes_no:
            return "yes" if self.xyn_grade == 1 else "no"
        if self.detail.is_numeric:
            return self.points


class SpartaContact(SpartaModel):
    """A training contact from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingContactID")
    name = models.CharField(max_length=255, db_column="TrainingContactName")
    user = models.ForeignKey(
        "SpartaUser",
        on_delete=models.DO_NOTHING,
        db_column="TrainingContactFWAccountID",
        related_name="contacts",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingContact"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaMonitor(SpartaModel):
    """A monitor from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="TrainingMonitorID")
    name = models.CharField(max_length=255, db_column="TrainingMonitorName")
    email = models.CharField(max_length=255, db_column="TrainingMonitorEmail")
    user = models.ForeignKey(
        "SpartaUser",
        on_delete=models.DO_NOTHING,
        db_column="TrainingMonitorFWAccountID",
        related_name="monitors",
    )

    class Meta:  # noqa: D106
        db_table = "TrainingMonitor"
        managed = False

    def __str__(self) -> str:
        return self.name


class SpartaUser(SpartaModel):
    """A user from the SPARTA application."""

    id = models.IntegerField(primary_key=True, db_column="FWAccountID")
    name = models.CharField(max_length=255, db_column="FWAccountName")

    class Meta:  # noqa: D106
        db_table = "FWAccount"
        managed = False

    def __str__(self) -> str:
        return self.name
