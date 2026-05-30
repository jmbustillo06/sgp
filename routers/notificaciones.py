from fastapi import APIRouter, Depends
from core.database import get_db
from core.security import get_current_user

router = APIRouter(prefix="/api/notificaciones", tags=["notificaciones"])

@router.get("/")
def mis_notificaciones(db=Depends(get_db), current=Depends(get_current_user)):
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT id, mensaje, leida, creada_en
        FROM notificaciones
        WHERE usuario_id=%s
        ORDER BY creada_en DESC LIMIT 20
    """, (current["id"],))
    return cur.fetchall()

@router.put("/{nid}/leer", status_code=204)
def marcar_leida(nid: int, db=Depends(get_db), current=Depends(get_current_user)):
    db.cursor().execute(
        "UPDATE notificaciones SET leida=1 WHERE id=%s AND usuario_id=%s",
        (nid, current["id"])
    )

@router.put("/leer-todas", status_code=204)
def marcar_todas_leidas(db=Depends(get_db), current=Depends(get_current_user)):
    db.cursor().execute(
        "UPDATE notificaciones SET leida=1 WHERE usuario_id=%s",
        (current["id"],)
    )
