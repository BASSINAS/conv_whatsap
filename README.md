# WhatsApp Business -> Streamlit (temps reel)

Ce projet affiche dans Streamlit les messages recus sur WhatsApp Business via un webhook Meta.

## Architecture

- `webhook_server.py`: recoit les events WhatsApp Business (`GET /webhook` pour verification, `POST /webhook` pour messages).
- `storage.py`: persistance SQLite.
- `app.py`: interface Streamlit avec rafraichissement automatique toutes les 2 secondes.

## Prerequis

- Python 3.10+
- Un compte Meta Developer avec WhatsApp Business API configure
- Un tunnel public pour exposer le webhook local (`ngrok`, `cloudflared`, etc.)

## Installation

```bash
python -m pip install -r requirements.txt
```

Si vous etes dans le dossier parent `C:\projects\whatsap conversation` (et pas dans `conv_whatsap`), utilisez:

```powershell
& "c:/projects/whatsap conversation/.venv/Scripts/python.exe" -m pip install -r "c:/projects/whatsap conversation/conv_whatsap/requirements.txt"
```

Important: `py install -r ...` est incorrect. La bonne syntaxe est `py -m pip install -r ...`.

Copiez `.env.example` en `.env` puis adaptez les valeurs:

```env
VERIFY_TOKEN=mon_token_secret
DB_PATH=messages.db
WEBHOOK_PORT=8000
```

## Lancer l'application

Terminal 1 (webhook):

```bash
python webhook_server.py
```

Terminal 2 (Streamlit):

```bash
streamlit run app.py
```

Depuis le dossier parent `C:\projects\whatsap conversation`, vous pouvez aussi lancer:

```powershell
& "c:/projects/whatsap conversation/.venv/Scripts/python.exe" "c:/projects/whatsap conversation/conv_whatsap/webhook_server.py"
& "c:/projects/whatsap conversation/.venv/Scripts/streamlit.exe" run "c:/projects/whatsap conversation/conv_whatsap/app.py"
```

## Configuration Meta (Webhook)

1. Exposez votre serveur local:

```bash
ngrok http 8000
```

2. Dans Meta Developer -> WhatsApp -> Configuration Webhook:
- Callback URL: `https://votre-url-publique/webhook`
- Verify token: la valeur `VERIFY_TOKEN` de votre `.env`

3. Abonnez l'app a l'evenement `messages`.

4. Envoyez un message vers votre numero WhatsApp Business: il sera sauvegarde en SQLite et visible dans Streamlit quasi instantanement.

## Remarques

- Ce projet se concentre sur la reception des messages.
- Pour la production, utilisez un vrai stockage (PostgreSQL), gerez les logs et ajoutez la securite/retry webhook.

## Depannage rapide

- Si Meta affiche une erreur de validation, verifiez que la Callback URL est bien de la forme `https://.../webhook` (pas `/webhook/webhook`).
- Si le tunnel est hors ligne (ex: erreur tunnel unavailable), relancez le tunnel et remplacez l'URL dans Meta.
- Si l'app Meta est non publiee, seuls les webhooks de test du dashboard peuvent etre recus (pas de trafic de production).
- Test manuel de verification webhook:

```text
https://VOTRE-URL-PUBLIQUE/webhook?hub.mode=subscribe&hub.verify_token=VOTRE_TOKEN&hub.challenge=12345
```

La reponse doit etre exactement `12345`.

