import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen


API = "https://cloud-api.yandex.net/v1/disk/public/resources"
HOSTS = {
    "disk.yandex.ru", "disk.yandex.com", "disk.yandex.by",
    "disk.yandex.kz", "disk.yandex.com.tr", "disk.360.yandex.ru",
    "yadi.sk", "disk.yandex.uz", "disk.yandex.eu",
}


class VideoError(ValueError):
    pass


def disk_request(link, path=""):
    query = urlencode({"public_key": link})
    try:
        with urlopen(f"{API}{path}?{query}", timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 400:
            raise VideoError("Некорректная ссылка на видео.") from exc
        if exc.code in (401, 403, 404, 410):
            raise VideoError("Файл по ссылке недоступен.") from exc
        raise RuntimeError("Ошибка запроса к Яндекс Диску.") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError("Не удалось получить ответ Яндекс Диска.") from exc


def get_video_url(link):
    link = link.strip()
    try:
        parsed = urlsplit(link)
    except ValueError as exc:
        raise VideoError("Некорректная ссылка на видео.") from exc

    if (parsed.scheme not in ("https", "http")
            or parsed.netloc.lower() not in HOSTS
            or not parsed.path.strip("/")):
        raise VideoError("Некорректная ссылка на видео.")

    info = disk_request(link)
    if info.get("type") != "file" or info.get("mime_type") != "video/mp4":
        raise VideoError("По ссылке должен быть видеофайл в формате MP4.")

    url = disk_request(link, "/download").get("href")
    if not url or not url.startswith("https://"):
        raise RuntimeError("Не удалось получить ссылку для скачивания.")
    return url
