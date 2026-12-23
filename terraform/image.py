import base64
import json
import os
import re
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen

token = os.environ.pop("YC_TOKEN")
api = "https://container-registry.api.cloud.yandex.net/container-registry/v1/images"


def push():
    image = os.environ["IMAGE_URL"]

    sp.run([
        "docker", "build",
        "--platform", "linux/amd64",
        "--provenance=false",
        "--sbom=false",
        "-t", image, "../worker"
    ], check=True)

    context = json.loads(
        sp.check_output(["docker", "context", "inspect"])
    )[0]

    host = context["Endpoints"]["docker"]["Host"]
    auth = base64.b64encode(f"iam:{token}".encode()).decode()

    with tempfile.TemporaryDirectory() as tmp:
        config = {"auths": {"cr.yandex": {"auth": auth}}}
        Path(tmp, "config.json").write_text(json.dumps(config))

        sp.run([
            "docker", "--config", tmp,
            "--host", host,
            "push", "--platform", "linux/amd64", image
        ], check=True)


def request(url, method="GET"):
    req = Request(
        url, method=method,
        headers={"Authorization": f"Bearer {token}"}
    )

    with urlopen(req, timeout=30) as response:
        return json.load(response)


def clean():
    registry = os.environ["REGISTRY_ID"]
    result = request(f"{api}?registryId={registry}&pageSize=100")

    if result.get("nextPageToken"):
        raise RuntimeError("В реестре больше 100 образов")

    for image in result.get("images", []):
        tags = image.get("tags") or []

        if image["name"] != f"{registry}/worker" or not tags:
            continue

        if not all(re.fullmatch(r"hw02-[0-9a-f]{16}", t) for t in tags):
            continue

        op = request(f"{api}/{image['id']}", "DELETE")

        for _ in range(60):
            if op.get("done"):
                break
            time.sleep(2)
            op = request(
                f"https://operation.api.cloud.yandex.net/operations/{op['id']}"
            )

        if not op.get("done") or op.get("error"):
            raise RuntimeError(f"Не удалось удалить образ {image['id']}")


if __name__ == "__main__":
    {"push": push, "clean": clean}[sys.argv[1]]()
