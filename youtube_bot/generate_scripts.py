"""
Generador de guiones en modo offline (sin API key).
Produce 7 guiones listos para grabar — uno por día de la semana.
"""

import json
import random
import datetime
from pathlib import Path

# Simula los patrones detectados en canales exitosos de curiosidades
SIMULATED_PATTERNS = ["pregunta_directa", "numero_en_titulo", "power_word:increíble"]

# Guiones estilo Bogbi: "¿Qué pasa si...?" — fórmula con 127M vistas
CURIOSIDADES = [
    {
        "title": "¿Qué pasa si no duermes durante 11 días? #Shorts",
        "hook": "¿Qué pasa si no duermes durante 11 días? Un estudiante lo intentó y casi pierde la razón.",
        "body": (
            "En 1964, Randy Gardner de 17 años estuvo despierto 264 horas seguidas. "
            "Día 2: no podía identificar objetos con el tacto. "
            "Día 4: tuvo alucinaciones, creyó ser un famoso jugador de fútbol americano. "
            "Día 6: sus frases dejaron de tener sentido. "
            "Día 9: los ojos se le cerraban solos aunque estuviera de pie. "
            "Día 11: no podía terminar una sola oración. "
            "Después de dormir 14 horas seguidas... se recuperó completamente. "
            "Pero los científicos que lo monitorearon dijeron que nunca volverían a hacer ese experimento."
        ),
        "reveal": "El récord sigue en pie porque ningún comité de ética lo aprobaría hoy. ¿Cuántos días crees que aguantarías tú?",
        "tags": ["sueño", "curiosidades", "ciencia", "cuerpo humano", "experimento", "#Shorts", "datos increíbles"],
    },
    {
        "title": "¿Qué pasa si caes en arena movediza? #Shorts",
        "hook": "¿Qué pasa si caes en arena movediza? Lo que viste en las películas es completamente falso.",
        "body": (
            "Las películas muestran que te hundes hasta desaparecer. Mentira. "
            "La arena movediza tiene tanta densidad que es físicamente imposible hundirte más de la cintura. "
            "Tu cuerpo es menos denso que la mezcla de arena y agua, así que flotas. "
            "El peligro real no es hundirte — es quedarte atascado cuando baja la marea. "
            "Para salir: mueve las piernas muy despacio en círculos para crear espacio con agua, "
            "inclínate hacia atrás para distribuir tu peso y sal poco a poco. "
            "El error fatal es entrar en pánico y agitarte — eso sí te hunde más."
        ),
        "reveal": "Hollywood nos mintió durante décadas. La arena movediza mata por hipotermia o marea, no por hundimiento. ¿Lo sabías?",
        "tags": ["arena movediza", "curiosidades", "supervivencia", "ciencia", "mitos", "#Shorts", "datos curiosos"],
    },
    {
        "title": "¿Qué pasa si te pica la medusa más venenosa del mundo? #Shorts",
        "hook": "¿Qué pasa si te pica la medusa más venenosa del mundo? Tienes menos de 4 minutos.",
        "body": (
            "Se llama avispa de mar o Chironex fleckeri y vive en Australia. "
            "Sus tentáculos tienen 5,000 millones de arpones microscópicos que se disparan al contacto. "
            "En los primeros 30 segundos: dolor tan intenso que las víctimas entran en shock. "
            "En 2 minutos: el veneno ataca el corazón y paraliza los pulmones. "
            "Sin tratamiento en 4 minutos, el resultado es casi siempre fatal. "
            "El antídoto existe pero hay que tenerlo a mano. "
            "Los buzos australianos llevan vinagre porque neutraliza los arpones no disparados. "
            "El dato más perturbador: la medusa no sabe que te está picando. Tú eres solo un obstáculo."
        ),
        "reveal": "Es el animal más venenoso del océano y casi invisible en el agua. En Australia matan más personas que los tiburones.",
        "tags": ["medusa", "animales", "veneno", "curiosidades", "océano", "#Shorts", "datos increíbles"],
    },
    {
        "title": "¿Qué pasa si bebes agua de mar? #Shorts",
        "hook": "¿Qué pasa si bebes agua de mar cuando estás desesperado de sed? Tu cuerpo hace algo horrible.",
        "body": (
            "El agua de mar tiene 3.5% de sal — el triple de lo que tus riñones pueden procesar. "
            "Para eliminar esa sal, tus riñones necesitan más agua de la que bebiste. "
            "Resultado: cuanto más bebes, más sed tienes. "
            "En pocas horas: dolor de cabeza intenso, náuseas, confusión mental. "
            "En 1-2 días sin agua dulce: los riñones fallan, el cerebro se deshidrata "
            "y empiezan las alucinaciones. "
            "Los náufragos que bebieron agua de mar murieron antes que los que no bebieron nada. "
            "Dato curioso: los albatros sí pueden beber agua de mar — tienen glándulas especiales "
            "sobre el pico que filtran la sal como si fueran riñones extra."
        ),
        "reveal": "Beber agua de mar acelera la muerte. Los marineros lo sabían desde hace siglos pero en la desesperación muchos lo olvidaban.",
        "tags": ["agua de mar", "supervivencia", "curiosidades", "cuerpo humano", "ciencia", "#Shorts", "datos curiosos"],
    },
    {
        "title": "¿Qué pasa si abres los ojos en el espacio sin traje? #Shorts",
        "hook": "¿Qué pasa si quedas expuesto al espacio exterior sin traje? No explota como en las películas.",
        "body": (
            "Hollywood miente otra vez. No explotas. Esto es lo que realmente pasa: "
            "Segundos 1-2: el aire sale de tus pulmones, no los infles o estallarán. "
            "Segundos 3-10: el agua en tu lengua y ojos empieza a evaporarse — sientes frío extremo. "
            "Segundo 15: pierdes el conocimiento por falta de oxígeno. "
            "Tu piel se hincha al doble por los gases internos pero no revienta. "
            "Si te rescatan antes de 90 segundos, sobrevives sin daño permanente. "
            "Más de 90 segundos: daño cerebral irreversible. "
            "Un técnico de la NASA sobrevivió 15 segundos de exposición accidental en 1966 "
            "y describió que lo último que sintió fue el agua de su lengua evaporarse."
        ),
        "reveal": "El espacio no te mata explotando. Te mata en silencio, apagándote como una vela sin oxígeno.",
        "tags": ["espacio", "NASA", "curiosidades", "ciencia", "astronomía", "#Shorts", "datos increíbles"],
    },
    {
        "title": "¿Qué pasa si te tragas un chicle? #Shorts",
        "hook": "¿Qué pasa si te tragas un chicle? Tu mamá te dijo que tardaba 7 años en digerirse. Mentira.",
        "body": (
            "La base del chicle — resinas, ceras y elastómeros — efectivamente no se digiere. "
            "Pero eso no significa que se quede dentro. "
            "Tu sistema digestivo lo trata como cualquier cosa indigerible: lo mueve hacia afuera. "
            "En condiciones normales, sale en 40-80 horas. Exactamente igual que las semillas. "
            "¿Cuándo SÍ es peligroso? Si tragas varios chicles en poco tiempo. "
            "En niños pequeños se han formado obstrucciones llamadas bezoares al combinar "
            "chicle con semillas u otros objetos. "
            "Pero un chicle ocasional... sale solo."
        ),
        "reveal": "7 años era el cuento que te contaban para que no tragaras chicles. La realidad es mucho menos dramática. ¿Te lo habían dicho?",
        "tags": ["chicle", "curiosidades", "mitos", "digestión", "cuerpo humano", "#Shorts", "sabías que"],
    },
    {
        "title": "¿Qué pasa si te caes en un volcán? #Shorts",
        "hook": "¿Qué pasa si caes dentro de un volcán activo? No te hundes como en las películas.",
        "body": (
            "La lava parece líquida pero es entre 100,000 y 1,000,000 veces más densa que el agua. "
            "No te hundes — flotas encima. O más bien, lo que queda de ti. "
            "A 1,000 grados centígrados, el impacto con la superficie provoca una explosión "
            "de vapor instantánea antes de que toques la lava. "
            "Tu cuerpo no llega a sumergirse: se incinera en menos de un segundo. "
            "¿Cómo lo sabemos? En 1993, ocho vulcanólogos cayeron accidentalmente en el Galeras, Colombia. "
            "No quedaron restos recuperables. "
            "Lo que ves en las películas — el héroe hundiéndose lentamente — "
            "es físicamente imposible."
        ),
        "reveal": "La lava no te traga. Te borra. Es el único caso donde Hollywood subestima la realidad.",
        "tags": ["volcán", "lava", "curiosidades", "ciencia", "geología", "#Shorts", "datos increíbles"],
    },
]

def generate_week_scripts():
    Path("scripts").mkdir(exist_ok=True)
    scripts_generated = []

    # Mezcla para que salgan en orden aleatorio cada vez
    pool = CURIOSIDADES.copy()
    random.shuffle(pool)

    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

    print("\n" + "="*65)
    print("  GUIONES DE SHORTS — CURIOSIDADES (7 días)")
    print("="*65)

    for i, (dia, data) in enumerate(zip(dias, pool)):
        fecha = datetime.date.today() + datetime.timedelta(days=i)
        filename = f"script_dia{i+1}_{fecha}.json"
        filepath = Path("scripts") / filename

        guion = {
            **data,
            "dia": dia,
            "fecha_sugerida": str(fecha),
            "duracion_estimada_seg": 55,
            "formato": "vertical 9:16",
            "generado_en": datetime.datetime.now().isoformat(),
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(guion, f, ensure_ascii=False, indent=2)

        scripts_generated.append(filepath)

        print(f"\n📅 DÍA {i+1} — {dia} {fecha}")
        print(f"   TÍTULO  : {data['title']}")
        print(f"   HOOK    : {data['hook'][:70]}...")
        print(f"   ETIQUETAS: {', '.join(data['tags'][:5])}")
        print(f"   💾 Guardado: {filepath}")

    print("\n" + "="*65)
    print(f"✅ {len(scripts_generated)} guiones listos en la carpeta scripts/")
    print("="*65)
    print("\n📋 PRÓXIMOS PASOS:")
    print("  1. Lee cada guión en scripts/ y graba el video")
    print("  2. Usa tu teléfono en vertical (9:16) — máx 60 segundos")
    print("  3. Pon el .mp4 en videos_to_upload/ con el mismo nombre")
    print("  4. Ejecuta: python main.py upload")
    print("\n  Para conectar tu canal YouTube:")
    print("  → Crea tu API key en: https://console.cloud.google.com/")
    print("  → Sigue los pasos en SETUP.md")

    return scripts_generated


if __name__ == "__main__":
    generate_week_scripts()
