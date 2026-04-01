# INSTRUCCIONES — Subir el torneo a internet (gratis)

## Opción A: Railway (recomendado, gratis, sin tarjeta)

### Paso 1 — Crea tu cuenta
Ve a: https://railway.app
Regístrate con tu cuenta de GitHub (necesitas tener una cuenta GitHub, es gratis)

### Paso 2 — Crea repositorio en GitHub
1. Ve a https://github.com/new
2. Nombre del repo: torneo-ppt
3. Haz clic en "Create repository"
4. Sube estos 3 archivos: server.py, requirements.txt, Procfile
   (arrastra y suelta los archivos en la página del repo)

### Paso 3 — Conecta a Railway
1. En Railway: clic en "New Project"
2. Elige "Deploy from GitHub repo"
3. Selecciona "torneo-ppt"
4. Railway detecta el Procfile y despliega automáticamente

### Paso 4 — Obtén tu enlace
1. En el dashboard de Railway, ve a tu proyecto
2. Haz clic en "Settings" → "Domains"
3. Clic en "Generate Domain"
4. ¡Listo! Te da un enlace tipo: https://torneo-ppt-xxxx.up.railway.app

### Paso 5 — Comparte
Manda ese enlace por WhatsApp. Cualquiera lo puede abrir desde su celular
o computadora, sin importar su red.

---

## Opción B: Render (también gratis)

1. Ve a https://render.com → "New Web Service"
2. Conecta GitHub y selecciona tu repo
3. En "Start Command" pon:
   gunicorn --worker-class eventlet -w 1 server:app
4. Deploy → te da enlace tipo: https://torneo-ppt.onrender.com

---

## Notas importantes
- El servidor gratuito de Railway/Render se "duerme" después de 15 min sin uso.
  Al primer acceso tarda ~30 segundos en despertar.
- El estado del torneo se reinicia si el servidor se duerme.
- Para torneos largos, inicia el torneo con todos los jugadores ya conectados.
