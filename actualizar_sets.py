import time
import requests
import pyodbc

conexion_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=.\SQLEXPRESS;"
    "DATABASE=ECOMMERCE_DB;"
    "Trusted_Connection=yes;"
)

def actualizar_expansiones_cartas():
    print("Conectando a la base de datos...")
    conn = pyodbc.connect(conexion_str)
    cursor = conn.cursor()
    
    url = "https://api.pokemontcg.io/v2/cards"
    page = 1
    page_size = 250
    
    print("Iniciando actualización de expansiones para las cartas...")
    
    while True:
        params = {"page": page, "pageSize": page_size}
        response = None
        
        # Sistema de reintentos por página para evitar errores 500 de la API
        for intento in range(1, 6):
            try:
                response = requests.get(url, params=params, timeout=15)
                if response.status_code == 200:
                    break
                print(f"Página {page} - Intento {intento}: API devolvió estado {response.status_code}. Reintentando...")
            except requests.exceptions.RequestException as e:
                print(f"Página {page} - Intento {intento}: Error de conexión ({e}). Reintentando...")
            time.sleep(3)
            
        if response and response.status_code == 200:
            data = response.json()
            cards = data.get("data", [])
            
            if not cards:
                break
                
            for card in cards:
                card_id = card.get("id")
                set_info = card.get("set", {})
                set_id = set_info.get("id")
                
                if card_id and set_id:
                    cursor.execute("""
                        UPDATE Productos 
                        SET IdExpansion = ? 
                        WHERE Id = ?
                    """, (set_id, card_id))
            
            conn.commit()
            print(f"¡Página {page} procesada y actualizada con éxito!")
            
            total_count = data.get("totalCount", 0)
            if page * page_size >= total_count:
                break
            page += 1
        else:
            print(f"No se pudo recuperar la página {page} tras varios intentos.")
            break
            
    cursor.close()
    conn.close()
    print("¡Proceso de vinculación de expansiones finalizado!")

if __name__ == "__main__":
    actualizar_expansiones_cartas()