import base64
import os

import boto3
from botocore.config import Config

from app import render_page, submit
from services import enqueue, get_pool, list_jobs, save_job


def response(code, body="", headers=None):
    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "text/plain; charset=utf-8",
            "Cache-Control": "no-store",
            **(headers or {}),
        },
        "body": body,
        "isBase64Encoded": False,
    }


def download(job_id):
    table = os.environ["YDB_TABLE"]
    result = get_pool().execute_with_retries(
        f"""
        DECLARE $id AS Utf8;
        SELECT status, pdf_key FROM `{table}` WHERE id = $id;
        """,
        {"$id": job_id},
    )
    rows = result[0].rows
    if not rows:
        return response(404, "Задача не найдена.")

    job = rows[0]
    key = f"notes/{job_id}.pdf"
    if job["status"] != "completed" or job["pdf_key"] != key:
        return response(409, "Конспект пока недоступен.")

    storage = boto3.client(
        "s3",
        endpoint_url="https://storage.yandexcloud.net",
        region_name="ru-central1",
        aws_access_key_id=os.environ["APP_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["APP_SECRET_ACCESS_KEY"],
        config=Config(signature_version="s3v4"),
    )
    url = storage.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": os.environ["BUCKET_NAME"],
            "Key": key,
            "ResponseContentDisposition": 'attachment; filename="notes.pdf"',
        },
        ExpiresIn=600,
    )
    return response(302, headers={"Location": url})


def handler(event, context):
    method = event["httpMethod"]
    path = event["path"]

    if method == "GET" and path in ("/", "/jobs"):
        page = render_page(list_jobs())
        return response(200, page, {"Content-Type": "text/html; charset=utf-8"})

    if method == "POST" and path == "/jobs":
        body = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        code, headers, text = submit(body, save_job, enqueue, list_jobs)
        return response(code, text, headers)

    if method == "GET" and path.startswith("/download/"):
        job_id = (event.get("pathParameters") or {}).get("id")
        if job_id:
            return download(job_id)

    return response(404, "Страница не найдена.")
