import json
import logging
import os

import requests

LOG = logging.getLogger()
LOG.setLevel(logging.INFO)

TARGET_URL = os.environ.get("TARGET_URL", "https://httpbin.org")


def lambda_handler(event, context):
    path = event.get("path", "/")
    method = event.get("httpMethod", "GET")
    headers = event.get("headers") or {}
    body = event.get("body")

    LOG.info(f"Proxy {method} {path}")

    # The bearer token is injected by the Lambda Authorizer via requestContext
    token = event.get("requestContext", {}).get("authorizer", {}).get("access_token")
    if token is None:
        return {"statusCode": 401, "body": json.dumps({"error": "Unauthorized"})}

    # Forward the request to the upstream with Authorization header
    forward_headers = _forward_headers(headers)
    forward_headers["Authorization"] = token

    target = f"{TARGET_URL}{path}"
    response = requests.request(method=method, url=target, headers=forward_headers, data=body)

    LOG.info(f"Upstream response: {response.status_code}")
    return {
        "statusCode": response.status_code,
        "headers": {"Content-Type": response.headers.get("Content-Type", "application/json")},
        "body": response.text,
    }


def _forward_headers(headers: dict) -> dict:
    # Strip hop-by-hop and gateway-specific headers before forwarding
    skip = {"host", "x-api-key", "x-forwarded-for", "x-forwarded-port", "x-forwarded-proto"}
    return {k: v for k, v in headers.items() if k.lower() not in skip}