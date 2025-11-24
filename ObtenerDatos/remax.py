from playwright.sync_api import sync_playwright
import csv
import time
import random
import os

ARCHIVO_LINKS = "remax_links_full.txt"
ARCHIVO_CSV = "datos_remax_rapido.csv"


# Bloqueo moderado (dejamos pasar scripts para que cargue el texto dinámico)
def bloquear_solo_imagenes(route):
    if route.request.resource_type in ["image", "media", "font"]:
        route.abort()
    else:
        route.continue_()


def extraer_remax_inteligente():
    urls_ya_procesadas = set()
    archivo_existe = os.path.isfile(ARCHIVO_CSV)

    # 1. Leer progreso previo para no repetir
    if archivo_existe:
        try:
            with open(ARCHIVO_CSV, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader, None)  # Saltar cabecera
                for row in reader:
                    if row:
                        urls_ya_procesadas.add(row[0])  # Asumiendo URL en col 0
            print(f"--- RESUMIENDO REMAX: Ya tienes {len(urls_ya_procesadas)} casas listas. ---")
        except Exception as e:
            print(f"Advertencia al leer CSV existente: {e}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # Aplicar bloqueo moderado
        page.route("**/*", bloquear_solo_imagenes)

        # 2. Abrir archivo en modo append ('a')
        with open(ARCHIVO_CSV, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)

            # Escribir encabezado solo si es archivo nuevo
            if not archivo_existe:
                writer.writerow(["URL", "Titulo", "Ubicacion", "Precio", "Descripcion", "Caracteristicas"])

            # 3. Cargar Links
            try:
                with open(ARCHIVO_LINKS, "r") as f:
                    todos_los_links = [line.strip() for line in f if line.strip()]
            except FileNotFoundError:
                print(f"Error crítico: No existe el archivo de links '{ARCHIVO_LINKS}'")
                return

            # Filtrar pendientes
            links_pendientes = [link for link in todos_los_links if link not in urls_ya_procesadas]
            total_pendientes = len(links_pendientes)

            print(f"--- Total Links: {len(todos_los_links)} | Faltan por procesar: {total_pendientes} ---")

            # 4. Bucle Principal
            for i, url in enumerate(links_pendientes):
                print(f"Procesando [{i + 1}/{total_pendientes}]: {url}", end="\r")

                try:
                    # Timeout de 30s para carga inicial
                    page.goto(url, timeout=30000)

                    # Espera del precio (elemento ancla clave)
                    try:
                        page.wait_for_selector('.text-3xl', timeout=8000)
                    except:
                        pass  # Si falla, intentamos extraer lo que haya

                    # --- EXTRACCIÓN ---

                    # A) Título
                    titulo = "N/A"
                    if page.locator('.text-lg.mb-2').count() > 0:
                        titulo = page.locator('.text-lg.mb-2').first.inner_text().strip()

                    # B) Precio
                    precio = "0"
                    elemento_precio = page.locator('.text-3xl').first
                    if elemento_precio.count() > 0:
                        precio = elemento_precio.inner_text().strip()

                    # C) UBICACIÓN (CORRECCIÓN VECINO)
                    ubicacion = "N/A"
                    try:
                        # Buscamos el párrafo inmediatamente siguiente al precio (.text-3xl)
                        vecino = page.locator('.text-3xl + p').first
                        if vecino.count() > 0:
                            ubicacion = vecino.inner_text().strip()
                        else:
                            # Plan B: Buscar texto que contenga 'Santa Cruz'
                            ubi_alt = page.get_by_text("Santa Cruz de la Sierra").first
                            if ubi_alt.count() > 0:
                                ubicacion = ubi_alt.inner_text().strip()
                    except:
                        pass

                    # D) Descripción
                    descripcion = ""
                    desc_el = page.locator('p[style*="pre-line"]')
                    if desc_el.count() > 0:
                        descripcion = desc_el.first.inner_text().replace("\n", " || ")

                    # E) Características
                    caracteristicas = []
                    # Verificamos si existe el contenedor de características antes de iterar
                    if page.locator('div.grid div.flex.items-center p.text-gray-700').count() > 0:
                        items = page.locator('div.grid div.flex.items-center p.text-gray-700').all()
                        for item in items:
                            txt = item.inner_text().strip()
                            if txt:
                                caracteristicas.append(txt)
                    caracteristicas_str = " | ".join(caracteristicas)

                    # Validación básica antes de guardar
                    if precio == "0" and titulo == "N/A":
                        # Si está vacío, podría ser error de carga o capcha, lo saltamos por ahora
                        pass
                    else:
                        writer.writerow([url, titulo, ubicacion, precio, descripcion, caracteristicas_str])
                        file.flush()  # Guardar inmediatamente en disco

                except Exception as e:
                    # print(f"Error en {url}: {e}") # Descomentar para depurar errores específicos
                    pass

                # Pausa "humana"
                time.sleep(random.uniform(1, 2))

        browser.close()

    print(f"\n\n¡Hecho! Revisa el archivo '{ARCHIVO_CSV}'")


# --- ¡ESTA ES LA LÍNEA QUE FALTABA! ---
if __name__ == "__main__":
    extraer_remax_inteligente()