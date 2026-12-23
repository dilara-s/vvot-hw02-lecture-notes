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
from uuid import uuid4

token = os.environ.pop("YC_TOKEN")
api = "https://container-registry.api.cloud.yandex.net/container-registry/v1/images"


def push():
    image = os.environ["IMAGE_URL"]

    context = json.loads(
        sp.check_output(["docker", "context", "inspect"])
    )[0]

    host = context["Endpoints"]["docker"]["Host"]
    auth = base64.b64encode(f"iam:{token}".encode()).decode()

    with tempfile.TemporaryDirectory() as tmp:
        docker_dir = Path(os.environ.get("DOCKER_CONFIG", Path.home() / ".docker"))
        config = {
            "auths": {"cr.yandex": {"auth": auth}},
            "cliPluginsExtraDirs": [str(docker_dir / "cli-plugins")],
        }
        Path(tmp, "config.json").write_text(json.dumps(config))

        # A previous deployment may have deleted the source registry of cached layers.
        # Push directly from a fresh BuildKit instance, bypassing the local image store.
        buildx = ["docker", "--config", tmp, "--host", host, "buildx"]
        builder = f"hw02-{uuid4().hex[:12]}"
        sp.run([
            *buildx, "create", "--name", builder, "--driver", "docker-container"
        ], check=True)
        try:
            sp.run([
                *buildx, "build", "--builder", builder,
                "--platform", "linux/amd64",
                "--provenance=false", "--sbom=false",
                "--output", "type=registry,oci-mediatypes=false",
                "-t", image, "../worker"
            ], check=True)
        finally:
            sp.run([*buildx, "rm", "--force", builder], check=False)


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
