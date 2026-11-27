# 🦉 ATENEA

Asistente de grabación, transcripción local acelerada por GPU y generación automática de resúmenes estructurados para clases y sesiones de audio.

---

## 🏗️ Arquitectura y Flujo

1. **Captura de Audio (`sounddevice` / `soundfile`)**: Grabación continua en `.wav` optimizada para entornos con ruido y distancia al interlocutor.
2. **Transcripción Local (`faster-whisper` `large-v3`)**: Procesamiento Speech-to-Text en local con aceleración **CUDA** (`nvidia-cublas-cu12`, `nvidia-cudnn-cu12`).
3. **Síntesis Inteligente**: Limpieza de ruido verbal y generación de apuntes estructurados en Markdown (`resumenes/`).

### Estructura del Proyecto
```text
atenea/
├── app.py                  # Flujo principal de grabación, transcripción y resumen
├── launcher.py / .bat      # Lanzador local en Windows
├── test_process.py         # Pruebas del pipeline de procesamiento
├── requirements.txt        # Dependencias (faster-whisper, CUDA libs, sounddevice)
├── pendientes/             # Audios pendientes de procesar (ignorado en Git)
├── procesados/             # Audios ya transcritos (ignorado en Git)
└── resumenes/              # Resúmenes generados en Markdown (ignorado en Git)
```

---

## 🛠️ Stack Tecnológico
* **Audio**: `sounddevice`, `soundfile`, `numpy`
* **Speech-to-Text**: `faster-whisper` (`large-v3` sobre CUDA)
* **IA / Configuración**: `google-antigravity`, `python-dotenv`

---

## 🚀 Puesta en Marcha

```bash
# 1. Crear y activar entorno virtual
python -m venv venv
# Windows: venv\Scripts\activate | Linux/Mac: source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar clave en .env (GEMINI_API_KEY=...) y ejecutar
python app.py
```
