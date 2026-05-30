from fastapi import APIRouter, Depends, HTTPException
from core.database import get_db
from core.security import get_current_user, require_roles

router = APIRouter(prefix="/api/usuarios", tags=["usuarios"])

@router.get("/")
def listar_usuarios(db=Depends(get_db), _=Depends(require_roles("admin", "gestor"))):
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, nombre, email, rol, creado_en FROM usuarios ORDER BY nombre")
    return cur.fetchall()

@router.get("/{uid}")
def get_usuario(uid: int, db=Depends(get_db), _=Depends(get_current_user)):
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, nombre, email, rol, creado_en FROM usuarios WHERE id=%s", (uid,))
    u = cur.fetchone()
    if not u:
        raise HTTPException(404, "Usuario no encontrado")
    return u

@router.delete("/{uid}", status_code=204)
def eliminar_usuario(uid: int, db=Depends(get_db), _=Depends(require_roles("admin"))):
    db.cursor().execute("DELETE FROM usuarios WHERE id=%s", (uid,))
