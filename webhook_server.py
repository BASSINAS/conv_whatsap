from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request

from storage import insert_inbound_message

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "").strip()
_db_env = os.getenv("DB_PATH", "messages.db")
DB_PATH = str(Path(_db_env) if Path(_db_env).is_absolute() else (BASE_DIR / _db_env))


def extract_messages_from_webhook(body: dict[str, Any]) -> list[dict[str, Any]]:
    extracted: list[dict[str, Any]] = []

    entries = body.get("entry", [])
    for entry in entries:
        for change in entry.get("changes", []):
            value = change.get("value", {})
            metadata = value.get("metadata", {})
            wa_to = metadata.get("display_phone_number")

            contact_name_by_wa_id: dict[str, str] = {}
            for contact in value.get("contacts", []):
                wa_id = contact.get("wa_id")
                name = contact.get("profile", {}).get("name")
                if wa_id and name:
                    contact_name_by_wa_id[wa_id] = name

            for message in value.get("messages", []):
                msg_type = message.get("type", "unknown")
                text = ""

                if msg_type == "text":
                    text = message.get("text", {}).get("body", "")
                elif msg_type == "button":
                    text = message.get("button", {}).get("text", "")
                elif msg_type == "interactive":
                    interactive = message.get("interactive", {})
                    text = (
                        interactive.get("button_reply", {}).get("title")
                        or interactive.get("list_reply", {}).get("title")
                        or ""
                    )

                wa_from = message.get("from")
                extracted.append(
                    {
                        "wa_message_id": message.get("id"),
                        "wa_from": wa_from,
                        "wa_to": wa_to,
                        "profile_name": contact_name_by_wa_id.get(wa_from),
                        "message_type": msg_type,
                        "message_body": text,
                        "raw_json": json.dumps(message, ensure_ascii=True),
                    }
                )

    return extracted


def is_valid_verify_request(mode: str | None, token: str | None, challenge: str | None) -> bool:
    if not VERIFY_TOKEN:
        return False
    return mode == "subscribe" and (token or "").strip() == VERIFY_TOKEN and bool(challenge)


@app.get("/webhook")
@app.get("/webhook/")
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if is_valid_verify_request(mode, token, challenge):
        return Response(challenge, status=200, mimetype="text/plain")

    return "Invalid verification token", 403


@app.post("/webhook")
@app.post("/webhook/")
def receive_webhook():
    body = request.get_json(silent=True) or {}

    # Meta expects a fast 200 response from webhook.
    try:
        for msg in extract_messages_from_webhook(body):
            insert_inbound_message(msg, db_path=DB_PATH)
    except Exception as exc:  # pragma: no cover
        return jsonify({"status": "error", "detail": str(exc)}), 500

    return jsonify({"status": "ok"}), 200


@app.get("/health")
def health():
    return jsonify({"status": "up"}), 200


if __name__ == "__main__":
    port = int(os.getenv("WEBHOOK_PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=True)
