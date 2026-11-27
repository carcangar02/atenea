import sys
sys.stdout = open("launcher_out.log", "w", encoding="utf-8")
sys.stderr = open("launcher_err.log", "w", encoding="utf-8")
from http.server import BaseHTTPRequestHandler, HTTPServer
import subprocess
import urllib.request
import time
import os

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>ATENEA Launcher</title>
    <meta http-equiv="refresh" content="2">
    <meta charset="utf-8">
    <style>
        body { background: #000; color: #fff; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; display: flex; flex-direction: column; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .loader { border: 4px solid #333; border-top: 4px solid #3498db; border-radius: 50%; width: 50px; height: 50px; animation: spin 1s linear infinite; margin-bottom: 20px; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        h1 { margin: 0; font-weight: 300; }
        p { color: #aaa; }
    </style>
</head>
<body>
    <div class="loader"></div>
    <h1>Despertando a ATENEA...</h1>
    <p>Cargando IA en la RTX 5070, por favor espera.</p>
</body>
</html>
"""

class LauncherHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Intentar conectar con el servidor pesado en el puerto 8101
        try:
            urllib.request.urlopen("http://127.0.0.1:8101/", timeout=0.2)
            # Si responde, redirigimos silenciosamente
            self.send_response(302)
            self.send_header('Location', 'http://localhost:8101/')
            self.end_headers()
        except:
            # Si no responde, mostramos la pantalla de carga e iniciamos el proceso
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode('utf-8'))
            
            # Lanzar el servidor si no hay un lock
            if not os.path.exists("starting.lock"):
                with open("starting.lock", "w") as f:
                    f.write("1")
                    
                print("Iniciando app.py en segundo plano...")
                # Usar python del entorno virtual
                python_exe = os.path.join("venv", "Scripts", "python.exe")
                subprocess.Popen([python_exe, "app.py"], creationflags=subprocess.CREATE_NO_WINDOW)
                
                # Quitar el lock después de unos segundos
                time.sleep(3)
                if os.path.exists("starting.lock"):
                    os.remove("starting.lock")

    def log_message(self, format, *args):
        # Silenciar los logs del launcher para no ensuciar la consola
        pass

import sys
if __name__ == "__main__":
    # Redirigir salidas para que pythonw no crashee por falta de stdout
    sys.stdout = open("launcher_out.log", "w", encoding="utf-8")
    sys.stderr = open("launcher_err.log", "w", encoding="utf-8")
    print("======================================================")
    print(" [ATENEA] CENTINELA ACTIVO (Puerto 8100) ")
    print("======================================================")
    print("El centinela no consume recursos. Esperando conexión...")
    
    if os.path.exists("starting.lock"):
        os.remove("starting.lock")
        
    server = HTTPServer(('127.0.0.1', 8100), LauncherHandler)
    server.serve_forever()
