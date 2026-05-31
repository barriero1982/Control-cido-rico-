"""
Autenticación OAuth 2.0 en modo consola.
Uso:
  python auth.py            → imprime la URL para que la abras
  python auth.py --code CODE → guarda el token y termina
"""

import sys
import os
import pickle
import hashlib
import base64
import argparse
import json
import warnings
from pathlib import Path
import requests
from requests.packages.urllib3.exceptions import InsecureRequestWarning
warnings.filterwarnings("ignore", category=InsecureRequestWarning)

import config

REDIRECT_URI  = "http://localhost"
VERIFIER_FILE = ".code_verifier"

def _load_secrets():
    with open(config.YOUTUBE_CLIENT_SECRETS_FILE) as f:
        return json.load(f)["installed"]

def _pkce_pair():
    verifier = base64.urlsafe_b64encode(os.urandom(40)).rstrip(b"=").decode()
    digest   = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return verifier, challenge

def generate_url():
    s = _load_secrets()
    verifier, challenge = _pkce_pair()

    Path(VERIFIER_FILE).write_text(verifier)

    params = {
        "client_id":             s["client_id"],
        "redirect_uri":          REDIRECT_URI,
        "response_type":         "code",
        "scope":                 " ".join(config.YOUTUBE_SCOPES),
        "access_type":           "offline",
        "prompt":                "consent",
        "code_challenge":        challenge,
        "code_challenge_method": "S256",
    }
    from urllib.parse import urlencode
    return s["auth_uri"] + "?" + urlencode(params)

def save_token(code: str):
    if not Path(VERIFIER_FILE).exists():
        print("❌ Ejecuta primero: python auth.py  (para generar la URL)")
        sys.exit(1)

    verifier = Path(VERIFIER_FILE).read_text().strip()
    s = _load_secrets()

    resp = requests.post(s["token_uri"], data={
        "code":          code,
        "client_id":     s["client_id"],
        "client_secret": s["client_secret"],
        "redirect_uri":  REDIRECT_URI,
        "grant_type":    "authorization_code",
        "code_verifier": verifier,
    }, verify=False)

    if resp.status_code != 200:
        print("❌ Error al obtener token:", resp.text)
        sys.exit(1)

    token_data = resp.json()
    Path(VERIFIER_FILE).unlink(missing_ok=True)

    # Construye credenciales compatibles con google-auth
    from google.oauth2.credentials import Credentials
    creds = Credentials(
        token=token_data["access_token"],
        refresh_token=token_data.get("refresh_token"),
        token_uri=s["token_uri"],
        client_id=s["client_id"],
        client_secret=s["client_secret"],
        scopes=config.YOUTUBE_SCOPES,
    )
    with open(config.YOUTUBE_TOKEN_FILE, "wb") as f:
        pickle.dump(creds, f)

    print("✅ Token guardado en", config.YOUTUBE_TOKEN_FILE)
    print("   Ya puedes subir videos con: python main.py upload")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", default="")
    args = parser.parse_args()

    if args.code:
        save_token(args.code)
    else:
        url = generate_url()
        print("\n" + "="*60)
        print("PASO 1: Abre esta URL en tu navegador:")
        print("="*60)
        print(f"\n{url}\n")
        print("="*60)
        print("PASO 2: Inicia sesión con violetatattoo23@gmail.com")
        print("PASO 3: Acepta los permisos")
        print("PASO 4: El navegador intenta abrir localhost (error normal)")
        print("PASO 5: Copia el código de la barra de direcciones (4/0A...)")
        print("PASO 6: Pégamelo en el chat")
        print("="*60)
