import gradio as gr
from fastapi import FastAPI
import uvicorn
import os
import shutil
import datetime
import glob
from google import genai
from PIL import Image
import site
from dotenv import load_dotenv

load_dotenv()


# Inyectar las DLLs de CUDA 12 para faster-whisper (CTranslate2) antes de importarlo
try:
    for sp in site.getsitepackages():
        nvidia_dir = os.path.join(sp, "nvidia")
        if os.path.exists(nvidia_dir):
            cublas = os.path.join(nvidia_dir, "cublas", "bin")
            cudnn = os.path.join(nvidia_dir, "cudnn", "bin")
            if os.path.exists(cublas):
                os.add_dll_directory(cublas)
                os.environ["PATH"] = cublas + os.pathsep + os.environ.get("PATH", "")
            if os.path.exists(cudnn):
                os.add_dll_directory(cudnn)
                os.environ["PATH"] = cudnn + os.pathsep + os.environ.get("PATH", "")
            break
except Exception as e:
    print(f"Error inyectando CUDA: {e}")

from faster_whisper import WhisperModel
from google.antigravity import Agent, LocalAgentConfig

# Directorios de trabajo
os.makedirs("pendientes", exist_ok=True)
os.makedirs("procesados", exist_ok=True)
os.makedirs("resumenes", exist_ok=True)

def get_dia_semana():
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    return dias[datetime.datetime.now().weekday()]

def identify_class_from_schedule():
    # Buscar cualquier imagen en la raíz del proyecto
    images = glob.glob("*.png") + glob.glob("*.jpg")
    if not images:
        return "Clase_Desconocida"
        
    image_path = images[0]
    dia = get_dia_semana()
    hora = datetime.datetime.now().strftime("%H:%M")
    
    try:
        # Usa el SDK de Gemini para analizar la imagen de forma multimodal
        client = genai.Client()
        img = Image.open(image_path)
        prompt = f"Hoy es {dia} y son las {hora}. Basándote ESTRICTAMENTE en esta imagen de horario académico, ¿qué asignatura está transcurriendo AHORA MISMO? Devuelve ÚNICAMENTE el nombre corto de la asignatura usando barras bajas en lugar de espacios (ejemplo: Estructura_de_Computadores). Si a esta hora no hay clase o está vacío, devuelve 'Sin_Clase'. No des explicaciones."
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[img, prompt]
        )
        
        subject = response.text.strip().replace(" ", "_").replace('"', '')
        return subject
    except Exception as e:
        print(f"Error analizando el horario: {e}")
        return "Clase_Desconocida"

def save_recording(audio_filepath):
    if not audio_filepath:
        return "⚠️ No se ha grabado ningún audio."
        
    print("Analizando horario para etiquetar la clase...")
    subject = identify_class_from_schedule()
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    new_filename = f"{timestamp}_{subject}.wav"
    
    dest_path = os.path.join("pendientes", new_filename)
    shutil.copy(audio_filepath, dest_path)
    return f"✅ ¡Guardado con éxito!\nArchivo: {new_filename}\nYa puedes cerrar esta pestaña, el servidor se apagará solo."

def list_pending():
    archivos = glob.glob("pendientes/*.wav")
    return "\n".join(os.path.basename(f) for f in archivos) if archivos else "No hay audios pendientes."

async def process_pending():
    pending_files = glob.glob("pendientes/*.wav")
    if not pending_files:
        yield "No hay audios pendientes de procesar."
        return
        
    yield f"🚀 Iniciando procesamiento de {len(pending_files)} audios...\nCargando 'faster-whisper' en la RTX 5070 (esto toma unos segundos)..."
    
    # Cargamos el modelo una única vez
    model = WhisperModel("large-v3", device="cuda", compute_type="float16")
    
    log = ""
    for file in pending_files:
        filename = os.path.basename(file)
        log += f"\n\n========================================\nProcesando: {filename}\n========================================\n"
        yield log + "⏳ Transcribiendo audio con GPU..."
        
        segments, info = model.transcribe(file, beam_size=5)
        transcript = ""
        for segment in segments:
            transcript += segment.text + " "
            
        yield log + f"✅ Transcripción completada ({len(transcript)} caracteres).\n🧠 Generando resumen estructurado con AGY..."
        
        prompt = f"""
        Eres un asistente experto en tomar apuntes universitarios estructurados.
        A continuación, te proporciono la transcripción de una clase académica, generada automáticamente (puede haber errores fonéticos).
        Tu tarea es:
        1. Identificar el tema principal.
        2. Limpiar el ruido verbal (muletillas, interrupciones).
        3. Redactar un resumen exhaustivo y bien estructurado en Markdown (con # H1, ## H2, viñetas, etc.).
        
        Transcripción: {transcript}
        """
        
        config = LocalAgentConfig(system_instructions="Eres el asistente perfecto para estudiantes universitarios.")
        summary = ""
        async with Agent(config) as agent:
            response = await agent.chat(prompt)
            async for token in response:
                summary += token
                
        # Guardar el resumen
        sum_name = filename.replace(".wav", "_Resumen.md")
        sum_path = os.path.join("resumenes", sum_name)
        with open(sum_path, "w", encoding="utf-8") as f:
            f.write(summary)
            
        # Mover el audio original a procesados
        shutil.move(file, os.path.join("procesados", filename))
        
        log += f"💾 ¡Resumen guardado exitosamente en la carpeta 'resumenes' como {sum_name}!"
        yield log

    yield log + "\n\n🎉 ¡Todos los audios pendientes han sido procesados!"

# --- INTERFAZ GRADIO ---
# El JS inyectado enviará una señal a /shutdown al cerrar la pestaña.
custom_js = """
window.addEventListener('beforeunload', function (e) {
    navigator.sendBeacon('/shutdown');
});
"""

with gr.Blocks(title="ATENEA", theme=gr.themes.Monochrome(), js=custom_js) as demo:
    gr.Markdown("# 🦉 ATENEA - Sistema de Clases Inteligente")
    
    with gr.Tab("🎙️ Grabar en Clase"):
        gr.Markdown("Graba la clase directamente. Al guardar, ATENEA mirará tu horario y nombrará el archivo automáticamente.")
        audio_in = gr.Audio(sources=["microphone"], type="filepath", label="Micrófono de Clase")
        btn_save = gr.Button("Guardar Grabación (Sin procesar)", variant="primary")
        out_save = gr.Textbox(label="Estado", lines=3)
        btn_save.click(save_recording, inputs=[audio_in], outputs=[out_save])
        
    with gr.Tab("🏠 Procesar en Casa"):
        gr.Markdown("Usa toda la potencia de tu RTX 5070 para transcribir y resumir las clases pendientes.")
        with gr.Row():
            btn_refresh = gr.Button("Refrescar Lista")
            list_box = gr.Textbox(label="Archivos Pendientes", lines=4)
            btn_refresh.click(list_pending, outputs=[list_box])
            
        btn_process = gr.Button("🚀 Transcribir y Resumir Pendientes", variant="primary")
        out_process = gr.Textbox(label="Progreso en Tiempo Real", lines=15)
        btn_process.click(process_pending, outputs=[out_process])


# --- SERVIDOR FASTAPI ---
app = FastAPI()
app = gr.mount_gradio_app(app, demo, path="/")

@app.post("/shutdown")
def shutdown():
    print("\n[ATENEA] Pestaña cerrada. Suicidando proceso para liberar VRAM...")
    os._exit(0)

if __name__ == "__main__":
    print("Iniciando Interfaz Pesada de ATENEA en Puerto 8101...")
    uvicorn.run(app, host="127.0.0.1", port=8101)
