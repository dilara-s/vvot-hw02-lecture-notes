from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, quote
from uuid import uuid4

PAGE = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
MSK = timezone(timedelta(hours=3))
STATUSES = {
    "queued": "В очереди",
    "processing": "В обработке",
    "completed": "Успешно завершено",
    "error": "Ошибка",
}


def submit(body, save_job, enqueue, list_jobs):
    fields = parse_qs(body, keep_blank_values=True)
    title = fields.get("title", [""])[0].strip()
    url = fields.get("video_url", [""])[0].strip()

    if not title or not url:
        page = render_page(list_jobs(), {"title": title, "video_url": url})
        return 400, {"Content-Type": "text/html; charset=utf-8"}, page

    now = datetime.now(timezone.utc)
    job = {
        "id": str(uuid4()),
        "title": title,
        "video_url": url,
        "created_at": now,
        "updated_at": now,
        "status": "queued",
        "stage": "validate",
        "attempts": 0,
    }
    save_job(job)
    enqueue(job["id"])
    return 303, {"Location": "/jobs"}, ""


def render_job(job):
    status = job["status"]
    label = STATUSES[status]
    created = job["created_at"].astimezone(MSK).strftime("%d.%m.%Y %H:%M")
    result = ""

    if status == "completed" and job.get("pdf_key"):
        job_id = quote(job["id"], safe="")
        result = f'<a href="/download/{job_id}">Скачать PDF</a>'
    elif status == "error":
        message = job.get("error_message") or "Не удалось создать конспект."
        result = f'<p class="error-message">{escape(message)}</p>'

    return f"""
    <article class="task">
      <h3>{escape(job["title"])}</h3>
      <span class="status {status}">{label}</span>
      <p>Создано {created} МСК</p>
      <p>ID: {escape(job["id"])}</p>
      <p>Видео: {escape(job["video_url"])}</p>
      {result}
    </article>
    """


def render_page(jobs, form_values=None):
    page = PAGE
    if form_values is not None:
        for name in ("title", "video_url"):
            value = form_values[name]
            marker = f'name="{name}"'
            attrs = f'value="{escape(value)}"' if value else 'aria-invalid="true"'
            page = page.replace(marker, f"{marker} {attrs}", 1)

    ordered = sorted(jobs, key=lambda job: job["created_at"], reverse=True)
    if not ordered:
        return page

    before, rest = page.split("<!-- JOBS -->", 1)
    after = rest.split("<!-- END_JOBS -->", 1)[1]
    return before + "".join(render_job(job) for job in ordered) + after
