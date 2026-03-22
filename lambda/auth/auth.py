import json
import logging
import os

LOG = logging.getLogger()
LOG.setLevel(logging.INFO)


def lambda_handler(event, context):
    LOG.info(f"Auth request: {json.dumps(event)}")

    # TOKEN authorizer: API Gateway passes the header value as authorizationToken
    api_key = event.get("authorizationToken", "")
    method_arn = event.get("methodArn", "")

    if not api_key:
        return _generate_policy(None, "Deny", method_arn)

    # Look up identity for the API key
    identity = _lookup_identity(api_key)
    if not identity:
        return _generate_policy(None, "Deny", method_arn)

    LOG.info(f"Auth success for user: {identity['user']}")
    policy = _generate_policy(identity["user"], "Allow", method_arn)
    # Pass the bearer token to the downstream Lambda via authorizer context
    policy["context"] = {"access_token": f"Bearer stub-token-for-{identity['user']}"}
    return policy


def _lookup_identity(api_key: str) -> dict | None:
    # Stub: accept any key starting with "valid-"
    if api_key.startswith("valid-"):
        return {"user": api_key.removeprefix("valid-")}
    return None


def _generate_policy(principal_id, effect, method_arn):
    """Build an API Gateway authorizer policy document."""
    arn_parts = method_arn.split(":")
    api_parts = arn_parts[5].split("/") if len(arn_parts) > 5 else []

    resource_arn = (
        f"arn:aws:execute-api:{arn_parts[3] if len(arn_parts) > 3 else '*'}"
        f":{arn_parts[4] if len(arn_parts) > 4 else '*'}"
        f":{api_parts[0] if api_parts else '*'}"
        f"/{api_parts[1] if len(api_parts) > 1 else '*'}"
        f"/*/*"
    )

    return {
        "principalId": principal_id or "unknown",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Action": "execute-api:Invoke",
                    "Effect": effect,
                    "Resource": resource_arn,
                }
            ],
        },
    }