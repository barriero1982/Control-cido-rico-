"""
Punto de entrada principal del bot de YouTube Shorts.

Comandos disponibles:
  python main.py analyze          → Analiza canales en explosión y genera reporte
  python main.py script           → Genera guión basado en el último análisis
  python main.py upload           → Sube el próximo video pendiente
  python main.py scheduler        → Inicia subida automática diaria (proceso continuo)
  python main.py full             → Ejecuta analyze + script en secuencia
"""

import sys
import json
import argparse
from pathlib import Path

import config
from analyzer import run_analysis, print_summary, ChannelAnalysis
from script_generator import generate_script, save_script, print_script
from uploader import get_authenticated_service, upload_next_pending, schedule_daily_upload


def load_latest_analysis() -> list[ChannelAnalysis]:
    """Carga el análisis más reciente desde el disco."""
    reports_dir = Path(config.REPORTS_DIR)
    if not reports_dir.exists():
        return []

    reports = sorted(reports_dir.glob("analysis_*.json"), reverse=True)
    if not reports:
        print("⚠️  No hay análisis guardados. Ejecuta primero: python main.py analyze")
        return []

    with open(reports[0], encoding="utf-8") as f:
        raw = json.load(f)

    # Reconstruye objetos ChannelAnalysis desde JSON (parcial, suficiente para patrones)
    results = []
    for item in raw:
        from analyzer import ShortAnalysis
        shorts = [ShortAnalysis(**s) for s in item.get("shorts", [])]
        best_idx = item.get("best_performing_short")
        if isinstance(best_idx, dict):
            best = ShortAnalysis(**best_idx)
        elif shorts:
            best = shorts[0]
        else:
            best = None

        results.append(ChannelAnalysis(
            channel_id=item["channel_id"],
            channel_name=item["channel_name"],
            subscribers=item["subscribers"],
            total_views=item["total_views"],
            channel_created=item["channel_created"],
            channel_age_days=item["channel_age_days"],
            shorts=shorts,
            avg_views_per_short=item["avg_views_per_short"],
            best_performing_short=best,
            common_title_patterns=item["common_title_patterns"],
            growth_score=item["growth_score"],
        ))
    return results


def cmd_analyze(api_key: str, top_n: int = 10):
    results = run_analysis(api_key, top_n=top_n)
    print_summary(results)
    return results


def cmd_script(results: list[ChannelAnalysis]):
    script = generate_script(results)
    path = save_script(script)
    print_script(script)
    print(f"\n💾 Guión guardado en: {path}")
    return script


def cmd_upload():
    youtube = get_authenticated_service()
    upload_next_pending(youtube)


def cmd_scheduler():
    schedule_daily_upload()


def main():
    parser = argparse.ArgumentParser(description="Bot de YouTube Shorts - Curiosidades")
    parser.add_argument("command", choices=["analyze", "script", "upload", "scheduler", "full"],
                        help="Comando a ejecutar")
    parser.add_argument("--api-key", default="", help="YouTube Data API key (o configúrala en config.py)")
    parser.add_argument("--top", type=int, default=10, help="Top N canales a analizar")
    args = parser.parse_args()

    api_key = args.api_key or getattr(config, "YOUTUBE_API_KEY", "")
    if not api_key and args.command in ("analyze", "full"):
        print("❌ Necesitas una YouTube Data API key.")
        print("   Pásala con --api-key TU_KEY o agrégala a config.py como YOUTUBE_API_KEY")
        sys.exit(1)

    if args.command == "analyze":
        cmd_analyze(api_key, top_n=args.top)

    elif args.command == "script":
        results = load_latest_analysis()
        if results:
            cmd_script(results)

    elif args.command == "upload":
        cmd_upload()

    elif args.command == "scheduler":
        cmd_scheduler()

    elif args.command == "full":
        results = cmd_analyze(api_key, top_n=args.top)
        if results:
            cmd_script(results)
            print("\n💡 Siguiente paso: graba/crea tu video y ponlo en la carpeta videos/")
            print("   Luego ejecuta: python main.py upload")


if __name__ == "__main__":
    main()
