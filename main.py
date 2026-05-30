from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from routers import auth, usuarios, proyectos, tareas, reportes, notificaciones

app = FastAPI(
    title="Sistema de Gestión de Proyectos",
    description="API REST — Backend del TCC",
    version="1.0.0",
)

# ── CORS (permite peticiones desde el frontend en mismo servidor) ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(proyectos.router)
app.include_router(tareas.router)
app.include_router(reportes.router)
app.include_router(notificaciones.router)

# ── Archivos estáticos del frontend ──────────────────────────
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")

@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0"}
