from urllib.parse import quote

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from django.conf import settings

URL_TTL = 300  # seconds


def _client():
    return boto3.client(
        "s3",
        region_name=settings.AWS_S3_REGION,
        config=Config(signature_version="s3v4"),
    )


def presigned_upload(key, content_type):
    return _client().generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.AWS_S3_BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=URL_TTL,
    )


def presigned_download(key, filename):
    disposition = f"attachment; filename*=UTF-8''{quote(filename)}"
    return _client().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.AWS_S3_BUCKET,
            "Key": key,
            "ResponseContentDisposition": disposition,
        },
        ExpiresIn=URL_TTL,
    )


def object_size(key):
    try:
        head = _client().head_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
    except ClientError as error:
        if error.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
            return None
        raise
    return head["ContentLength"]


def delete_object(key):
    _client().delete_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
