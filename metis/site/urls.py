from django.urls import path

from metis.site import views

from .views.custom.revaki import RevakiEvaluationsExcelView


urlpatterns = [
    # main apps
    path("places/<int:place_id>/", views.PlaceOfficeRedirectView.as_view(), name="place_office_redirect"),
    path("places/<int:place_id>/<int:project_id>/", views.PlaceOfficeView.as_view(), name="place_office"),
    path("stagebureau/<slug:education_code>/", views.EducationOfficeView.as_view(), name="education_office"),
    path(
        "stagebureau/revaki/tmp/evaluaties_<int:year>.xlsx", RevakiEvaluationsExcelView.as_view(), name="revaki_excel"
    ),
    path("stages/<slug:education_code>/", views.StudentAreaRedirectView.as_view(), name="student_area_redirect"),
    path("stages/<slug:education_code>/<int:project_id>/", views.StudentAreaView.as_view(), name="student_area"),
    path(
        "stages/<slug:education_code>/stageplaats/",
        views.StudentProposeInternshipPlaceView.as_view(),
        name="student_propose_place",
    ),
    path("supervised-projects/<int:project_id>/", views.SupervisorAreaView.as_view(), name="supervisor_area"),
    # pages
    path("", views.HomeView.as_view(), name="homepage"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    # files  # TODO: refactor
    path("files/p/proj_<int:project_id>_<slug:file_code>.xlsx", views.ProjectExcelView.as_view(), name="project_excel"),
    path("files/q/<int:questioning_id>.<slug:file_type>", views.QuestioningFileView.as_view(), name="questioning_file"),
    path("files/q/planning/<int:questioning_id>.xlsx", views.PlanningFileView.as_view(), name="planning_file"),
    path("files/e/<uuid:uuid>.pdf", views.EvaluationPdfView.as_view(), name="evaluation_pdf"),
    path("files/i/<uuid:uuid>_<slug:template_code>.pdf", views.InternshipPdfView.as_view(), name="internship_pdf"),
    path("files/s/<uuid:uuid>.pdf", views.SignaturePdfView.as_view(), name="signature_pdf"),
    # TODO: refactor names
    path("files/~c/<uuid:uuid>.pdf", views.CertificatePdfView.as_view(), name="certificate_pdf"),
    path(
        "files/~i/<uuid:uuid>/<slug:secret>/<slug:template_code>.pdf",
        views.InternshipPdfSecretView.as_view(),
        name="internship_shared_document",
    ),
    # Legacy redirect URLs for backward compatibility
    path(
        "files/~i/<uuid:uuid>/<slug:secret>/<path:file>",
        views.LegacyMediaFileRedirectView.as_view(),
        name="legacy_internship_media_file_redirect",
    ),
    path(
        "files/~p/<uuid:uuid>/<slug:secret>/<path:file>",
        views.LegacyMediaFileRedirectView.as_view(),
        name="legacy_project_media_file_redirect",
    ),
    # legacy files
    path(
        "stages/<slug:education_code>/files/p/<int:period_id>/project_place_information.<slug:file_type>",
        views.StudentAreaProjectPlacesPdfView.as_view(),
        name="student_area_report",
    ),
    path(
        "questionings/confirm-uptodate/<str:token>/",
        views.QuestioningUpdateInfoSheetConfirmationView.as_view(),
        name="questioning_confirm_uptodate",
    ),
]
