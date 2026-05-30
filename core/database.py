import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv
import os

load_dotenv()

_pool = pooling.MySQLConnectionPool(
    pool_name="sgp_pool",
    pool_size=5,
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", 3306)),
    database=os.getenv("DB_NAME", "sgp"),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    charset="utf8mb4",
    autocommit=True,
)

def get_db():
    conn = _pool.get_connection()
    try:
        yield conn
    finally:
        conn.close()
