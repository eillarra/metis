from rest_framework.routers import DefaultRouter
from rest_framework.viewsets import ViewSet

from metis.api import views


PARENT_LOOKUP_PREFIX = "parent_lookup_"


class NestedRegistryItem:
    """Represents a registered nested resource, allowing further nesting via :meth:`register`."""

    def __init__(self, router, parent_prefix, parent_item=None, parent_viewset=None):
        self.router = router
        self.parent_prefix = parent_prefix
        self.parent_item = parent_item
        self.parent_viewset = parent_viewset

    def register(self, prefix, viewset, basename, parents_query_lookups):
        """Register a child resource nested under this item.

        :param prefix: URL prefix for the child resource.
        :param viewset: The viewset class to register.
        :param basename: Base name for URL reversing.
        :param parents_query_lookups: List of lookup field names for each parent level.
        :returns: A new :class:`NestedRegistryItem` for further nesting.
        """
        self.router._register(
            prefix=self._build_prefix(current_prefix=prefix, parents_query_lookups=parents_query_lookups),
            viewset=viewset,
            basename=basename,
        )
        return NestedRegistryItem(router=self.router, parent_prefix=prefix, parent_item=self, parent_viewset=viewset)

    def _build_prefix(self, current_prefix, parents_query_lookups):
        """Build the full URL prefix including all parent path segments."""
        return f"{self._build_parent_prefix(parents_query_lookups)}/{current_prefix}"

    def _build_parent_prefix(self, parents_query_lookups):
        """Recursively build the parent URL prefix with capture groups for each lookup."""
        prefix = "/"
        current_item = self
        i = len(parents_query_lookups) - 1
        while current_item:
            lookup_value_regex = getattr(current_item.parent_viewset, "lookup_value_regex", "[^/.]+")
            lookup_key = PARENT_LOOKUP_PREFIX + parents_query_lookups[i]
            prefix = f"{current_item.parent_prefix}/(?P<{lookup_key}>{lookup_value_regex})/{prefix}"
            i -= 1
            current_item = current_item.parent_item
        return prefix.strip("/")


class NestedRouterMixin:
    """Mixin that adds nested resource registration to a DRF router."""

    def _register(self, *args, **kwargs):
        """Delegate to the underlying router's register method."""
        return super().register(*args, **kwargs)

    def register(self, *args, **kwargs):
        """Register a resource and return a :class:`NestedRegistryItem` for nesting children.

        :returns: A :class:`NestedRegistryItem` allowing child resources to be registered.
        """
        self._register(*args, **kwargs)
        return NestedRegistryItem(
            router=self,
            parent_prefix=self.registry[-1][0],
            parent_viewset=self.registry[-1][1],
        )


class DummyViewSet(ViewSet):
    """Dummy viewset to register nested routes."""


class Router(NestedRouterMixin, DefaultRouter):
    """Router for Metis API."""

    def __init__(self, version="v1"):
        super().__init__()

        self.schema_title = f"Metis API {version}"

        # /email_templates/

        self.register("email_templates", views.EmailTemplateViewSet, basename="email-template")

        # /users/

        self.register("users", views.UserViewSet, basename="user")

        # /rel/{parent_lookup_content_type_id}/{parent_lookup_object_id}/remarks/

        rel_routes_pql = ["content_type_id", "object_id"]
        rel_routes = self.register(r"rel/(?P<parent_lookup_content_type_id>\d+)", DummyViewSet, basename="rel")
        rel_routes.register("addresses", views.AddressViewSet, basename="address", parents_query_lookups=rel_routes_pql)
        rel_routes.register("files", views.FileViewSet, basename="file", parents_query_lookups=rel_routes_pql)
        rel_routes.register(
            "form-responses",
            views.CustomFormResponseViewSet,
            basename="form-response",
            parents_query_lookups=rel_routes_pql,
        )
        rel_routes.register(
            "phone-numbers", views.PhoneNumberViewSet, basename="phone-number", parents_query_lookups=rel_routes_pql
        )
        rel_routes.register("texts", views.TextEntryViewSet, basename="text", parents_query_lookups=rel_routes_pql)
        rel_routes.register("remarks", views.RemarkViewSet, basename="remark", parents_query_lookups=rel_routes_pql)

        # /educations/
        # /educations/{parent_lookup_education_id}/email_templates/
        # /educations/{parent_lookup_education_id}/places/
        # /educations/{parent_lookup_education_id}/places/{parent_lookup_place_id}/contacts/
        # /educations/{parent_lookup_education_id}/projects/
        # /educations/{parent_lookup_education_id}/projects/{parent_lookup_project_id}/internships/
        # /educations/{parent_lookup_education_id}/projects/{parent_lookup_project_id}/places/
        # /educations/{parent_lookup_education_id}/projects/{parent_lookup_project_id}/questionings/
        # /educations/{parent_lookup_education_id}/projects/{parent_lookup_project_id}/students/
        # /educations/{parent_lookup_education_id}/projects/{parent_lookup_project_id}/supervisors/

        education_routes = self.register("educations", views.EducationViewSet, basename="education")

        education_routes.register(
            "email_templates",
            views.EducationEmailTemplateViewSet,
            basename="education-email-template",
            parents_query_lookups=["education_id"],
        )

        education_place_routes = education_routes.register(
            "places", views.PlaceViewSet, basename="education-place", parents_query_lookups=["education_id"]
        )
        education_place_routes.register(
            "contacts",
            views.ContactViewSet,
            basename="education-place-contact",
            parents_query_lookups=["education_id", "place_id"],
        )

        project_routes = education_routes.register(
            "projects", views.ProjectViewSet, basename="project", parents_query_lookups=["education_id"]
        )
        project_routes.register(
            "emails",
            views.ProjectEmailViewSet,
            basename="project-email",
            parents_query_lookups=["education_id", "project_id"],
        )
        project_routes.register(
            "email-plans",
            views.ProjectEmailPlanViewSet,
            basename="project-email-plan",
            parents_query_lookups=["education_id", "project_id"],
        )
        project_routes.register(
            "places",
            views.ProjectPlaceViewSet,
            basename="project-place",
            parents_query_lookups=["education_id", "project_id"],
        )
        project_routes.register(
            "questionings",
            views.QuestioningViewSet,
            basename="project-questioning",
            parents_query_lookups=["education_id", "project_id"],
        )
        project_routes.register(
            "students",
            views.StudentViewSet,
            basename="project-student",
            parents_query_lookups=["education_id", "project_id"],
        )
        project_routes.register(
            "supervisors",
            views.ProjectSupervisorViewSet,
            basename="project-supervisor",
            parents_query_lookups=["education_id", "project_id"],
        )

        # /educations/{...education_id}/projects/{...project_id}/internships/{parent_lookup_internship_id}/absences/
        # /educations/{...education_id}/projects/{...project_id}/internships/{parent_lookup_internship_id}/timesheets/

        internship_routes = project_routes.register(
            "internships",
            views.InternshipViewSet,
            basename="project-internship",
            parents_query_lookups=["education_id", "project_id"],
        )
        internship_routes.register(
            "absences",
            views.AbsenceViewSet,
            basename="project-internship-absence",
            parents_query_lookups=["education_id", "project_id", "internship_id"],
        )
        internship_routes.register(
            "certificates",
            views.CertificateViewSet,
            basename="project-internship-certificate",
            parents_query_lookups=["education_id", "project_id", "internship_id"],
        )
        internship_routes.register(
            "evaluations",
            views.EvaluationViewSet,
            basename="project-internship-evaluation",
            parents_query_lookups=["education_id", "project_id", "internship_id"],
        )
        internship_routes.register(
            "timesheets",
            views.TimesheetViewSet,
            basename="project-internship-timesheet",
            parents_query_lookups=["education_id", "project_id", "internship_id"],
        )

        # /user/
        # /user/contact/places/
        # /user/mentor/evaluations/
        # /user/mentor/internships/
        # /user/student/internships/
        # /user/student/projects/
        # /user/student/signatures/

        self.register("user", views.AuthUserViewSet, basename="auth-user")
        self.register("user/contact/places", views.ContactPlaceViewSet, basename="contact-place")
        # self.register("user/student/internships", views.PlaceViewSet, basename="student-internship")
        self.register("user/student/projects", views.AuthStudentViewSet, basename="student-set")
        self.register("user/student/signatures", views.AuthStudentSignatureViewSet, basename="student-signature")
        self.register("user/student/internships", views.AuthStudentInternshipViewSet, basename="student-internship")
        self.register(
            "user/student/preplanned-internships",
            views.AuthStudentProposeInternshipPlaceViewSet,
            basename="student-preplanned-internship",
        )
