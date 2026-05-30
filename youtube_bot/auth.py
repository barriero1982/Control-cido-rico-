"""
Autenticación OAuth 2.0 en modo consola (sin navegador en servidor).
Uso:
  python auth.py            → imprime la URL para que la abras tú
  python auth.py --code CODE → intercambia el código por un token y lo guarda
"""

import sys
import pickle
import argparse
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
import config

REDIRECT_URI = "http://localhost"

def get_auth_url():
    flow = InstalledAppFlow.from_client_secrets_file(
        config.YOUTUBE_CLIENT_SECRETS_FILE,
        scopes=config.YOUTUBE_SCOPES,
        redirect_uri=REDIRECT_URI,
    )
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return flow, auth_url

def save_token(code: str):
    flow, _ = get_auth_url()
    flow.fetch_token(code=code, redirect_uri=REDIRECT_URI)
    credentials = flow.credentials
    with open(config.YOUTUBE_TOKEN_FILE, "wb") as f:
        pickle.dump(credentials, f)
    print("✅ Token guardado en", config.YOUTUBE_TOKEN_FILE)
    print("   Ya puedes subir videos con: python main.py upload")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", default="", help="Código de autorización de Google")
    args = parser.parse_args()

    if args.code:
        save_token(args.code)
    else:
        _, url = get_auth_url()
        print("\n" + "="*60)
        print("PASO 1: Abre esta URL en tu navegador:")
        print("="*60)
        print(f"\n{url}\n")
        print("="*60)
        print("PASO 2: Autoriza la app con tu cuenta de YouTube")
        print("PASO 3: Acepta → el navegador intentará abrir localhost (dará error, es normal)")
        print("PASO 4: Copia el valor de 'code=' que aparece en la barra de direcciones")
        print("        Ejemplo: http://localhost/?code=4/0ABCD...  ← copia solo el código")
        print("PASO 5: Pégamelo aquí en el chat")
        print("="*60)
