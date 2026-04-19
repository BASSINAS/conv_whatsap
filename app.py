from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from streamlit_autorefresh import st_autorefresh

from storage import fetch_messages, init_db

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
_db_env = os.getenv("DB_PATH", "messages.db")
DB_PATH = str(Path(_db_env) if Path(_db_env).is_absolute() else (BASE_DIR / _db_env))

st.set_page_config(page_title="WhatsApp Live Inbox", page_icon="💬", layout="wide")
st.title("WhatsApp Business -> Streamlit (Live)")
st.caption("Les messages entrants apparaissent ici dès réception par le webhook.")

# Refresh every 2 seconds.
st_autorefresh(interval=2000, key="wa_live_refresh")

init_db(DB_PATH)

col1, col2 = st.columns([1, 3])
with col1:
    limit = st.number_input("Nombre de messages", min_value=10, max_value=1000, value=100, step=10)

rows = fetch_messages(limit=int(limit), db_path=DB_PATH)

if not rows:
    st.info("Aucun message reçu pour le moment.")
else:
    df = pd.DataFrame(rows)
    ordered_cols = [
        "id",
        "received_at",
        "profile_name",
        "wa_from",
        "wa_to",
        "message_type",
        "message_body",
        "wa_message_id",
    ]
    df = df[[c for c in ordered_cols if c in df.columns]]

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Dernier message")
    latest = rows[0]
    sender = latest.get("profile_name") or latest.get("wa_from") or "Inconnu"
    st.markdown(f"**Expéditeur:** {sender}")
    st.markdown(f"**Texte:** {latest.get('message_body') or '(message non texte)'}")
    st.markdown(f"**Reçu à:** {latest.get('received_at')}")
