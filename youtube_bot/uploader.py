"""
Módulo de subida automática de Shorts a YouTube.
Maneja autenticación OAuth 2.0 y subida con reintentos.
"""

import os
import pickle
import time
import json
import datetime
import random
from pathlib import Path

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

import config


def get_authenticated_service():
    """
    Retorna un cliente autenticado de YouTube.
    La primera vez abre el navegador para que inicies sesión con tu cuenta.
    Las siguientes veces usa el token guardado en token.pickle.
    """
    credentials = None

    if Path(config.YOUTUBE_TOKEN_FILE).exists():
        with open(config.YOUTUBE_TOKEN_FILE, "rb") as f:
            credentials = pickle.load(f)

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            if not Path(config.YOUTUBE_CLIENT_SECRETS_FILE).exists():
                raise FileNotFoundError(
                    f"No se encontró {config.YOUTUBE_CLIENT_SECRETS_FILE}.\n"
                    "Descárgalo desde Google Cloud Console → Credenciales → OAuth 2.0."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                config.YOUTUBE_CLIENT_SECRETS_FILE,
                scopes=config.YOUTUBE_SCOPES,
            )
            credentials = flow.run_local_server(port=8080)

        with open(config.YOUTUBE_TOKEN_FILE, "wb") as f:
            pickle.dump(credentials, f)

    return build("youtube", "v3", credentials=credentials)


def upload_short(
    youtube,
    video_path: str,
    title: str,
    description: str,
    tags: list[str],
    category_id: str = config.UPLOAD_CATEGORY_ID,
    privacy: str = config.DEFAULT_PRIVACY,
) -> str:
    """
    Sube un video como Short a YouTube.
    Retorna el ID del video subido.
    """
    if not Path(video_path).exists():
        raise FileNotFoundError(f"Video no encontrado: {video_path}")

    # Asegura que el título incluya #Shorts para que YouTube lo clasifique correctamente
    if "#Shorts" not in title and "#shorts" not in title:
        title = title + " #Shorts"

    # Descripción enriquecida
    full_description = (
        f"{description}\n\n"
        f"#Shorts #curiosidades #datoscuriosos #sabíasque\n\n"
        f"📌 Sígueme para más curiosidades diarias."
    )

    body = {
        "snippet": {
            "title": title[:100],  # YouTube limita a 100 caracteres
            "description": full_description[:5000],
            "tags": tags[:500],  # límite de caracteres en tags
            "categoryId": category_id,
            "defaultLanguage": "es",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        resumable=True,
        chunksize=1024 * 1024 * 5,  # chunks de 5MB
    )

    print(f"⬆️  Subiendo: {Path(video_path).name}")
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    retries = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"   Progreso: {pct}%", end="\r")
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and retries < 5:
                wait = 2 ** retries
                print(f"\n   Error {e.resp.status}, reintentando en {wait}s...")
                time.sleep(wait)
                retries += 1
            else:
                raise

    video_id = response.get("id", "")
    print(f"\n✅ Subido correctamente: https://youtube.com/shorts/{video_id}")
    return video_id


def upload_next_pending(youtube) -> bool:
    """
    Busca el próximo video pendiente en VIDEOS_DIR y lo sube.
    El video debe tener un archivo .json compañero con título, descripción y tags.
    Devuelve True si subió algo, False si no había nada pendiente.

    Estructura esperada en videos/:
        mi_video.mp4
        mi_video.json   ← {"title": "...", "description": "...", "tags": [...]}
    """
    videos_dir = Path(config.VIDEOS_DIR)
    videos_dir.mkdir(exist_ok=True)

    mp4_files = sorted(videos_dir.glob("*.mp4"))
    if not mp4_files:
        print("📂 No hay videos pendientes en", videos_dir)
        return False

    video_path = mp4_files[0]
    meta_path = video_path.with_suffix(".json")

    if meta_path.exists():
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    else:
        # Metadatos mínimos si no hay .json
        meta = {
            "title": video_path.stem.replace("_", " ").title(),
            "description": "Curiosidades del mundo que te sorprenderán.",
            "tags": config.DEFAULT_TAGS,
        }

    video_id = upload_short(
        youtube,
        video_path=str(video_path),
        title=meta.get("title", video_path.stem),
        description=meta.get("description", ""),
        tags=meta.get("tags", config.DEFAULT_TAGS),
    )

    # Mueve los archivos a una carpeta de "subidos"
    done_dir = videos_dir / "uploaded"
    done_dir.mkdir(exist_ok=True)
    video_path.rename(done_dir / video_path.name)
    if meta_path.exists():
        meta_path.rename(done_dir / meta_path.name)

    return True


def schedule_daily_upload():
    """
    Bucle de subida diaria: sube un video cada día a la hora configurada.
    Diseñado para correr como proceso de larga duración (ej: en un servidor o cron).
    Para uso en cron, mejor usa el script upload_once.py en su lugar.
    """
    print(f"⏰ Programando subida diaria a las {config.UPLOAD_HOUR:02d}:00")
    youtube = get_authenticated_service()

    while True:
        now = datetime.datetime.now()
        target = now.replace(hour=config.UPLOAD_HOUR, minute=0, second=0, microsecond=0)

        if now >= target:
            target += datetime.timedelta(days=1)

        wait_secs = (target - now).total_seconds()
        print(f"   Próxima subida: {target.strftime('%Y-%m-%d %H:%M')}")
        time.sleep(wait_secs)

        print(f"\n🎬 [{datetime.datetime.now().strftime('%H:%M')}] Iniciando subida diaria...")
        try:
            uploaded = upload_next_pending(youtube)
            if not uploaded:
                print("⚠️  Sin video listo hoy. Agrega un .mp4 a la carpeta videos/")
        except Exception as e:
            print(f"❌ Error en subida: {e}")
