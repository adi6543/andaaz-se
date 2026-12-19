"""Run with --setup to enter fresh workshop credentials in a local terminal."""
import argparse
import os
import re
import sys
import warnings
from getpass import GetPassWarning, getpass
from pathlib import Path
from tempfile import TemporaryDirectory

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import dotenv_values, set_key, unset_key

ENV = Path(__file__).resolve().parents[1] / ".env"
FIELDS = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN")
BEARER = "AWS_BEARER_TOKEN_BEDROCK"


def setup():
    if not sys.stdin.isatty():
        raise SystemExit("Use an interactive PowerShell terminal.")
    values = {}
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        for name in FIELDS:
            value = getpass(f"{name} (hidden, paste once and press Enter): ").strip()
            if name == "AWS_ACCESS_KEY_ID" and not re.fullmatch(r"ASIA[A-Z0-9]{16}", value):
                raise SystemExit("Expected one 20-character workshop access key ID. No changes saved.")
            if not value or any(c.isspace() or not c.isprintable() or c in "\x22\x27" for c in value) or value.startswith("AWS_"):
                raise SystemExit("Enter only the value without quotes. No changes saved.")
            values[name] = value

    with TemporaryDirectory(dir=ENV.parent) as folder:
        draft = Path(folder) / ".env"
        draft.write_bytes(ENV.read_bytes() if ENV.exists() else b"")
        if BEARER in dotenv_values(draft):
            unset_key(draft, BEARER)
        for name, value in values.items():
            set_key(draft, name, value)
        saved = dotenv_values(draft)
        if BEARER in saved or any(saved.get(k) != v for k, v in values.items()):
            raise SystemExit("Could not verify .env. No changes saved.")
        draft.replace(ENV)
    print("Workshop credentials saved in the project .env.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", action="store_true")
    if parser.parse_args().setup:
        setup()

    env = dotenv_values(ENV)
    if not all(env.get(name) for name in FIELDS):
        raise SystemExit("Missing workshop credentials. Run again with --setup.")
    os.environ.pop(BEARER, None)
    client = boto3.client(
        "bedrock-runtime",
        region_name=env.get("AWS_REGION") or "us-east-1",
        aws_access_key_id=env[FIELDS[0]],
        aws_secret_access_key=env[FIELDS[1]],
        aws_session_token=env[FIELDS[2]],
        config=Config(signature_version="v4"),
    )
    try:
        client.converse(
            modelId=env.get("BEDROCK_MODEL_ID") or "openai.gpt-oss-safeguard-20b",
            messages=[{"role": "user", "content": [{"text": "Reply with OK."}]}],
            inferenceConfig={"maxTokens": 100},
        )
    except ClientError as exc:
        error = exc.response["Error"]
        print("AWS error code:", error["Code"])
        if error["Code"] == "AccessDeniedException":
            message = error.get("Message", "")
            for phrase in ("bedrock:InvokeModel", "service control policy", "no identity-based policy"):
                if phrase in message:
                    print("AWS mentioned", phrase)
        return 1
    except BotoCoreError as exc:
        print("SDK error:", type(exc).__name__)
        return 1
    print("Bedrock connected successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
