"""
Analizador de canales YouTube en explosión de crecimiento.
Usa requests directamente para compatibilidad con entornos proxy/SSL corporativos.
"""

import os
import json
import datetime
import time
import re
import warnings
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional

import requests
from requests.packages.urllib3.exceptions import InsecureRequestWarning

warnings.filterwarnings("ignore", category=InsecureRequestWarning)

import config

YT_BASE = "https://www.googleapis.com/youtube/v3"


def _get(endpoint: str, api_key: str, **params) -> dict:
    """Llamada GET a la YouTube Data API v3."""
    params["key"] = api_key
    resp = requests.get(f"{YT_BASE}/{endpoint}", params=params, verify=False, timeout=15)
    resp.raise_for_status()
    return resp.json()


@dataclass
class ShortAnalysis:
    video_id: str
    title: str
    views: int
    likes: int
    comments: int
    duration_seconds: int
    published_at: str
    hook_words: list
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
    shorts: list
    avg_views_per_short: float
    best_performing_short: Optional[object]
    common_title_patterns: list
    growth_score: float


def _iso_to_seconds(iso_duration: str) -> int:
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration)
    if not match:
        return 0
    h = int(match.group(1) or 0)
    m = int(match.group(2) or 0)
    s = int(match.group(3) or 0)
    return h * 3600 + m * 60 + s


def _extract_hook_patterns(title: str):
    title_lower = title.lower()
    question_hooks = ["¿", "qué", "cómo", "por qué", "cuándo", "cuántos",
                      "sabías", "sabes", "what", "why", "how", "did you"]
    has_number = bool(re.search(r"\d+", title))
    has_question = any(h in title_lower for h in question_hooks) or title.startswith("¿")
    power_words = ["increíble", "sorprendente", "impactante", "jamás", "nunca",
                   "secreto", "misterio", "verdad", "real", "amazing", "insane",
                   "shocking", "never", "secret", "mind", "blowing"]
    hooks = [w for w in power_words if w in title_lower]
    return hooks, has_question, has_number


def search_growing_channels(api_key: str, max_results: int = 50) -> list:
    channel_ids = set()
    keywords = (config.NICHE_KEYWORDS + config.NICHE_KEYWORDS_EN)[:6]

    for kw in keywords:
        try:
            data = _get("search", api_key,
                        part="snippet",
                        q=kw + " #shorts",
                        type="video",
                        videoDuration="short",
                        order="viewCount",
                        maxResults=25,
                        relevanceLanguage="es")
            for item in data.get("items", []):
                channel_ids.add(item["snippet"]["channelId"])
            time.sleep(0.4)
        except Exception as e:
            print(f"  [!] Error buscando '{kw}': {e}")

    return list(channel_ids)


def filter_growing_channels(api_key: str, channel_ids: list) -> list:
    growing = []
    for i in range(0, len(channel_ids), 50):
        batch = channel_ids[i:i+50]
        try:
            data = _get("channels", api_key,
                        part="snippet,statistics,contentDetails",
                        id=",".join(batch))
            for ch in data.get("items", []):
                stats = ch.get("statistics", {})
                snippet = ch.get("snippet", {})
                subs = int(stats.get("subscriberCount", 0))
                created_str = snippet.get("publishedAt", "")
                if not created_str:
                    continue
                created = datetime.datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                age_days = (datetime.datetime.now(datetime.timezone.utc) - created).days
                if (config.MIN_SUBSCRIBERS <= subs <= config.MAX_SUBSCRIBERS and
                        age_days <= config.MAX_CHANNEL_AGE_DAYS):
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
        except Exception as e:
            print(f"  [!] Error filtrando canales: {e}")
    return growing


def analyze_channel_shorts(api_key: str, channel: dict, max_videos: int = 30) -> Optional[ChannelAnalysis]:
    playlist_id = channel.get("uploads_playlist")
    if not playlist_id:
        return None

    video_ids = []
    next_page = None
    while len(video_ids) < max_videos:
        try:
            params = dict(part="contentDetails", playlistId=playlist_id, maxResults=50)
            if next_page:
                params["pageToken"] = next_page
            data = _get("playlistItems", api_key, **params)
            for item in data.get("items", []):
                video_ids.append(item["contentDetails"]["videoId"])
            next_page = data.get("nextPageToken")
            if not next_page:
                break
            time.sleep(0.3)
        except Exception:
            break

    if not video_ids:
        return None

    shorts = []
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        try:
            data = _get("videos", api_key,
                        part="snippet,statistics,contentDetails",
                        id=",".join(batch))
            for v in data.get("items", []):
                dur = _iso_to_seconds(v["contentDetails"]["duration"])
                if dur > 180:
                    continue
                stats = v.get("statistics", {})
                views = int(stats.get("viewCount", 0))
                likes = int(stats.get("likeCount", 0))
                comments = int(stats.get("commentCount", 0))
                title = v["snippet"].get("title", "")
                if views < config.MIN_VIEWS_PER_SHORT:
                    continue
                hooks, has_q, has_num = _extract_hook_patterns(title)
                engagement = (likes + comments) / max(views, 1)
                shorts.append(ShortAnalysis(
                    video_id=v["id"],
                    title=title,
                    views=views,
                    likes=likes,
                    comments=comments,
                    duration_seconds=dur,
                    published_at=v["snippet"]["publishedAt"],
                    hook_words=hooks,
                    has_question_hook=has_q,
                    has_number_hook=has_num,
                    engagement_rate=round(engagement, 4),
                ))
            time.sleep(0.3)
        except Exception as e:
            print(f"  [!] Error analizando videos: {e}")

    if not shorts:
        return None

    shorts.sort(key=lambda s: s.views, reverse=True)
    avg_views = sum(s.views for s in shorts) / len(shorts)
    growth_score = avg_views / max(channel["subscribers"], 1)

    if growth_score < config.GROWTH_RATIO_MIN:
        return None

    patterns = []
    if sum(1 for s in shorts if s.has_question_hook) > len(shorts) * 0.4:
        patterns.append("pregunta_directa")
    if sum(1 for s in shorts if s.has_number_hook) > len(shorts) * 0.3:
        patterns.append("numero_en_titulo")
    all_hooks = [w for s in shorts for w in s.hook_words]
    if all_hooks:
        common = max(set(all_hooks), key=all_hooks.count)
        patterns.append(f"power_word:{common}")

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


def run_analysis(api_key: str, top_n: int = 10) -> list:
    print("🔍 Buscando canales de curiosidades...")
    channel_ids = search_growing_channels(api_key)
    print(f"   Encontrados {len(channel_ids)} canales candidatos")

    print("📊 Filtrando canales en crecimiento...")
    candidates = filter_growing_channels(api_key, channel_ids)
    print(f"   {len(candidates)} canales pasan el filtro")

    print("🎬 Analizando Shorts de cada canal...")
    results = []
    for ch in candidates:
        analysis = analyze_channel_shorts(api_key, ch)
        if analysis:
            results.append(analysis)
            print(f"   ✓ {analysis.channel_name} | {analysis.subscribers:,} subs | "
                  f"avg {analysis.avg_views_per_short:,.0f} views | score={analysis.growth_score:.2f}")

    results.sort(key=lambda a: a.growth_score, reverse=True)
    top = results[:top_n]

    Path(config.REPORTS_DIR).mkdir(exist_ok=True)
    report_path = Path(config.REPORTS_DIR) / f"analysis_{datetime.date.today()}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in top], f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✅ Reporte guardado en {report_path}")
    return top


def print_summary(results: list):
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
