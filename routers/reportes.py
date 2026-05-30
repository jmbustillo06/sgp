from fastapi import APIRouter, Depends, HTTPException
from core.database import get_db
from core.security import require_roles

router = APIRouter(prefix="/api/reportes", tags=["reportes"])

@router.get("/proyecto/{pid}")
def reporte_proyecto(pid: int, db=Depends(get_db),
                     _=Depends(require_roles("admin", "gestor"))):
    cur = db.cursor(dictionary=True)

    # Datos generales del proyecto
    cur.execute("""
        SELECT p.nombre, p.fecha_entrega, p.estado, u.nombre AS responsable
        FROM proyectos p JOIN usuarios u ON u.id = p.responsable_id
        WHERE p.id=%s
    """, (pid,))
    proyecto = cur.fetchone()
    if not proyecto:
        raise HTTPException(404, "Proyecto no encontrado")

    # Conteos por estado
    cur.execute("""
        SELECT
          COUNT(*) AS total,
          SUM(estado='pendiente')   AS pendientes,
          SUM(estado='en_progreso') AS en_progreso,
          SUM(estado='finalizado')  AS finalizadas,
          SUM(estado != 'finalizado' AND fecha_limite < CURDATE()) AS retrasadas
        FROM tareas WHERE proyecto_id=%s
    """, (pid,))
    conteos = cur.fetchone()

    # Promedio de días para cerrar una tarea
    cur.execute("""
        SELECT ROUND(AVG(DATEDIFF(fecha_cierre, creado_en)), 1) AS promedio_dias_cierre
        FROM tareas
        WHERE proyecto_id=%s AND estado='finalizado' AND fecha_cierre IS NOT NULL
    """, (pid,))
    promedio = cur.fetchone()

    return {
        "proyecto": proyecto,
        "metricas": {**conteos, **promedio},
    }

@router.get("/usuario/{uid}")
def reporte_usuario(uid: int, db=Depends(get_db),
                    _=Depends(require_roles("admin", "gestor"))):
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT id, nombre, email, rol FROM usuarios WHERE id=%s", (uid,))
    usuario = cur.fetchone()
    if not usuario:
        raise HTTPException(404, "Usuario no encontrado")

    cur.execute("""
        SELECT
          COUNT(*) AS total_asignadas,
          SUM(estado='finalizado')  AS completadas,
          SUM(estado='en_progreso') AS en_progreso,
          SUM(estado='pendiente')   AS pendientes,
          SUM(estado != 'finalizado' AND fecha_limite < CURDATE()) AS retrasadas,
          ROUND(AVG(DATEDIFF(fecha_cierre, creado_en)), 1) AS promedio_dias_cierre
        FROM tareas WHERE asignado_a=%s
    """, (uid,))
    metricas = cur.fetchone()

    # Últimas 5 tareas
    cur.execute("""
        SELECT t.titulo, t.estado, t.prioridad, t.fecha_limite, p.nombre AS proyecto
        FROM tareas t JOIN proyectos p ON p.id = t.proyecto_id
        WHERE t.asignado_a=%s
        ORDER BY t.creado_en DESC LIMIT 5
    """, (uid,))
    recientes = cur.fetchall()

    return {"usuario": usuario, "metricas": metricas, "tareas_recientes": recientes}

@router.get("/global")
def reporte_global(db=Depends(get_db),
                   _=Depends(require_roles("admin"))):
    cur = db.cursor(dictionary=True)
    cur.execute("""
        SELECT
          (SELECT COUNT(*) FROM proyectos)  AS total_proyectos,
          (SELECT COUNT(*) FROM usuarios)   AS total_usuarios,
          (SELECT COUNT(*) FROM tareas)     AS total_tareas,
          SUM(estado='finalizado')          AS tareas_finalizadas,
          SUM(estado='en_progreso')         AS tareas_en_progreso,
          SUM(estado='pendiente')           AS tareas_pendientes,
          SUM(estado != 'finalizado' AND fecha_limite < CURDATE()) AS tareas_retrasadas
        FROM tareas
    """)
    return cur.fetchone()
