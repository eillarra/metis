import os
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from metis.services.s3 import S3Storage, delete_s3_object, get_s3_presigned_url, get_s3_response


@pytest.fixture(autouse=True)
def aws_credentials():
    """Set AWS credentials for testing."""
    os.environ["S3_ENDPOINT_URL"] = "http://s3.amazonaws.com"
    os.environ["S3_BUCKET_NAME"] = "test-bucket"
    os.environ["S3_ACCESS_KEY"] = "test-access-key"
    os.environ["S3_SECRET_KEY"] = "test-secret-key"


@pytest.fixture
def s3_client(aws_credentials):
    """Create a mocked S3 client with test bucket and file."""
    with mock_aws():
        s3 = boto3.client("s3")
        s3.create_bucket(Bucket="test-bucket")
        s3.put_object(Bucket="test-bucket", Key="test-file.txt", Body="test content")
        yield s3


@pytest.fixture
def s3_storage(aws_credentials):
    """Create an S3Storage instance for testing."""
    return S3Storage(
        access_key=os.environ["S3_ACCESS_KEY"],
        secret_key=os.environ["S3_SECRET_KEY"],
        bucket_name=os.environ["S3_BUCKET_NAME"],
        endpoint_url=os.environ["S3_ENDPOINT_URL"],
    )


@pytest.mark.skip(reason="This test requires a real S3 bucket.")
def test_delete_s3_object(s3_client):
    """Test that an object is deleted from S3."""
    delete_s3_object("test-file.txt")

    with pytest.raises(s3_client.exceptions.NoSuchKey):
        s3_client.get_object(Bucket="test-bucket", Key="test-file.txt")


def test_get_s3_presigned_url():
    """Test that a presigned URL is generated."""
    url = get_s3_presigned_url("test-file.txt", expires_in=60)

    assert "test-bucket" in url
    assert "test-file.txt" in url


@patch("requests.get")
def test_get_s3_response(mock_get):
    """Test that a response is received from S3."""
    mock_response = mock_get.return_value
    mock_response.raise_for_status.return_value = None

    response = get_s3_response("test-file.txt")

    assert response is mock_response
    mock_get.assert_called_once()
    url_called = mock_get.call_args[1]["url"]
    assert "test-bucket" in url_called
    assert "test-file.txt" in url_called


def test_s3_storage_url(s3_storage):
    """Test that S3Storage url method correctly replaces the bucket URL with /media/."""
    test_file = "example.jpg"
    url = s3_storage.url(test_file)

    assert url.startswith("/media/")
    assert test_file in url
    assert "http://s3.amazonaws.com/test-bucket" not in url


def test_s3_storage_url_with_parameters(s3_storage):
    """Test that S3Storage url method works with additional parameters."""
    test_file = "example.jpg"
    parameters = {"ResponseContentDisposition": "attachment"}

    url = s3_storage.url(test_file, parameters=parameters)

    assert url.startswith("/media/")
    assert test_file in url
    assert "response-content-disposition=attachment" in url
    assert "http://s3.amazonaws.com/test-bucket" not in url
