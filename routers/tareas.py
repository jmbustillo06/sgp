from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from core.database import get_db
from core.security import get_current_user, require_roles

router = APIRouter(prefix="/api/tareas", tags=["tareas"])

ESTADOS_VALIDOS = ("pendiente", "en_progreso", "finalizado")

# ── Schemas ─────────────────────────────────────────────────
class TareaIn(BaseModel):
    titulo: str
    descripcion: Optional[str] = None
    prioridad: str = "media"          # alta | media | baja
    fecha_limite: Optional[str] = None
    proyecto_id: int
    asignado_a: Optional[int] = None

class TareaUpdate(BaseModel):
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    prioridad: Optional[str] = None
    fecha_limite: Optional[str] = None
    estado: Optional[str] = None
    asignado_a: Optional[int] = None

# ── Endpoints ────────────────────────────────────────────────
@router.get("/proyecto/{pid}")
def tareas_por_proyecto(pid: int, db=Depends(get_db), _=Depends(get_current_user)):
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT t.*, u.nombre AS asignado_nombre
        FROM tareas t
        LEFT JOIN usuarios u ON u.id = t.asignado_a
        WHERE t.proyecto_id=%s
        ORDER BY
          FIELD(t.prioridad,'alta','media','baja'),
          t.fecha_limite ASC
    """, (pid,))
    tareas = cur.fetchall()
    # Agrupar por estado para el tablero Kanban
    kanban = {"pendiente": [], "en_progreso": [], "finalizado": []}
    for t in tareas:
        kanban[t["estado"]].append(t)
    return kanban

@router.post("/", status_code=201)
def crear_tarea(data: TareaIn, db=Depends(get_db),
                current=Depends(get_current_user)):
    if data.prioridad not in ("alta", "media", "baja"):
        raise HTTPException(400, "Prioridad inválida")
    cur = db.cursor()
    cur.execute(
        "INSERT INTO tareas (titulo, descripcion, prioridad, fecha_limite, proyecto_id, asignado_a) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (data.titulo, data.descripcion, data.prioridad,
         data.fecha_limite, data.proyecto_id, data.asignado_a)
    )
    tarea_id = cur.lastrowid
    # Notificar al usuario asignado
    if data.asignado_a:
        _notificar(db, data.asignado_a,
                   f"Se te asignó la tarea «{data.titulo}»")
    return {"id": tarea_id, "msg": "Tarea creada"}

@router.get("/{tid}")
def get_tarea(tid: int, db=Depends(get_db), _=Depends(get_current_user)):
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT t.*, u.nombre AS asignado_nombre
        FROM tareas t LEFT JOIN usuarios u ON u.id = t.asignado_a
        WHERE t.id=%s
    """, (tid,))
    t = cur.fetchone()
    if not t:
        raise HTTPException(404, "Tarea no encontrada")
    return t

@router.put("/{tid}")
def actualizar_tarea(tid: int, data: TareaUpdate, db=Depends(get_db),
                     current=Depends(get_current_user)):
    campos = {k: v for k, v in data.dict().items() if v is not None}
    if not campos:
        raise HTTPException(400, "Nada que actualizar")

    # Si el estado cambia a finalizado, registrar fecha de cierre
    if campos.get("estado") == "finalizado":
        campos["fecha_cierre"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    if "estado" in campos and campos["estado"] not in ESTADOS_VALIDOS:
        raise HTTPException(400, "Estado inválido")

    sets = ", ".join(f"{k}=%s" for k in campos)
    cur = db.cursor(dictionary=True)
    cur.execute(f"UPDATE tareas SET {sets} WHERE id=%s",
                (*campos.values(), tid))

    # Notificar si se reasignó
    if "asignado_a" in campos and campos["asignado_a"]:
        cur.execute("SELECT titulo FROM tareas WHERE id=%s", (tid,))
        row = cur.fetchone()
        if row:
            _notificar(db, campos["asignado_a"],
                       f"Se te reasignó la tarea «{row['titulo']}»")
    return {"msg": "Tarea actualizada"}

@router.delete("/{tid}", status_code=204)
def eliminar_tarea(tid: int, db=Depends(get_db),
                   _=Depends(require_roles("admin", "gestor"))):
    db.cursor().execute("DELETE FROM tareas WHERE id=%s", (tid,))

# ── Helper interno ───────────────────────────────────────────
def _notificar(db, usuario_id: int, mensaje: str):
    db.cursor().execute(
        "INSERT INTO notificaciones (usuario_id, mensaje) VALUES (%s,%s)",
        (usuario_id, mensaje)
    )
