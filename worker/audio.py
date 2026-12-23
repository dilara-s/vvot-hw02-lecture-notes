import json
import math
import subprocess

from disk import VideoError, get_video_url


PART_SECONDS = 15 * 60
INPUT_OPTIONS = [
    "-protocol_whitelist", "https,tls,tcp",
    "-rw_timeout", "20000000",
    "-tls_verify", "1",
    "-f", "mov",
]


def run_media(command, timeout):
    try:
        result = subprocess.run(
            command, capture_output=True, timeout=timeout, check=True
        )
        return result.stdout
    except FileNotFoundError:
        raise RuntimeError("В контейнере отсутствует FFmpeg или FFprobe.") from None
    except subprocess.TimeoutExpired:
        raise RuntimeError("Превышено время обработки видео.") from None
    except subprocess.CalledProcessError:
        raise RuntimeError("Не удалось прочитать или обработать видео.") from None


def count_parts(url):
    data = run_media([
        "ffprobe", "-v", "error",
        *INPUT_OPTIONS,
        "-select_streams", "a:0",
        "-show_entries", "stream=codec_type,duration:format=duration",
        "-of", "json", url,
    ], timeout=45)

    info = json.loads(data)
    if not info.get("streams"):
        raise VideoError("В видео отсутствует звуковая дорожка.")

    for source in (info["streams"][0], info.get("format", {})):
        try:
            duration = float(source["duration"])
        except (KeyError, ValueError, TypeError):
            continue
        if math.isfinite(duration) and duration > 0:
            return math.ceil(duration / PART_SECONDS)

    raise VideoError("Не удалось определить длительность лекции.")


def extract_audio(public_url, part=0):
    url = get_video_url(public_url)
    total = count_parts(url)
    if not 0 <= part < total:
        raise VideoError("Некорректный номер фрагмента.")

    audio = run_media([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror",
        *INPUT_OPTIONS,
        "-ss", str(part * PART_SECONDS),
        "-i", url,
        "-t", str(PART_SECONDS),
        "-map", "0:a:0", "-vn",
        "-ac", "1", "-ar", "16000",
        "-c:a", "libopus", "-b:a", "32k",
        "-f", "ogg", "pipe:1",
    ], timeout=420)

    if not audio.startswith(b"OggS") or b"OpusHead" not in audio[:128]:
        raise RuntimeError("Не удалось получить аудио в формате OggOpus.")

    return audio, total
