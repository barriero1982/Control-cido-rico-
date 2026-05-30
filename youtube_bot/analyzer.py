"""
Analizador de canales YouTube en explosión de crecimiento.
Busca canales de curiosidades con alto engagement y extrae patrones de sus Shorts.
"""

import os
import json
import datetime
import time
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config


@dataclass
class ShortAnalysis:
    video_id: str
    title: str
    views: int
    likes: int
    comments: int
    duration_seconds: int
    published_at: str
    hook_words: list[str]
    has_question_hook: bool
    has_number_hook: bool
    engagement_rate: float


@dataclass
class ChannelAnalysis:
    channel_id: str
    channel_name: str
    subscribers: int
    total_views: int
    channel_created: str
    channel_age_days: int
    shorts: list[ShortAnalysis]
    avg_views_per_short: float
    best_performing_short: Optional[ShortAnalysis]
    common_title_patterns: list[str]
    growth_score: float


def _build_api_client(api_key: str):
    return build("youtube", "v3", developerKey=api_key)


def _iso_to_seconds(iso_duration: str) -> int:
    """Convierte duración ISO 8601 (PT1M30S) a segundos."""
    import re
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration)
    if not match:
        return 0
    h = int(match.group(1) or 0)
    m = int(match.group(2) or 0)
    s = int(match.group(3) or 0)
    return h * 3600 + m * 60 + s


def _extract_hook_patterns(title: str) -> tuple[list[str], bool, bool]:
    """Detecta patrones de hook en el título."""
    import re
    title_lower = title.lower()

    question_hooks = ["¿", "qué", "cómo", "por qué", "cuándo", "cuántos",
                      "sabías", "sabes", "what", "why", "how", "did you"]
    number_hooks = bool(re.search(r"\d+", title))
    has_question = any(hook in title_lower for hook in question_hooks) or title.startswith("¿")

    hook_words = []
    power_words = ["increíble", "sorprendente", "impactante", "jamás", "nunca",
                   "secreto", "misterio", "verdad", "real", "amazing", "insane",
                   "shocking", "never", "secret", "mind", "blowing"]
    for word in power_words:
        if word in title_lower:
            hook_words.append(word)

    return hook_words, has_question, number_hooks


def search_growing_channels(api_key: str, max_results: int = 50) -> list[str]:
    """Busca IDs de canales relevantes usando las palabras clave del nicho."""
    youtube = _build_api_client(api_key)
    channel_ids = set()

    all_keywords = config.NICHE_KEYWORDS + config.NICHE_KEYWORDS_EN

    for keyword in all_keywords[:6]:  # limita a 6 para no agotar quota
        try:
            resp = youtube.search().list(
                part="snippet",
                q=keyword + " #shorts",
                type="video",
                videoDuration="short",
                order="viewCount",
                maxResults=25,
                relevanceLanguage="es",
            ).execute()

            for item in resp.get("items", []):
                cid = item["snippet"]["channelId"]
                channel_ids.add(cid)

            time.sleep(0.5)
        except HttpError as e:
            print(f"[WARNING] Error buscando '{keyword}': {e}")

    return list(channel_ids)


def filter_growing_channels(api_key: str, channel_ids: list[str]) -> list[dict]:
    """
    Filtra canales según criterios de crecimiento:
    - Rango de suscriptores (no demasiado grande ni demasiado pequeño)
    - Antigüedad del canal
    """
    youtube = _build_api_client(api_key)
    growing = []

    # La API acepta hasta 50 IDs por llamada
    for i in range(0, len(channel_ids), 50):
        batch = channel_ids[i:i+50]
        try:
            resp = youtube.channels().list(
                part="snippet,statistics,contentDetails",
                id=",".join(batch),
            ).execute()

            for ch in resp.get("items", []):
                stats = ch.get("statistics", {})
                snippet = ch.get("snippet", {})

                subs = int(stats.get("subscriberCount", 0))
                created_str = snippet.get("publishedAt", "")

                if not created_str:
                    continue

                created = datetime.datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                age_days = (datetime.datetime.now(datetime.timezone.utc) - created).days

                if (config.MIN_SUBSCRIBERS <= subs <= config.MAX_SUBSCRIBERS and
                        config.MIN_CHANNEL_AGE_DAYS <= age_days <= config.MAX_CHANNEL_AGE_DAYS):
                    growing.append({
                        "id": ch["id"],
                        "name": snippet.get("title", ""),
                        "subscribers": subs,
                        "total_views": int(stats.get("viewCount", 0)),
                        "created": created_str,
                        "age_days": age_days,
                        "uploads_playlist": ch.get("contentDetails", {})
                            .get("relatedPlaylists", {}).get("uploads", ""),
                    })

            time.sleep(0.3)
        except HttpError as e:
            print(f"[WARNING] Error filtrando canales: {e}")

    return growing


def analyze_channel_shorts(api_key: str, channel: dict, max_shorts: int = 20) -> Optional[ChannelAnalysis]:
    """Obtiene los últimos Shorts del canal y extrae métricas y patrones."""
    youtube = _build_api_client(api_key)
    playlist_id = channel.get("uploads_playlist")
    if not playlist_id:
        return None

    # Obtener videos del canal
    video_ids = []
    next_page = None
    while len(video_ids) < max_shorts:
        try:
            kwargs = dict(part="contentDetails", playlistId=playlist_id, maxResults=50)
            if next_page:
                kwargs["pageToken"] = next_page

            resp = youtube.playlistItems().list(**kwargs).execute()
            for item in resp.get("items", []):
                vid = item["contentDetails"]["videoId"]
                video_ids.append(vid)

            next_page = resp.get("nextPageToken")
            if not next_page:
                break
            time.sleep(0.3)
        except HttpError:
            break

    if not video_ids:
        return None

    # Obtener detalles de cada video para identificar Shorts (duración <= 60s)
    shorts = []
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        try:
            resp = youtube.videos().list(
                part="snippet,statistics,contentDetails",
                id=",".join(batch),
            ).execute()

            for v in resp.get("items", []):
                dur = _iso_to_seconds(v["contentDetails"]["duration"])
                if dur > 180:  # ignora videos largos
                    continue

                stats = v.get("statistics", {})
                views = int(stats.get("viewCount", 0))
                likes = int(stats.get("likeCount", 0))
                comments = int(stats.get("commentCount", 0))
                title = v["snippet"].get("title", "")

                if views < config.MIN_VIEWS_PER_SHORT:
                    continue

                hook_words, has_q, has_num = _extract_hook_patterns(title)
                engagement = (likes + comments) / max(views, 1)

                shorts.append(ShortAnalysis(
                    video_id=v["id"],
                    title=title,
                    views=views,
                    likes=likes,
                    comments=comments,
                    duration_seconds=dur,
                    published_at=v["snippet"]["publishedAt"],
                    hook_words=hook_words,
                    has_question_hook=has_q,
                    has_number_hook=has_num,
                    engagement_rate=round(engagement, 4),
                ))

            time.sleep(0.3)
        except HttpError as e:
            print(f"[WARNING] Error analizando videos: {e}")

    if not shorts:
        return None

    shorts.sort(key=lambda s: s.views, reverse=True)
    avg_views = sum(s.views for s in shorts) / len(shorts)
    growth_score = avg_views / max(channel["subscribers"], 1)

    if growth_score < config.GROWTH_RATIO_MIN:
        return None  # descarta canales con bajo ratio

    # Patrones de título más comunes
    patterns = []
    question_count = sum(1 for s in shorts if s.has_question_hook)
    number_count = sum(1 for s in shorts if s.has_number_hook)
    if question_count > len(shorts) * 0.4:
        patterns.append("pregunta_directa")
    if number_count > len(shorts) * 0.3:
        patterns.append("numero_en_titulo")
    all_hooks = [w for s in shorts for w in s.hook_words]
    if all_hooks:
        most_common = max(set(all_hooks), key=all_hooks.count)
        patterns.append(f"power_word:{most_common}")

    return ChannelAnalysis(
        channel_id=channel["id"],
        channel_name=channel["name"],
        subscribers=channel["subscribers"],
        total_views=channel["total_views"],
        channel_created=channel["created"],
        channel_age_days=channel["age_days"],
        shorts=shorts,
        avg_views_per_short=round(avg_views, 0),
        best_performing_short=shorts[0] if shorts else None,
        common_title_patterns=patterns,
        growth_score=round(growth_score, 4),
    )


def run_analysis(api_key: str, top_n: int = 10) -> list[ChannelAnalysis]:
    """
    Pipeline completo:
    1. Busca canales por keywords
    2. Filtra los que están en explosión
    3. Analiza sus Shorts
    4. Devuelve los top N por growth_score
    """
    print("🔍 Buscando canales de curiosidades...")
    channel_ids = search_growing_channels(api_key)
    print(f"   Encontrados {len(channel_ids)} canales candidatos")

    print("📊 Filtrando canales en crecimiento...")
    candidates = filter_growing_channels(api_key, channel_ids)
    print(f"   {len(candidates)} canales pasan el filtro de suscriptores/antigüedad")

    print("🎬 Analizando Shorts...")
    results = []
    for ch in candidates:
        analysis = analyze_channel_shorts(api_key, ch)
        if analysis:
            results.append(analysis)
            print(f"   ✓ {analysis.channel_name} | {analysis.subscribers:,} subs | "
                  f"score={analysis.growth_score:.2f}")

    results.sort(key=lambda a: a.growth_score, reverse=True)
    top = results[:top_n]

    # Guardar reporte
    Path(config.REPORTS_DIR).mkdir(exist_ok=True)
    report_path = Path(config.REPORTS_DIR) / f"analysis_{datetime.date.today()}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in top], f, ensure_ascii=False, indent=2)
    print(f"\n✅ Reporte guardado en {report_path}")

    return top


def print_summary(results: list[ChannelAnalysis]):
    """Imprime un resumen legible del análisis."""
    print("\n" + "="*60)
    print("TOP CANALES DE CURIOSIDADES EN EXPLOSIÓN")
    print("="*60)
    for i, ch in enumerate(results, 1):
        print(f"\n#{i} {ch.channel_name}")
        print(f"   Suscriptores : {ch.subscribers:,}")
        print(f"   Antigüedad   : {ch.channel_age_days} días")
        print(f"   Avg vistas   : {ch.avg_views_per_short:,.0f} por Short")
        print(f"   Growth score : {ch.growth_score:.2f}")
        print(f"   Patrones     : {', '.join(ch.common_title_patterns) or 'variado'}")
        if ch.best_performing_short:
            print(f"   Mejor Short  : {ch.best_performing_short.title[:55]}...")
            print(f"   → Vistas     : {ch.best_performing_short.views:,}")
