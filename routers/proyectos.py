from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from core.database import get_db
from core.security import get_current_user, require_roles

router = APIRouter(prefix="/api/proyectos", tags=["proyectos"])

# ── Schemas ─────────────────────────────────────────────────
class ProyectoIn(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    fecha_entrega: Optional[str] = None   # YYYY-MM-DD
    responsable_id: int

class ProyectoUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_entrega: Optional[str] = None
    estado: Optional[str] = None
    responsable_id: Optional[int] = None

# ── Endpoints ────────────────────────────────────────────────
@router.get("/")
def listar_proyectos(db=Depends(get_db), current=Depends(get_current_user)):
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT p.*, u.nombre AS responsable
        FROM proyectos p
        JOIN usuarios u ON u.id = p.responsable_id
        ORDER BY p.creado_en DESC
    """)
    return cur.fetchall()

@router.post("/", status_code=201)
def crear_proyecto(data: ProyectoIn, db=Depends(get_db),
                   current=Depends(require_roles("admin", "gestor"))):
    cur = db.cursor()
    cur.execute(
        "INSERT INTO proyectos (nombre, descripcion, fecha_entrega, responsable_id) "
        "VALUES (%s,%s,%s,%s)",
        (data.nombre, data.descripcion, data.fecha_entrega, data.responsable_id)
    )
    return {"id": cur.lastrowid, "msg": "Proyecto creado"}

@router.get("/{pid}")
def get_proyecto(pid: int, db=Depends(get_db), _=Depends(get_current_user)):
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT p.*, u.nombre AS responsable
        FROM proyectos p
        JOIN usuarios u ON u.id = p.responsable_id
        WHERE p.id=%s
    """, (pid,))
    p = cur.fetchone()
    if not p:
        raise HTTPException(404, "Proyecto no encontrado")
    return p

@router.put("/{pid}")
def actualizar_proyecto(pid: int, data: ProyectoUpdate, db=Depends(get_db),
                        _=Depends(require_roles("admin", "gestor"))):
    campos = {k: v for k, v in data.dict().items() if v is not None}
    if not campos:
        raise HTTPException(400, "Nada que actualizar")
    sets = ", ".join(f"{k}=%s" for k in campos)
    cur = db.cursor()
    cur.execute(f"UPDATE proyectos SET {sets} WHERE id=%s",
                (*campos.values(), pid))
    return {"msg": "Proyecto actualizado"}

@router.delete("/{pid}", status_code=204)
def eliminar_proyecto(pid: int, db=Depends(get_db),
                      _=Depends(require_roles("admin", "gestor"))):
    db.cursor().execute("DELETE FROM proyectos WHERE id=%s", (pid,))
