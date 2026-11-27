import asyncio
import glob
import os
import site
import sys
import traceback
from dotenv import load_dotenv

load_dotenv()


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

try:
    from faster_whisper import WhisperModel
    from google.antigravity import Agent, LocalAgentConfig
except Exception as e:
    print(f"Import error: {e}")
    traceback.print_exc()
    sys.exit(1)

async def process_one():
    try:
        pending_files = glob.glob("pendientes/*.wav")
        if not pending_files:
            print("No hay archivos.")
            return

        file = pending_files[0]
        print(f"Procesando {file}")
        
        print("Cargando modelo...")
        model = WhisperModel("large-v3", device="cuda", compute_type="float16")
        print("Modelo cargado.")
        
        print("Transcribiendo...")
        segments, info = model.transcribe(file, beam_size=5)
        transcript = ""
        for segment in segments:
            transcript += segment.text + " "
            if len(transcript) > 200:
                break
                
        print(f"Transcripción parcial: {transcript[:100]}...")
        
        prompt = f"Resume esto:\n{transcript}"
        print("Llamando a Agent...")
        config = LocalAgentConfig(system_instructions="Eres el asistente perfecto.")
        summary = ""
        async with Agent(config) as agent:
            response = await agent.chat(prompt)
            async for token in response:
                summary += token
                print(token, end="")
                sys.stdout.flush()
        print("\nResumen completado.")
    except Exception as e:
        print(f"Error during processing: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(process_one())
