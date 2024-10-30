import os
from http import HTTPStatus as status
from pathlib import Path
from unittest import mock

import pytest


@mock.patch.dict(os.environ, {"POWER_AUTOMATE_HEADER": "automate"})
@pytest.mark.django_db
@pytest.mark.parametrize(
    "x_header,email_body,response_status,email_found",
    [
        ("nautomate", "No address in content", status.BAD_REQUEST, "(none)"),
        ("automate", "No address in content", status.OK, "(none)"),
        ("automate", "__file__", status.OK, "asterix@comic.com"),
    ],
)
def test_process_bouncing_emails(api_client, x_header, email_body, response_status, email_found):  # noqa: D103
    if email_body == "__file__":
        parent_dir = Path(__file__).resolve().parent

        with open(parent_dir / "automate_data" / "microsoft_undeliverable.txt", encoding="utf-8") as f:
            email_body = f.read()

    response = api_client.post(
        "/api/automate/emails/bouncing/",
        headers={"x-powerautomate": x_header},
        content_type="text/plain",
        data=email_body,
    )

    assert response.status_code == response_status

    if response_status == status.OK:
        assert email_found in response.data
