import hashlib
import os

import boto3
import psycopg
from psycopg.rows import dict_row

BUCKET = os.getenv("S3_BUCKET", "lab-assets")


def connect(role):
    password = os.environ[{"lab_app": "APP_DB_PASSWORD", "lab_auth": "AUTH_DB_PASSWORD",
                           "postgres": "DB_OWNER_PASSWORD"}[role]]
    return psycopg.connect(host=os.getenv("DB_HOST", "db"), dbname="postgres", user=role, password=password,
                           row_factory=dict_row)


def storage():
    if os.getenv("S3_BUCKET"):
        return boto3.client("s3")
    return boto3.client("s3", endpoint_url="http://minio:9000",
                        aws_access_key_id="lab-storage",
                        aws_secret_access_key=os.environ["OBJECT_PASSWORD"],
                        region_name="us-east-1")


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()
