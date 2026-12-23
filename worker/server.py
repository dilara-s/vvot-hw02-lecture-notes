import json

from tasks import process


def app(environ, start_response):
    if environ["REQUEST_METHOD"] == "GET":
        start_response("200 OK", [("Content-Type", "text/plain")])
        return [b"OK"]

    event = json.load(environ["wsgi.input"])

    for message in event["messages"]:
        body = json.loads(message["details"]["message"]["body"])
        process(body["job_id"])

    start_response("200 OK", [("Content-Type", "application/json")])
    return [b'{"ok":true}']
