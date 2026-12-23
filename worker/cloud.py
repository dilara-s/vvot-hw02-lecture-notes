import json
import os
from urllib.parse import quote
from urllib.request import Request, urlopen


def iam_token():
    url = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"
    request = Request(url, headers={"Metadata-Flavor": "Google"})
    with urlopen(request, timeout=5) as response:
        return json.load(response)["access_token"]


def upload(key, data, content_type, token):
    bucket = os.environ["BUCKET_NAME"]
    url = f"https://storage.yandexcloud.net/{bucket}/{quote(key)}"
    request = Request(url, data=data, method="PUT", headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": content_type,
    })
    with urlopen(request, timeout=45):
        return url


def api_request(url, token, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(url, data=body, headers={
        "Authorization": f"Bearer {token}",
        "x-folder-id": os.environ["FOLDER_ID"],
        "Content-Type": "application/json",
    })
    with urlopen(request, timeout=45) as response:
        return response.read()
