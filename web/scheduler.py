import os

import boto3

from services import enqueue, get_pool


def handler(event, context):
    table = os.environ["YDB_TABLE"]
    result = get_pool().execute_with_retries(f"""
        SELECT id, status FROM `{table}`
        WHERE locked_until IS NULL OR locked_until < CurrentUtcTimestamp();
    """)

    finished = set()
    sent = 0
    failed = 0

    for job in result[0].rows:
        if job["status"] in ("completed", "error"):
            finished.add(job["id"])
        else:
            try:
                enqueue(job["id"])
                sent += 1
            except Exception:
                failed += 1

    removed = 0

    if finished:
        storage = boto3.client(
            "s3",
            endpoint_url="https://storage.yandexcloud.net",
            region_name="ru-central1",
            aws_access_key_id=os.environ["APP_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["APP_SECRET_ACCESS_KEY"],
        )

        bucket = os.environ["BUCKET_NAME"]
        pages = storage.get_paginator("list_objects_v2")

        for page in pages.paginate(Bucket=bucket, Prefix="temp/"):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key.startswith("temp/") and key.split("/")[1] in finished:
                    storage.delete_object(Bucket=bucket, Key=key)
                    removed += 1

    if failed:
        raise RuntimeError(f"Не отправлено задач: {failed}")

    return {"sent": sent, "removed": removed}
