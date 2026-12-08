import time
import requests
import pyodbc

# Configuración de la conexión a tu SQL Server local
conn_str = r"DRIVER={ODBC Driver 17 for SQL Server};SERVER=.\SQLEXPRESS;DATABASE=ECOMMERCE_DB;Trusted_Connection=yes;"


def poblar_base_datos():
  page = 1
  page_size = 250
  hay_mas_cartas = True

  try:
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    print("¡Conexión exitosa a la base de datos ECOMMERCE_DB!")
  except Exception as e:
    print(f"Error al conectar a la BD: {e}")
    return

  while hay_mas_cartas:
    url = f"https://api.pokemontcg.io/v2/cards?page={page}&pageSize={page_size}"
    headers = {"User-Agent": "PythonScript-TCG"}

    print(f"Consultando página {page}...")
    try:
      response = requests.get(url, headers=headers, timeout=30)

      if response.status_code == 200:
        data = response.json()
        cartas = data.get("data", [])

        if not cartas:
          print("No hay más cartas para descargar.")
          break

        for carta in cartas:
          nombre = carta.get("name", "Sin nombre")
          set_info = carta.get("set", {})
          set_nombre = set_info.get("name", "Set desconocido")
          raro = carta.get("rarity", "Común")
          descripcion = f"{set_nombre} - Rareza: {raro}"

          # Intentar extraer precio de mercado
          precio = 2500.00
          try:
            tcgplayer = carta.get("tcgplayer", {})
            prices = tcgplayer.get("prices", {})
            market = prices.get("holofoil") or prices.get("normal")
            if market and "market" in market:
              precio = float(market["market"]) * 1000
          except:
            pass

          images = carta.get("images", {})
          url_imagen = images.get("large", "")
          stock = 15
          id_categoria = 1

          # Inserción en SQL Server evitando duplicados por nombre/descripción o directo
          sql = """
                    INSERT INTO PRODUCTOS (Nombre, Descripcion, Precio, Stock, UrlImagen, IdCategoria, Activo)
                    VALUES (?, ?, ?, ?, ?, ?, 1)
                """
          try:
            cursor.execute(
                sql,
                (nombre, descripcion, precio, stock, url_imagen, id_categoria),
            )
            conn.commit()
          except Exception as db_err:
            # Si da error por duplicado o similar, lo pasamos por alto
            conn.rollback()

        total_count = data.get("totalCount", 0)
        current_loaded = (page - 1) * page_size + len(cartas)

        if current_loaded >= total_count or len(cartas) < page_size:
          print("¡Se han importado todas las cartas del catálogo universal!")
          hay_mas_cartas = False
        else:
          page += 1
          print(
              "Tanda procesada con éxito. Esperando 5 segundos para la"
              " siguiente..."
          )
          time.sleep(5)  # Pausa de 5 segundos entre tandas para no saturar la API

      elif response.status_code == 500:
        print(
            "⚠️ Error 500 de la API. Esperando 15 segundos para reintentar la"
            " tanda..."
        )
        time.sleep(15)
      else:
        print(f"Error HTTP {response.status_code}. Reintentando en 10s...")
        time.sleep(10)

    except Exception as err:
      print(f"Excepción de red: {err}. Reintentando en 10s...")
      time.sleep(10)

  cursor.close()
  conn.close()
  print("Proceso de población finalizado.")


if __name__ == "__main__":
  poblar_base_datos()