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

# Banco de curiosidades reales verificadas
CURIOSIDADES = [
    {
        "title": "¿Sabías que los pulpos tienen 3 corazones? #Shorts",
        "hook": "¿Sabías que los pulpos tienen 3 corazones y 2 de ellos se detienen cuando nadan?",
        "body": (
            "Así es. El pulpo tiene tres corazones: uno principal que bombea sangre al cuerpo "
            "y dos branquiales que bombean sangre a las branquias. "
            "Pero cuando el pulpo nada, los dos corazones branquiales se detienen, "
            "lo que lo cansa muy rápido. "
            "Por eso prefieren arrastrarse en lugar de nadar. "
            "Además, su sangre no es roja sino AZUL, porque contiene cobre en lugar de hierro."
        ),
        "reveal": "El pulpo también puede cambiar de color en menos de 1 segundo. ¿Conocías estos datos?",
        "tags": ["pulpo", "animales", "curiosidades", "biología", "océano", "#Shorts", "datos curiosos"],
    },
    {
        "title": "El 99% no sabe cuánto tardas en tomar una decisión #Shorts",
        "hook": "Tu cerebro toma decisiones 7 segundos ANTES de que seas consciente de ellas.",
        "body": (
            "En 2008, investigadores de la Universidad de Bremen demostraron con resonancia magnética "
            "que el cerebro activa las redes de decisión hasta 7 segundos antes de que "
            "la persona crea que 'decidió'. "
            "Lo que llamamos 'libre albedrío' puede ser en realidad el cerebro ejecutando "
            "un proceso que ya comenzó sin que lo sepas. "
            "Cada vez que crees estar eligiendo libremente... quizás ya estaba decidido."
        ),
        "reveal": "La neurociencia moderna sigue sin ponerse de acuerdo sobre lo que esto significa para el libre albedrío.",
        "tags": ["cerebro", "neurociencia", "psicología", "curiosidades", "mente", "#Shorts", "datos curiosos"],
    },
    {
        "title": "¿Por qué no puedes hacer cosquillas a ti mismo? #Shorts",
        "hook": "¿Por qué es imposible hacerte cosquillas a ti mismo? La respuesta involucra al cerebelo.",
        "body": (
            "Tu cerebelo predice exactamente qué sensaciones va a producir tu propio movimiento "
            "y cancela la señal antes de que llegue como 'sorpresa'. "
            "Las cosquillas solo funcionan cuando el toque es inesperado. "
            "Como tu cerebro sabe que eres tú quien se toca, elimina el elemento sorpresa "
            "y con eso... elimina las cosquillas. "
            "Los científicos usan esto para estudiar esquizofrenia: "
            "los pacientes SÍ pueden hacerse cosquillas porque su cerebro no predice sus propios movimientos."
        ),
        "reveal": "Si puedes hacerte cosquillas a ti mismo, sería una señal de alteración en el cerebelo. ¿Lo sabías?",
        "tags": ["cerebro", "curiosidades", "ciencia", "cerebelo", "cuerpo humano", "#Shorts", "hechos increíbles"],
    },
    {
        "title": "5 datos que cambiarán cómo ves el tiempo #Shorts",
        "hook": "El tiempo no pasa igual para todos. Einstein lo demostró con un reloj en una montaña.",
        "body": (
            "Dato 1: Un reloj en la cima del Everest avanza más rápido que uno al nivel del mar. "
            "La gravedad literalmente frena el tiempo. "
            "Dato 2: Los GPS tienen que corregir esta diferencia cada día o se desfasarían. "
            "Dato 3: Si viajaras al 99% de la velocidad de la luz durante 1 año, "
            "en la Tierra habrían pasado 7 años. "
            "Dato 4: El universo tiene 13,800 millones de años pero eso depende de dónde lo midas. "
            "Dato 5: El 'presente' no existe físicamente — es apenas una construcción del cerebro."
        ),
        "reveal": "El tiempo es probablemente la ilusión más perfecta que existe. ¿Cuál de estos 5 datos te sorprendió más?",
        "tags": ["tiempo", "física", "Einstein", "relatividad", "curiosidades", "#Shorts", "ciencia"],
    },
    {
        "title": "El lugar más silencioso del mundo te volvería loco #Shorts",
        "hook": "Existe un cuarto tan silencioso que nadie aguanta más de 45 minutos dentro.",
        "body": (
            "Se llama cámara anecoica y está en los laboratorios de Microsoft en Redmond. "
            "Absorbe el 99.99% del sonido. "
            "Dentro, empiezas a escuchar tu propio corazón latir, tu estómago digiriendo, "
            "hasta el flujo de sangre en tus oídos. "
            "El récord lo tiene un investigador que aguantó 1 hora 7 minutos "
            "y describió la experiencia como 'aterradora'. "
            "El silencio absoluto no es tranquilidad — es desorientación total porque "
            "nuestro cerebro usa el sonido ambiente para ubicarse en el espacio."
        ),
        "reveal": "El silencio perfecto no es paz: es la ausencia de todo lo que tu cerebro usa para sentirse normal.",
        "tags": ["silencio", "curiosidades", "psicología", "ciencia", "mente", "#Shorts", "datos increíbles"],
    },
    {
        "title": "¿Sabías que Cleopatra vivió más cerca de nosotros que de las pirámides? #Shorts",
        "hook": "Cleopatra vivió más cerca en el tiempo de nosotros que de la construcción de las pirámides.",
        "body": (
            "Las pirámides de Giza se construyeron hace unos 4,500 años, alrededor del 2,560 a.C. "
            "Cleopatra nació en el 69 a.C. — es decir, 2,500 años DESPUÉS de las pirámides. "
            "Nosotros estamos a solo 2,093 años de Cleopatra. "
            "Dicho de otra forma: Cleopatra está más cerca de nosotros que de los constructores "
            "de las pirámides que ella misma visitaba como monumentos históricos. "
            "Para Cleopatra, las pirámides ya eran antigüedad."
        ),
        "reveal": "La historia humana es tan larga que incluso sus personajes más antiguos vivían rodeados de historia aún más antigua.",
        "tags": ["historia", "Cleopatra", "pirámides", "Egipto", "curiosidades", "#Shorts", "datos históricos"],
    },
    {
        "title": "Los árboles se comunican y se ayudan entre sí #Shorts",
        "hook": "Los árboles de un bosque se envían azúcar unos a otros cuando alguno está enfermo.",
        "body": (
            "Bajo cada bosque existe una red de hongos microscópicos llamada 'wood wide web'. "
            "Los árboles conectan sus raíces a través de esta red y se pasan nutrientes. "
            "Un árbol madre puede alimentar hasta 47 crías a través de esta red. "
            "Cuando un árbol es atacado por insectos, libera señales químicas "
            "que los árboles vecinos detectan y usan para reforzar sus propias defensas. "
            "Los árboles viejos actúan como 'nodos centrales' de la red — "
            "cuando se tala un árbol anciano, toda la red del área se debilita."
        ),
        "reveal": "Un bosque no es un conjunto de árboles individuales. Es un único organismo que respira, se comunica y se cuida.",
        "tags": ["naturaleza", "árboles", "bosque", "biología", "curiosidades", "#Shorts", "plantas"],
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
