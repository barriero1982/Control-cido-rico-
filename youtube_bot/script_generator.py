"""
Generador de guiones originales para Shorts de curiosidades.
Usa Claude API (opcional) o plantillas internas para crear guiones únicos.
"""

import json
import random
import datetime
from pathlib import Path
from typing import Optional

import config
from analyzer import ChannelAnalysis

# ─── Plantillas de hooks por estilo ──────────────────────────────────────────

HOOK_TEMPLATES = {
    "pregunta_directa": [
        "¿Sabías que {fact_intro}?",
        "¿{question}? La respuesta te sorprenderá.",
        "¿Por qué {phenomenon}? La ciencia lo explica.",
    ],
    "numero_en_titulo": [
        "{n} cosas que no sabías sobre {topic}",
        "{n} datos que cambiarán tu forma de ver {topic}",
        "El 99% de la gente no sabe que {fact}",
    ],
    "afirmacion_impactante": [
        "Esto es lo que nadie te cuenta sobre {topic}",
        "El secreto que {entity} no quiere que sepas",
        "Esto existe y la mayoría lo ignora",
    ],
}

TOPIC_IDEAS = [
    ("el océano profundo", "océano", "marina"),
    ("el cerebro humano", "neurociencia", "cuerpo humano"),
    ("los animales más raros del mundo", "animales", "naturaleza"),
    ("el espacio exterior", "astronomía", "universo"),
    ("la historia antigua", "historia", "civilizaciones"),
    ("los inventos accidentales", "inventos", "ciencia"),
    ("los idiomas más extraños", "idiomas", "culturas"),
    ("fenómenos naturales extremos", "fenómenos", "naturaleza"),
    ("las ilusiones ópticas", "percepción", "cerebro"),
    ("los records mundiales insólitos", "records", "curiosidades"),
    ("la comida más rara del mundo", "gastronomía", "culturas"),
    ("los misterios sin resolver", "misterios", "historia"),
    ("los superhumanos reales", "habilidades", "ciencia"),
    ("los animales que desafían la física", "animales", "ciencia"),
    ("los lugares prohibidos del mundo", "geografía", "misterios"),
]

SHORT_SCRIPT_TEMPLATE = """
TÍTULO: {title}

[HOOK - 0-3s]
{hook}

[DESARROLLO - 3-45s]
{body}

[REVEAL/CONCLUSIÓN - 45-55s]
{reveal}

[CTA - 55-60s]
Sígueme para más curiosidades como esta. 👇
"""


def _generate_with_claude(topic: str, hook_style: str, patterns: list[str]) -> Optional[dict]:
    """Genera guión usando Claude API si hay API key configurada."""
    if not config.ANTHROPIC_API_KEY:
        return None

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

        system = (
            "Eres un experto en crear Shorts virales de YouTube sobre curiosidades. "
            "Creas guiones originales, entretenidos y educativos en español. "
            "Cada guión dura máximo 60 segundos cuando se lee en voz alta. "
            "Usa hooks impactantes en los primeros 3 segundos."
        )

        patterns_str = ", ".join(patterns) if patterns else "variado"
        user_prompt = (
            f"Crea un guión completo para un YouTube Short de 60 segundos sobre: {topic}\n"
            f"Estilo de hook: {hook_style}\n"
            f"Patrones exitosos del nicho: {patterns_str}\n\n"
            "Devuelve SOLO un JSON con este formato:\n"
            '{"title": "...", "hook": "...", "body": "...", "reveal": "...", "tags": [...]}'
        )

        msg = client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = msg.content[0].text.strip()
        # Limpia posible markdown
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text)

    except Exception as e:
        print(f"[WARNING] Claude API falló, usando plantilla local: {e}")
        return None


def _generate_from_template(patterns: list[str]) -> dict:
    """Genera guión usando plantillas locales (sin API)."""
    topic_tuple = random.choice(TOPIC_IDEAS)
    topic, keyword, category = topic_tuple

    # Selecciona estilo de hook según patrones detectados
    if "pregunta_directa" in patterns:
        hook_style = "pregunta_directa"
    elif "numero_en_titulo" in patterns:
        hook_style = "numero_en_titulo"
    else:
        hook_style = random.choice(list(HOOK_TEMPLATES.keys()))

    templates = HOOK_TEMPLATES[hook_style]
    hook_tpl = random.choice(templates)

    n = random.randint(3, 7)
    hook = hook_tpl.format(
        fact_intro=f"existe un fenómeno asombroso relacionado con {topic}",
        question=f"sabías todo sobre {topic}",
        phenomenon=topic,
        n=n,
        topic=topic,
        fact=f"algo impresionante sobre {topic}",
        entity="la naturaleza",
    )

    title = hook if len(hook) <= 70 else hook[:67] + "..."

    body = (
        f"Hoy te cuento algo increíble sobre {topic} que la mayoría desconoce. "
        f"Los científicos han descubierto que este fenómeno puede llegar a sorprenderte "
        f"más de lo que imaginas. Y la razón es más sencilla de lo que parece..."
    )

    reveal = (
        f"La verdad es que {topic} esconde secretos que cambian completamente "
        f"nuestra percepción del mundo. ¿Conocías este dato?"
    )

    tags = list(config.DEFAULT_TAGS) + [keyword, category, topic[:20]]

    return {
        "title": title,
        "hook": hook,
        "body": body,
        "reveal": reveal,
        "tags": tags[:15],
        "topic": topic,
        "hook_style": hook_style,
    }


def generate_script(analysis_results: list[ChannelAnalysis]) -> dict:
    """
    Genera un guión original basado en los patrones de los canales analizados.
    Intenta usar Claude API primero; si no, usa plantillas locales.
    """
    # Extrae patrones comunes de todos los canales
    all_patterns: list[str] = []
    for ch in analysis_results:
        all_patterns.extend(ch.common_title_patterns)

    most_common_pattern = max(set(all_patterns), key=all_patterns.count) if all_patterns else ""

    # Toma el tema del mejor Short analizado
    best_topics = []
    for ch in analysis_results[:3]:
        if ch.best_performing_short:
            best_topics.append(ch.best_performing_short.title)

    hook_style = "pregunta_directa" if "pregunta_directa" in all_patterns else "afirmacion_impactante"
    topic_hint = best_topics[0] if best_topics else "curiosidades del mundo"

    # Intenta generar con Claude primero
    script = _generate_with_claude(topic_hint, hook_style, list(set(all_patterns)))

    if not script:
        script = _generate_from_template(list(set(all_patterns)))

    # Construye guión formateado
    script["formatted"] = SHORT_SCRIPT_TEMPLATE.format(
        title=script.get("title", ""),
        hook=script.get("hook", ""),
        body=script.get("body", ""),
        reveal=script.get("reveal", ""),
    )
    script["generated_at"] = datetime.datetime.now().isoformat()
    script["based_on_patterns"] = list(set(all_patterns))

    return script


def save_script(script: dict, filename: Optional[str] = None) -> Path:
    """Guarda el guión en la carpeta de scripts."""
    Path(config.SCRIPTS_DIR).mkdir(exist_ok=True)
    if not filename:
        filename = f"script_{datetime.date.today()}_{random.randint(1000,9999)}.json"
    path = Path(config.SCRIPTS_DIR) / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=2)
    return path


def print_script(script: dict):
    """Imprime el guión generado."""
    print("\n" + "="*60)
    print("GUIÓN GENERADO PARA TU PRÓXIMO SHORT")
    print("="*60)
    print(script.get("formatted", ""))
    print(f"\nEtiquetas sugeridas: {', '.join(script.get('tags', []))}")
    print(f"Patrones usados: {', '.join(script.get('based_on_patterns', []))}")
