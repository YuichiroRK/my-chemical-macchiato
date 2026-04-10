"""
My Chemical Macchiato — API del abismo.
"Nadie nos entiende... pero sí tenemos buen café."
"""

import random
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# ──────────────────────────────────────────────
#  Configuración
# ──────────────────────────────────────────────
DB_PATH = Path(__file__).parent / "macchiato.db"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="My Chemical Macchiato API",
    description="Donde el espresso es tan amargo como la existencia.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
#  DB helpers
# ──────────────────────────────────────────────
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS menu (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                calorias INTEGER,
                precio REAL NOT NULL,
                nivel_angustia INTEGER DEFAULT 5 CHECK(nivel_angustia BETWEEN 1 AND 10)
            );

            CREATE TABLE IF NOT EXISTS dialogos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                texto TEXT NOT NULL,
                trigger TEXT DEFAULT 'general'
            );
        """)

        # Seed menú
        if conn.execute("SELECT COUNT(*) FROM menu").fetchone()[0] == 0:
            items = [
                ("Helena's Cold Brew", 5, 4.50, 9),
                ("I'm Not Okay-k Latte", 220, 5.00, 10),
                ("Famous Last Espresso", 10, 3.00, 7),
                ("Welcome To The Black Parade Float", 480, 6.50, 8),
                ("Teenagers Matcha", 150, 4.75, 6),
                ("Cemetery Drive Dark Chocolate", 320, 5.50, 9),
                ("Cancer-cino", 90, 3.50, 10),
                ("The Ghost Of Me Frappe", 410, 6.00, 7),
                ("Na Na Na Na Napolitano", 260, 4.25, 5),
                ("Mama, I Just Killed My Diet", 560, 7.00, 8),
            ]
            conn.executemany(
                "INSERT INTO menu (nombre, calorias, precio, nivel_angustia) VALUES (?, ?, ?, ?)",
                items,
            )

        # Seed diálogos
        if conn.execute("SELECT COUNT(*) FROM dialogos").fetchone()[0] == 0:
            dialogos = [
                ("Nadie nos entiende... pero aquí tienes tu pedido.", "pedir"),
                ("Aquí tienes tu cambio. Igual, el dinero es una ilusión capitalista.", "pagar"),
                ("Lupita suspira desde su rincón. Ella también pide un café, pero la vida es injusta.", "general"),
                ("Este espresso es tan amargo como mis ganas de levantarme por las mañanas.", "pedir"),
                ("¿Azúcar? El dulce no puede llenar el vacío interior, pero prueba con dos cucharadas.", "pedir"),
                ("Tu pedido tardará unos minutos. Como la felicidad.", "esperar"),
                ("Gracias por venir. Somos todos islas en un océano de existencia absurda.", "bienvenida"),
                ("Lupita abre un ojo, te mira, vuelve a dormir. Eso es todo lo que mereces hoy.", "general"),
                ("La leche de avena es para los sensibles. Sin juzgar. Bueno, un poco.", "pedir"),
                ("¿Para llevar o para consumir aquí, donde el ambiente es tan oscuro como tu alma?", "pedir"),
                ("Tu hot chocolate viene con un poco de mis lágrimas de barista. Sin cargo extra.", "pedir"),
                ("Cerramos a las 10 PM. O cuando la melancolía sea insoportable.", "cierre"),
                ("¿Tienes tarjeta de fidelidad? Acumula puntos, no amigos. Eso sí puedo ofrecerte.", "general"),
                ("El wifi se llama 'MCRonline' y la contraseña es 'imnotokayi'.", "general"),
                ("Recuerda: Black Parade fue un álbum perfecto. Eso sí importa.", "general"),
            ]
            conn.executemany(
                "INSERT INTO dialogos (texto, trigger) VALUES (?, ?)",
                dialogos,
            )


init_db()

# ──────────────────────────────────────────────
#  Schemas
# ──────────────────────────────────────────────
class MenuItemCreate(BaseModel):
    nombre: str
    calorias: int | None = None
    precio: float
    nivel_angustia: int = Field(default=5, ge=1, le=10)


class MenuItem(MenuItemCreate):
    id: int


class DialogoCreate(BaseModel):
    texto: str
    trigger: str = "general"


class Dialogo(DialogoCreate):
    id: int


# ──────────────────────────────────────────────
#  Endpoints — Menú (CRUD)
# ──────────────────────────────────────────────
@app.get("/menu", response_model=list[MenuItem], tags=["Menú"])
def listar_menu():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM menu ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@app.get("/menu/{item_id}", response_model=MenuItem, tags=["Menú"])
def obtener_item(item_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM menu WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Item no encontrado. Como la felicidad.")
    return dict(row)


@app.post("/menu", response_model=MenuItem, status_code=201, tags=["Menú"])
def crear_item(item: MenuItemCreate):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO menu (nombre, calorias, precio, nivel_angustia) VALUES (?, ?, ?, ?)",
            (item.nombre, item.calorias, item.precio, item.nivel_angustia),
        )
        row = conn.execute("SELECT * FROM menu WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.put("/menu/{item_id}", response_model=MenuItem, tags=["Menú"])
def actualizar_item(item_id: int, item: MenuItemCreate):
    with get_db() as conn:
        conn.execute(
            "UPDATE menu SET nombre=?, calorias=?, precio=?, nivel_angustia=? WHERE id=?",
            (item.nombre, item.calorias, item.precio, item.nivel_angustia, item_id),
        )
        row = conn.execute("SELECT * FROM menu WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Item no encontrado.")
    return dict(row)


@app.delete("/menu/{item_id}", tags=["Menú"])
def eliminar_item(item_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM menu WHERE id = ?", (item_id,))
    return {"message": "Eliminado. Como todas las cosas buenas."}


# ──────────────────────────────────────────────
#  Endpoint especial — Diálogo aleatorio
# ──────────────────────────────────────────────
@app.get("/dialogo/random", response_model=Dialogo, tags=["Diálogos"])
def dialogo_random():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM dialogos").fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="No hay diálogos. El silencio también es válido.")
    return dict(random.choice(rows))


@app.get("/dialogos", response_model=list[Dialogo], tags=["Diálogos"])
def listar_dialogos():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM dialogos ORDER BY id").fetchall()
    return [dict(r) for r in rows]


@app.post("/dialogos", response_model=Dialogo, status_code=201, tags=["Diálogos"])
def crear_dialogo(dialogo: DialogoCreate):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO dialogos (texto, trigger) VALUES (?, ?)",
            (dialogo.texto, dialogo.trigger),
        )
        row = conn.execute("SELECT * FROM dialogos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


# ──────────────────────────────────────────────
#  Servir frontend estático
# ──────────────────────────────────────────────
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def root():
        return FileResponse(STATIC_DIR / "index.html")
