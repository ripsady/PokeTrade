import time
import requests
import pyodbc

conexion_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=.\SQLEXPRESS;"
    "DATABASE=ECOMMERCE_DB;"
    "Trusted_Connection=yes;"
)

def importar_sets():
    print("Conectando a la base de datos...")
    conn = pyodbc.connect(conexion_str)
    cursor = conn.cursor()
    
    url = "https://api.pokemontcg.io/v2/sets"
    print("Consultando expansiones a la API...")
    
    # Sistema de reintentos por si la API da error 500
    response = None
    for intento in range(1, 6):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                break
            print(f"Intento {intento}: API devolvió estado {response.status_code}. Reintentando en 3 segundos...")
        except requests.exceptions.RequestException as e:
            print(f"Intento {intento}: Error de conexión ({e}). Reintentando...")
        time.sleep(3)
        
    if response and response.status_code == 200:
        data = response.json()
        sets = data.get("data", [])
        
        for s in sets:
            set_id = s.get("id")
            nombre = s.get("name")
            serie = s.get("series")
            total = s.get("total")
            lanzamiento = s.get("releaseDate", None)
            
            images = s.get("images", {})
            simbolo = images.get("symbol")
            logo = images.get("logo")
            
            if not lanzamiento:
                lanzamiento = None

            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM Expansiones WHERE Id = ?)
                INSERT INTO Expansiones (Id, Nombre, Serie, TotalCartas, FechaLanzamiento, SimboloUrl, LogoUrl)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (set_id, set_id, nombre, serie, total, lanzamiento, simbolo, logo))
            
        conn.commit()
        print(f"¡Se han importado {len(sets)} expansiones con éxito!")
    else:
        print("La API sigue dando error después de varios intentos. Probá de nuevo en un ratito.")
        
    cursor.close()
    conn.close()

if __name__ == "__main__":
    importar_sets()