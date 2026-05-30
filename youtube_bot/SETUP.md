# Configuración YouTube Shorts Bot

## Paso 1 — Instalar dependencias

```bash
pip install -r requirements.txt
```

## Paso 2 — Crear credenciales en Google Cloud

1. Ve a https://console.cloud.google.com/
2. Crea un proyecto nuevo (ej: "youtube-shorts-bot")
3. En el menú lateral: **APIs y servicios → Biblioteca**
4. Busca **YouTube Data API v3** → Habilitar
5. Ve a **APIs y servicios → Credenciales**
6. Clic en **Crear credenciales → ID de cliente OAuth 2.0**
7. Tipo de aplicación: **Aplicación de escritorio**
8. Descarga el archivo JSON y renómbralo a `client_secrets.json`
9. Colócalo en la carpeta `youtube_bot/`

Para la API Key pública (solo lectura/análisis):
1. En **Credenciales** → **Crear credenciales → Clave de API**
2. Copia esa clave — la usarás con `--api-key`

## Paso 3 — Analizar canales en explosión

```bash
cd youtube_bot
python main.py analyze --api-key TU_API_KEY_AQUI
```

Esto busca canales de curiosidades que están creciendo rápidamente
y guarda el reporte en `reports/analysis_FECHA.json`

## Paso 4 — Generar guión

```bash
python main.py script
```

Genera un guión original basado en los patrones de los canales exitosos.
El guión se guarda en `scripts/script_FECHA.json`

Opcional: agrega tu clave de Claude API en `config.py`:
```python
ANTHROPIC_API_KEY = "sk-ant-..."
```
Esto genera guiones mucho mejores usando IA.

## Paso 5 — Subir tu video

1. Graba/crea tu Short (máx 60 segundos, formato vertical 9:16)
2. Coloca el archivo en la carpeta `videos_to_upload/`
3. Crea un archivo .json con el mismo nombre:
   ```json
   {
     "title": "¿Sabías que el océano tiene colores? #Shorts",
     "description": "Hoy te cuento el dato más sorprendente sobre el océano.",
     "tags": ["curiosidades", "océano", "datos curiosos", "#Shorts"]
   }
   ```
4. Ejecuta:
   ```bash
   python main.py upload
   ```
   La primera vez abrirá el navegador para que te autentiques con tu cuenta YouTube.

## Paso 6 — Automatizar subida diaria

### Opción A: Proceso continuo (ideal si tienes un servidor)
```bash
python main.py scheduler
```

### Opción B: Cron (Linux/Mac)
Agrega al crontab (`crontab -e`):
```
0 9 * * * cd /ruta/a/youtube_bot && python main.py upload
```
Esto sube un video todos los días a las 9:00 AM.

### Opción C: Task Scheduler (Windows)
Crea una tarea que ejecute `python main.py upload` cada día.

## Flujo completo (modo express)

```bash
# Analiza Y genera guión en un solo comando:
python main.py full --api-key TU_KEY

# Luego, cuando tengas el video listo:
python main.py upload
```

## Estructura de carpetas

```
youtube_bot/
├── main.py              ← punto de entrada
├── analyzer.py          ← analiza canales YouTube
├── script_generator.py  ← genera guiones originales
├── uploader.py          ← sube videos a YouTube
├── config.py            ← EDITA ESTO con tus claves
├── requirements.txt
├── client_secrets.json  ← descarga desde Google Cloud (no subir a git)
├── token.pickle         ← generado automáticamente (no subir a git)
├── reports/             ← reportes de análisis
├── scripts/             ← guiones generados
└── videos_to_upload/    ← pon aquí tus .mp4 listos
    └── uploaded/        ← aquí van después de subirse
```
