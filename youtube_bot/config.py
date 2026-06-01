"""
Configuración central del bot de YouTube Shorts.
Edita este archivo con tus credenciales antes de ejecutar.
"""

# ─── YouTube Data API ────────────────────────────────────────────────────────
# Obtén estas credenciales en: https://console.cloud.google.com/
# Pasos: Crear proyecto → Habilitar YouTube Data API v3 → Credenciales OAuth 2.0
YOUTUBE_CLIENT_SECRETS_FILE = "client_secrets.json"  # descarga desde Google Cloud
YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]
YOUTUBE_TOKEN_FILE = "token.pickle"  # se genera automáticamente al autenticarse

# ─── Nicho de búsqueda ───────────────────────────────────────────────────────
NICHE_KEYWORDS = [
    "curiosidades",
    "datos curiosos",
    "sabias que",
    "hechos increibles",
    "curiosidades del mundo",
    "datos sorprendentes",
    "curiosidades historicas",
]

# Búsquedas en inglés (más volumen)
NICHE_KEYWORDS_EN = [
    "did you know facts",
    "amazing facts",
    "mind blowing facts",
    "fun facts",
    "weird facts",
]

# ─── Criterios de canales "en explosión" ─────────────────────────────────────
MIN_SUBSCRIBERS = 1_000        # mínimo para filtrar bots/spam
MAX_SUBSCRIBERS = 500_000      # canales relativamente nuevos (no mega-canales)
MIN_CHANNEL_AGE_DAYS = 0
MAX_CHANNEL_AGE_DAYS = 730     # máx 2 años de antigüedad
MIN_VIEWS_PER_SHORT = 50_000   # el Short debe tener al menos 50k vistas
GROWTH_RATIO_MIN = 0.3         # ratio vistas/subs >= 0.3 indica buen engagement

# ─── Generación de guiones (Claude API) ──────────────────────────────────────
ANTHROPIC_API_KEY = ""         # opcional: para generar guiones con IA
CLAUDE_MODEL = "claude-sonnet-4-6"
SCRIPT_LANGUAGE = "es"         # "es" = español, "en" = inglés

# ─── Subida de videos ────────────────────────────────────────────────────────
UPLOAD_HOUR = 9                # hora de subida (formato 24h, hora local)
UPLOAD_CATEGORY_ID = "27"      # 27 = Education | 24 = Entertainment
DEFAULT_PRIVACY = "public"     # "public" | "private" | "unlisted"

# Etiquetas por defecto para tus Shorts
DEFAULT_TAGS = [
    "curiosidades", "datos curiosos", "#Shorts", "sabías que",
    "hechos increíbles", "curiosidades del mundo",
]

# ─── Rutas locales ───────────────────────────────────────────────────────────
VIDEOS_DIR = "videos_to_upload"   # carpeta donde pones los .mp4 listos
SCRIPTS_DIR = "scripts"           # guiones generados en JSON
REPORTS_DIR = "reports"           # análisis de canales guardados aquí
