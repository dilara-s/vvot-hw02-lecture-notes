import json
from urllib.parse import urlencode

from cloud import api_request, iam_token, upload


STT = "https://stt.api.cloud.yandex.net/stt/v3"
OPERATIONS = "https://operation.api.cloud.yandex.net/operations"


def start_recognition(job_id, part, audio):
    token = iam_token()
    key = f"temp/{job_id}/audio-{part}.ogg"
    uri = upload(key, audio, "audio/ogg", token)
    payload = {
        "uri": uri,
        "recognitionModel": {
            "model": "general",
            "audioFormat": {
                "containerAudio": {"containerAudioType": "OGG_OPUS"}
            },
            "languageRestriction": {
                "restrictionType": "WHITELIST",
                "languageCode": ["auto"],
            },
            "audioProcessingType": "FULL_DATA",
        },
    }
    raw = api_request(f"{STT}/recognizeFileAsync", token, payload)
    return json.loads(raw)["id"]


def get_transcript(operation_id):
    token = iam_token()
    raw = api_request(f"{OPERATIONS}/{operation_id}", token)
    operation = json.loads(raw)
    if operation.get("error"):
        raise RuntimeError("SpeechKit не смог распознать аудио.")
    if not operation.get("done"):
        return None

    query = urlencode({"operation_id": operation_id})
    raw = api_request(f"{STT}/getRecognition?{query}", token)
    phrases = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if "error" in event:
            raise RuntimeError("Ошибка получения расшифровки.")
        final = event.get("result", {}).get("final", {})
        variants = final.get("alternatives", [])
        if variants:
            text = variants[0].get("text", "").strip()
            if text:
                phrases.append(text)

    return " ".join(phrases)
