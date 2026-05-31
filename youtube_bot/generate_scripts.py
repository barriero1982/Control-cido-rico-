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

# Guiones estilo Angelo Motion + Space Sims — "¿Qué pasaría si...?" escenarios imposibles
# Fórmula con 170M vistas en un solo Short
CURIOSIDADES = [
    {
        "title": "¿Qué pasaría si apagas el Sol durante 1 año? #Shorts",
        "hook": "¿Qué pasaría si alguien apagara el Sol durante exactamente 1 año? El resultado no es lo que imaginas.",
        "body": (
            "Primera hora: la temperatura de la Tierra empieza a caer. "
            "Primer día: -17 grados en la superficie. Las plantas aún viven. "
            "Primera semana: -30 grados. Los océanos empiezan a congelarse por los bordes. "
            "Primer mes: -60 grados. La mayoría de plantas ha muerto. Sin plantas, el oxígeno empieza a agotarse. "
            "Tres meses: los océanos se congelan por completo en superficie. "
            "Pero... el núcleo de la Tierra sigue caliente. "
            "La humanidad sobreviviría bajo tierra, usando energía geotérmica para calentar, "
            "cultivar bajo luz artificial y potabilizar agua del hielo. "
            "Al año, cuando el Sol volviera... "
            "la capa de hielo reflejaría tanta luz que el planeta tardaría décadas en calentarse de nuevo."
        ),
        "reveal": "El mayor peligro no sería el frío. Sería que al volver el Sol, la Tierra ya no sabría cómo absorber su calor. ¿Sobrevivirías tú?",
        "tags": ["sol", "espacio", "qué pasaría si", "ciencia", "curiosidades", "#Shorts", "universo"],
    },
    {
        "title": "¿Qué pasaría si cavases un túnel hasta el otro lado de la Tierra? #Shorts",
        "hook": "¿Qué pasaría si saltaras dentro de un túnel que atraviesa la Tierra de lado a lado?",
        "body": (
            "Primero: el calor. A 10 km de profundidad ya hay 300 grados. "
            "El núcleo externo está a 5,000 grados — el metal está en estado líquido. "
            "Pero imaginemos que el túnel existe y está protegido. "
            "Al saltar, caerías acelerando durante los primeros 21 minutos. "
            "Al pasar el centro de la Tierra, empezarías a desacelerar. "
            "Llegarías al otro lado exactamente a los 42 minutos — con velocidad cero. "
            "Si no te agarras, caerías de vuelta. "
            "Irías y vendrías eternamente como un péndulo humano. "
            "El dato más loco: da igual dónde hagas el túnel — Madrid a Nueva York "
            "o Tokio a Buenos Aires — siempre tardarías exactamente 42 minutos."
        ),
        "reveal": "42 minutos. Siempre. Es física pura. El diámetro de la Tierra no importa porque la gravedad se ajusta exactamente.",
        "tags": ["tierra", "gravedad", "qué pasaría si", "física", "curiosidades", "#Shorts", "ciencia"],
    },
    {
        "title": "¿Qué pasaría si Júpiter fuera una estrella? #Shorts",
        "hook": "¿Qué pasaría si Júpiter se convirtiera en una estrella mañana? La Tierra tendría 2 soles.",
        "body": (
            "Júpiter es el planeta más grande del sistema solar — 318 veces la masa de la Tierra. "
            "Para convertirse en estrella necesitaría ser 80 veces más grande de lo que es. "
            "Pero imaginemos que sucede. "
            "Veríamos una segunda luz en el cielo — más pequeña que el Sol pero visible de día. "
            "Las noches desaparecerían. La Tierra nunca estaría en completa oscuridad. "
            "La temperatura global subiría entre 1 y 3 grados — suficiente para alterar los océanos. "
            "Las mareas serían el doble de intensas. "
            "Las lunas de Júpiter — incluyendo Europa, donde podría haber vida — se evaporarían. "
            "Y el año en la Tierra... seguiría siendo exactamente igual."
        ),
        "reveal": "El Sol es tan masivo que Júpiter estrella apenas cambiaría nuestra órbita. Pero las noches... nunca más volverían.",
        "tags": ["júpiter", "espacio", "estrellas", "qué pasaría si", "curiosidades", "#Shorts", "universo"],
    },
    {
        "title": "¿Qué pasaría si la Luna desapareciera esta noche? #Shorts",
        "hook": "¿Qué pasaría si la Luna desapareciera esta noche? En 24 horas la Tierra sería irreconocible.",
        "body": (
            "Hora 1: las mareas caen al 30% de su potencia normal. "
            "Los ecosistemas costeros que dependen de las mareas colapsan de inmediato. "
            "Semana 1: el eje de la Tierra empieza a tambalearse. "
            "Ahora mismo la Luna lo estabiliza en 23.5 grados. Sin ella, "
            "ese ángulo podría irse hasta 85 grados en miles de años. "
            "Con 85 grados de inclinación: los polos apuntarían directamente al Sol. "
            "Verano en el polo norte significaría 6 meses de luz directa a 70 grados. "
            "Los días se acortarían — sin la Luna frenando la rotación, "
            "dentro de millones de años el día duraría 6 horas. "
            "Y las noches... serían completamente negras. Sin Luna, sin luz reflejada."
        ),
        "reveal": "La Luna no es solo decoración. Es el sistema de estabilización de la Tierra. Sin ella, la vida compleja probablemente nunca habría existido.",
        "tags": ["luna", "espacio", "qué pasaría si", "tierra", "curiosidades", "#Shorts", "ciencia"],
    },
    {
        "title": "¿Qué pasaría si la Tierra girara el doble de rápido? #Shorts",
        "hook": "¿Qué pasaría si la Tierra girara al doble de velocidad? El día duraría 12 horas... pero eso sería lo de menos.",
        "body": (
            "Al doble de velocidad de rotación, la fuerza centrífuga en el ecuador aumentaría. "
            "Pesarías un 0.3% menos — casi imperceptible. "
            "Pero los océanos sí lo notarían: el agua migra hacia el ecuador. "
            "El nivel del mar subiría 90 metros en el ecuador y bajaría en los polos. "
            "Ciudades como Miami, Bangkok o Mumbai quedarían bajo el agua. "
            "Los vientos se dispararían — los huracanes serían permanentes en las costas. "
            "Más velocidad aún: al triple, los océanos formarían un anillo de agua en el ecuador "
            "y los continentes quedarían expuestos en los polos. "
            "Al quíntuple de velocidad... la Tierra empezaría a perder su forma esférica "
            "y en miles de años se desintegraría."
        ),
        "reveal": "La velocidad de rotación actual es exactamente la que permite que exista agua líquida en los lugares donde vivimos. No es casualidad.",
        "tags": ["tierra", "rotación", "qué pasaría si", "física", "curiosidades", "#Shorts", "ciencia"],
    },
    {
        "title": "¿Qué pasaría si un agujero negro se acercara al sistema solar? #Shorts",
        "hook": "¿Qué pasaría si un agujero negro se acercara a nuestro sistema solar? No haría lo que crees.",
        "body": (
            "Primero desmontamos el mito: los agujeros negros no aspiran todo a su alrededor. "
            "Si el Sol se convirtiera en agujero negro ahora mismo, la Tierra seguiría en su órbita. "
            "Pero si uno se acercara desde fuera del sistema solar... "
            "A 1 año luz de distancia: las órbitas de los planetas exteriores empezarían a distorsionarse. "
            "A 6 meses luz: Neptuno y Urano serían expulsados del sistema solar. "
            "A 1 mes luz: la órbita de la Tierra se volvería elíptica e inestable. "
            "Inviernos de -150 grados alternando con veranos de 150 grados. "
            "A 1 semana luz: las mareas gravitacionales estirarían la corteza terrestre. "
            "Volcanes en cada continente de forma simultánea. "
            "No habría tiempo de reacción. No habría lugar adonde ir."
        ),
        "reveal": "El universo tiene agujeros negros errantes moviéndose por la galaxia. La razón por la que no sabemos de ninguno cerca... es porque aún no los hemos detectado.",
        "tags": ["agujero negro", "espacio", "qué pasaría si", "universo", "curiosidades", "#Shorts", "NASA"],
    },
    {
        "title": "¿Qué pasaría si la gravedad de la Tierra se duplicara? #Shorts",
        "hook": "¿Qué pasaría si al despertar mañana la gravedad de la Tierra fuera el doble? Serías aplastado antes del desayuno.",
        "body": (
            "Con gravedad doble, pesarías el doble de inmediato. "
            "Una persona de 70 kg se sentiría de 140 kg. "
            "Caminar sería como cargar a otra persona sobre los hombros. "
            "Los edificios de más de 3 plantas colapsarían — no fueron diseñados para eso. "
            "Los aviones no podrían despegar — necesitarían el doble de empuje. "
            "Los pájaros y los insectos voladores desaparecerían. "
            "La atmósfera se comprimiría y sería más densa — respirar costaría más esfuerzo. "
            "Los árboles no podrían crecer más de 3 metros. "
            "Pero lo más brutal: el corazón humano no está diseñado para bombear sangre "
            "contra el doble de gravedad. "
            "Los infartos se dispararían en las primeras horas."
        ),
        "reveal": "La gravedad actual es exactamente la necesaria para que la vida compleja como la nuestra sea posible. Ni un poco más. Ni un poco menos.",
        "tags": ["gravedad", "tierra", "qué pasaría si", "física", "curiosidades", "#Shorts", "ciencia"],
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
