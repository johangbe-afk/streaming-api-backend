from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import psycopg2
from psycopg2.extras import RealDictCursor
import os

# --- CONFIGURACIÓN DE BASE DE DATOS ---
DATABASE_URL = "postgresql://postgres.boznwmhcvnyepezgylcj:Proyecto2025@aws-0-us-west-2.pooler.supabase.com:6543/postgres"

app = FastAPI(title="Streaming API Pro")

# Configuración CORS (Para que la App móvil pueda conectarse)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- FUNCIÓN DE CONEXIÓN ---
def get_db_connection():
    try:
        conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
        return conn
    except Exception as e:
        print("❌ Error de conexión DB:", e)
        return None

# --- ENDPOINTS (RUTAS) ---

@app.get("/")
def home():
    return {"status": "online", "mensaje": "API de Streaming v2.0 Funcionando 🚀"}

@app.get("/api/catalogo")
def obtener_catalogo(page: int = 1, limit: int = 20, categoria: str = None):
    """
    Obtiene pelis/series paginadas. 
    Ej: /api/catalogo?page=1&categoria=Anime
    """
    conn = get_db_connection()
    if not conn: raise HTTPException(status_code=500, detail="Error DB")
    cursor = conn.cursor()
    
    offset = (page - 1) * limit
    
    try:
        if categoria and categoria != "Todas":
            query = """
                SELECT id, titulo, imagen, categoria, rating 
                FROM contenidos 
                WHERE categoria = %s 
                ORDER BY fecha_agregado DESC 
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, (categoria, limit, offset))
        else:
            query = """
                SELECT id, titulo, imagen, categoria, rating 
                FROM contenidos 
                ORDER BY fecha_agregado DESC 
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, (limit, offset))
        
        resultados = cursor.fetchall()
        return resultados
    finally:
        cursor.close()
        conn.close()

@app.get("/api/buscar")
def buscar_titulo(q: str):
    """Busca por nombre (ej: /api/buscar?q=Batman)"""
    conn = get_db_connection()
    if not conn: raise HTTPException(status_code=500, detail="Error DB")
    cursor = conn.cursor()
    
    try:
        # Búsqueda insensible a mayúsculas/minúsculas (ILIKE)
        cursor.execute("""
            SELECT id, titulo, imagen, categoria 
            FROM contenidos 
            WHERE titulo ILIKE %s 
            LIMIT 20
        """, (f"%{q}%",))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

@app.get("/api/detalle/{id}")
def obtener_detalle(id: int):
    """Trae TODA la info: Sinopsis + Link de video + Episodios"""
    conn = get_db_connection()
    if not conn: raise HTTPException(status_code=500, detail="Error DB")
    cursor = conn.cursor()
    
    try:
        # 1. Datos principales
        cursor.execute("SELECT * FROM contenidos WHERE id = %s", (id,))
        item = cursor.fetchone()
        
        if not item:
            raise HTTPException(status_code=404, detail="No encontrado")
            
        # 2. Si es serie, buscamos sus episodios
        if item['es_serie']:
            cursor.execute("""
                SELECT temporada, numero_episodio, nombre_episodio, video_episodio 
                FROM episodios 
                WHERE contenido_id = %s 
                ORDER BY temporada ASC, numero_episodio ASC
            """, (id,))
            episodios = cursor.fetchall()
            
            # Organizar episodios por temporada (Estilo Netflix)
            item['temporadas_data'] = {}
            for ep in episodios:
                temp = ep['temporada']
                if temp not in item['temporadas_data']:
                    item['temporadas_data'][temp] = []
                item['temporadas_data'][temp].append(ep)
        
        return item
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)