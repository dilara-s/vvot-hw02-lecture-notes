import os

from audio import extract_audio
from cloud import api_request, iam_token, upload
from disk import VideoError
from document import make_pdf
from notes import LIMIT, generate, make_notes
from speech import get_transcript, start_recognition


def advance(job):
    job_id = job["id"]
    step, *args = job["stage"].split(":")
    prefix = f"temp/{job_id}"

    if step in ("validate", "audio"):
        part = int(args[0]) if args else 0
        audio, total = extract_audio(job["video_url"], part)
        op = start_recognition(job_id, part, audio)
        return {
            "status": "processing",
            "stage": f"wait:{part}:{total}",
            "operation_id": op,
        }

    if step == "wait":
        part, total = map(int, args)
        text = get_transcript(job["operation_id"])
        if text is None:
            return None

        text = text.strip()
        if total > 1 and text:
            text = generate(text, partial=True) if len(text) <= LIMIT else make_notes(text)

        upload(f"{prefix}/part-{part}.txt", text.encode(), "text/plain", iam_token())
        next_step = f"audio:{part + 1}" if part + 1 < total else f"pdf:{total}"
        return {"stage": next_step, "operation_id": None}

    if step == "pdf":
        bucket = os.environ["BUCKET_NAME"]
        base = f"https://storage.yandexcloud.net/{bucket}/{prefix}"
        token = iam_token()
        parts = [
            api_request(f"{base}/part-{i}.txt", token).decode("utf-8")
            for i in range(int(args[0]))
        ]
        text = "\n\n".join(parts).strip()
        if not text:
            raise VideoError("В лекции не удалось распознать речь.")

        pdf = make_pdf(job["title"], make_notes(text))
        key = f"notes/{job_id}.pdf"
        upload(key, pdf, "application/pdf", iam_token())
        return {"status": "completed", "stage": "done", "pdf_key": key}

    raise ValueError("Неизвестный этап обработки задачи.")
