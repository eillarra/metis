from unittest.mock import Mock

import pytest
from django.http import HttpRequest
from django.template import Template
from django.template.backends.django import Template as BackendTemplate
from weasyprint import CSS

from metis.services.file_generator.pdf import PdfDocument, PdfResponse


@pytest.fixture
def django_request():  # noqa: D103
    request = HttpRequest()
    request.build_absolute_uri = Mock(return_value="http://testserver")
    return request


@pytest.fixture
def template():  # noqa: D103
    return BackendTemplate(Template("<html><body><h1>{{ title }}</h1></body></html>"), backend=Mock())


@pytest.fixture
def context():  # noqa: D103
    return {"title": "Test PDF"}


@pytest.fixture
def pdf_document(django_request, template, context):  # noqa: D103
    return PdfDocument(django_request, template, context)


def test_pdf_response_initialization():  # noqa: D103
    response = PdfResponse()
    assert response["Content-Type"] == "application/pdf"


def test_pdf_document_initialization(pdf_document):  # noqa: D103
    assert isinstance(pdf_document, PdfDocument)
    assert pdf_document.context["title"] == "Test PDF"


def test_pdf_document_load_default_styles(pdf_document):  # noqa: D103
    pdf_document.load_default_styles()
    assert len(pdf_document.stylesheets) > 0


def test_pdf_document_set_extra_styles(pdf_document):  # noqa: D103
    extra_styles = [CSS(string="body { font-size: 10px; }")]
    pdf_document.set_extra_styles(extra_styles)
    assert extra_styles[0] in pdf_document.stylesheets


def test_pdf_document_response(pdf_document):  # noqa: D103
    response = pdf_document.response
    assert isinstance(response, PdfResponse)
    assert response.content.startswith(b"%PDF")
