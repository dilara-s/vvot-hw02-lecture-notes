import os
from functools import lru_cache
from urllib.error import HTTPError
from urllib.parse import urlsplit

import ydb
import ydb.iam

from disk import VideoError
from pipeline import advance


@lru_cache(maxsize=1)
def pool():
    driver = ydb.Driver(
        endpoint=os.environ["YDB_ENDPOINT"],
        database=os.environ["YDB_DATABASE"],
        credentials=ydb.iam.MetadataUrlCredentials(),
    )
    driver.wait(timeout=10, fail_fast=True)
    return ydb.QuerySessionPool(driver)


def claim(job_id):
    table = os.environ["YDB_TABLE"]
    result = pool().execute_with_retries(f"""
        DECLARE $id AS Utf8;
        UPDATE `{table}`
        SET status = "processing"u,
            attempts = COALESCE(attempts, 0u) + 1u,
            updated_at = CurrentUtcTimestamp(),
            locked_until = CurrentUtcTimestamp() + Interval("PT12M")
        WHERE id = $id AND status IN ("queued"u, "processing"u)
          AND (locked_until IS NULL OR locked_until < CurrentUtcTimestamp())
        RETURNING id, title, video_url, stage, attempts, operation_id;
    """, {"$id": job_id})
    rows = result[0].rows
    return dict(rows[0]) if rows else None


def save(job, changes, retry=False):
    table = os.environ["YDB_TABLE"]
    pool().execute_with_retries(f"""
        DECLARE $id AS Utf8;
        DECLARE $old AS Utf8;
        DECLARE $attempt AS Uint32;
        DECLARE $status AS Utf8;
        DECLARE $stage AS Utf8;
        DECLARE $op AS Utf8;
        DECLARE $pdf AS Utf8;
        DECLARE $error AS Utf8;
        DECLARE $count AS Uint32;

        UPDATE `{table}`
        SET status = $status, stage = $stage, operation_id = $op,
            pdf_key = $pdf, error_message = $error, attempts = $count,
            locked_until = NULL, updated_at = CurrentUtcTimestamp()
        WHERE id = $id AND stage = $old AND attempts = $attempt
          AND status = "processing"u AND locked_until > CurrentUtcTimestamp();
    """, {
        "$id": job["id"],
        "$old": job["stage"],
        "$attempt": (job["attempts"], ydb.PrimitiveType.Uint32),
        "$status": changes.get("status", "processing"),
        "$stage": changes.get("stage", job["stage"]),
        "$op": changes.get("operation_id", job.get("operation_id")) or "",
        "$pdf": changes.get("pdf_key", ""),
        "$error": changes.get("error_message", ""),
        "$count": (job["attempts"] if retry else 0, ydb.PrimitiveType.Uint32),
    })


def process(job_id):
    job = claim(job_id)
    if not job:
        return

    error = "Не удалось выполнить этап обработки за три попытки."
    if job["attempts"] <= 3:
        try:
            changes = advance(job)
        except VideoError as exc:
            error = str(exc)
        except Exception as exc:
            detail = type(exc).__name__
            if isinstance(exc, HTTPError):
                host = urlsplit(exc.geturl()).hostname
                detail = f"HTTP {exc.code} host={host}"
            print("Ошибка этапа", job["stage"], detail, "job=", job_id, flush=True)
            if job["attempts"] < 3:
                save(job, {}, retry=True)
                return
        else:
            save(job, changes or {})
            return

    save(job, {"status": "error", "stage": "failed", "error_message": error})
