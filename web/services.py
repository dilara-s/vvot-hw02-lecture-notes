import json
import os
from datetime import datetime, timezone
from functools import lru_cache

import boto3
import ydb
import ydb.iam


@lru_cache(maxsize=1)
def get_pool():
    driver = ydb.Driver(
        endpoint=os.environ["YDB_ENDPOINT"],
        database=os.environ["YDB_DATABASE"],
        credentials=ydb.iam.MetadataUrlCredentials(),
    )
    driver.wait(timeout=10, fail_fast=True)
    return ydb.QuerySessionPool(driver)


def save_job(job):
    table = os.environ["YDB_TABLE"]
    query = f"""
        DECLARE $id AS Utf8;
        DECLARE $title AS Utf8;
        DECLARE $url AS Utf8;
        DECLARE $status AS Utf8;
        DECLARE $stage AS Utf8;
        DECLARE $attempts AS Uint32;

        INSERT INTO `{table}`
            (id, title, video_url, created_at, updated_at, status, stage, attempts)
        VALUES
            ($id, $title, $url, CurrentUtcTimestamp(), CurrentUtcTimestamp(),
             $status, $stage, $attempts);
    """
    get_pool().execute_with_retries(query, {
        "$id": job["id"],
        "$title": job["title"],
        "$url": job["video_url"],
        "$status": job["status"],
        "$stage": job["stage"],
        "$attempts": (job["attempts"], ydb.PrimitiveType.Uint32),
    })


def list_jobs():
    table = os.environ["YDB_TABLE"]
    query = f"""
        SELECT id, title, video_url, created_at, status, pdf_key, error_message
        FROM `{table}`
        ORDER BY created_at DESC;
    """
    result = get_pool().execute_with_retries(query)
    jobs = []
    for row in result[0].rows:
        job = dict(row)
        created = job["created_at"]
        if isinstance(created, int):
            created = datetime.fromtimestamp(created / 1_000_000, timezone.utc)
        elif created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        job["created_at"] = created
        jobs.append(job)
    return jobs


@lru_cache(maxsize=1)
def get_queue():
    return boto3.client(
        "sqs",
        endpoint_url="https://message-queue.api.cloud.yandex.net",
        region_name="ru-central1",
        aws_access_key_id=os.environ["APP_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["APP_SECRET_ACCESS_KEY"],
    )


def enqueue(job_id):
    get_queue().send_message(
        QueueUrl=os.environ["QUEUE_URL"],
        MessageBody=json.dumps({"job_id": job_id}),
    )
