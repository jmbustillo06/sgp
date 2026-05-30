from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
import mysql.connector

from core.database import get_db
from core.security import hash_password, verify_password, create_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

# ── Schemas ─────────────────────────────────────────────────
class RegisterIn(BaseModel):
    nombre: str
    email: EmailStr
    password: str
    rol: str = "colaborador"   # admin | gestor | colaborador

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: dict

# ── Endpoints ────────────────────────────────────────────────
@router.post("/register", status_code=201)
def register(data: RegisterIn, db=Depends(get_db)):
    if data.rol not in ("admin", "gestor", "colaborador"):
        raise HTTPException(400, "Rol inválido")
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id FROM usuarios WHERE email=%s", (data.email,))
    if cur.fetchone():
        raise HTTPException(400, "El correo ya está registrado")
    cur.execute(
        "INSERT INTO usuarios (nombre, email, password, rol) VALUES (%s,%s,%s,%s)",
        (data.nombre, data.email, hash_password(data.password), data.rol)
    )
    return {"msg": "Usuario creado correctamente"}

@router.post("/token", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db=Depends(get_db)):
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM usuarios WHERE email=%s", (form.username,))
    user = cur.fetchone()
    if not user or not verify_password(form.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
        )
    token = create_token({
        "sub": user["email"],
        "id": user["id"],
        "rol": user["rol"],
        "nombre": user["nombre"],
    })
    return {
        "access_token": token,
        "usuario": {"id": user["id"], "nombre": user["nombre"],
                    "email": user["email"], "rol": user["rol"]},
    }

@router.get("/me")
def me(current=Depends(get_current_user)):
    return current
