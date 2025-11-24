from playwright.sync_api import sync_playwright
import csv
import time
import random
import os

ARCHIVO_LINKS = "century21_links_deptos.txt"
ARCHIVO_CSV = "datos_century21_rapido_v1.csv"


# Bloqueo de recursos pesados para velocidad
def bloquear_pesados(route):
    if route.request.resource_type in ["image", "stylesheet", "font", "media", "other"]:
        route.abort()
    else:
        route.continue_()


def extraer_c21_inteligente():
    urls_ya_procesadas = set()
    archivo_existe = os.path.isfile(ARCHIVO_CSV)

    # 1. LEER PROGRESO ANTERIOR
    if archivo_existe:
        with open(ARCHIVO_CSV, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader, None)
            for row in reader:
                if row:
                    urls_ya_procesadas.add(row[0])
        print(f"--- RESUMIENDO C21: Ya tienes {len(urls_ya_procesadas)} propiedades. ---")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # Activar Modo Turbo
        page.route("**/*", bloquear_pesados)

        # 2. PREPARAR CSV (APPEND MODE)
        with open(ARCHIVO_CSV, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)

            # Escribir cabecera solo si es archivo nuevo
            if not archivo_existe:
                # Agregamos columnas específicas para la ficha técnica rápida
                writer.writerow(["URL", "Titulo", "Ubicacion", "Precio", "Descripcion", "Datos_Rapidos",
                                 "Caracteristicas_Detalladas"])

            # Cargar links
            try:
                with open(ARCHIVO_LINKS, "r") as f:
                    todos_los_links = [line.strip() for line in f if line.strip()]
            except FileNotFoundError:
                print("No encuentro el archivo de links.")
                return

            links_pendientes = [link for link in todos_los_links if link not in urls_ya_procesadas]

            print(f"--- Total links: {len(todos_los_links)} | Faltan: {len(links_pendientes)} ---")

            for i, url in enumerate(links_pendientes):
                print(f"[{i + 1}/{len(links_pendientes)}] Procesando...", end="\r")

                try:
                    page.goto(url, timeout=30000)

                    # Esperamos algo clave: el precio o el título
                    try:
                        page.wait_for_selector('h1', timeout=5000)
                    except:
                        pass

                    # --- EXTRACCIÓN ---

                    # A) Título (Suele ser h1 con clase card-title o similar)
                    titulo = page.locator('h1').first.inner_text().strip() if page.locator('h1').count() > 0 else "N/A"

                    # B) Ubicación (A veces está en un span o p cercano al título)
                    # En C21 suele estar debajo del título o en la descripción corta.
                    # Buscamos un elemento con clase 'card-subtitle' o texto cerca.
                    # En tu imagen se ve "Venta de Casa en Norte..." como subtitulo o texto muted
                    ubicacion = "N/A"
                    if page.locator('h6').count() > 0:  # En tu imagen se ve h6 para subtitulos
                        ubicacion = page.locator('h6').first.inner_text().strip()

                    # C) Precio (En tu imagen se ve grande: 294.815 USD)
                    # El inspector mostraba un h5 o div con font-size grande (fs-1)
                    precio = "0"
                    # Intentamos buscar por símbolo de moneda o clase específica
                    try:
                        # Buscamos elemento que contenga USD o BOB y sea un encabezado
                        precio_el = page.locator('text=/USD|BOB|\\$us/i').locator(
                            'xpath=ancestor-or-self::*[contains(@class, "fw-bold")]').first
                        if precio_el.count() > 0:
                            precio = precio_el.inner_text().strip()
                        else:
                            # Plan B: buscar la clase .text-primary que suele tener el precio
                            precio = page.locator('.text-primary.fw-bold').first.inner_text().strip()
                    except:
                        precio = "No detectado"

                    # D) Descripción (La etiqueta específica p.text-muted con pre-wrap)
                    descripcion = ""
                    # Selector CSS basado en tu imagen 1
                    desc_el = page.locator('p.text-muted[style*="pre-wrap"]')
                    if desc_el.count() > 0:
                        descripcion = desc_el.first.inner_text().replace("\n", " || ")

                    # E) Datos Rápidos (La fila azul/gris de tu imagen 1: Terreno, Baños...)
                    # Selector: div.row.fw-bold.my-4 > div (las columnas)
                    datos_rapidos = []
                    grid_items = page.locator('div.row.fw-bold.my-4 > div').all()
                    for item in grid_items:
                        txt = item.inner_text().replace("\n", " ")
                        if txt:
                            datos_rapidos.append(txt)
                    datos_rapidos_str = " | ".join(datos_rapidos)

                    # F) Características Detalladas (Checklist de imagen 2)
                    # Selector: div.col-sm-12.col-md-6.my-1
                    caracteristicas = []
                    lista_items = page.locator('div.col-sm-12.col-md-6.my-1').all()
                    for item in lista_items:
                        # A veces tienen icono y texto, sacamos todo el texto
                        txt = item.inner_text().strip()
                        if txt:
                            caracteristicas.append(txt)
                    caracteristicas_str = " | ".join(caracteristicas)

                    # --- GUARDAR ---
                    writer.writerow(
                        [url, titulo, ubicacion, precio, descripcion, datos_rapidos_str, caracteristicas_str])
                    file.flush()

                except Exception as e:
                    # print(f"Error en {url}: {e}")
                    pass

                time.sleep(random.uniform(0.5, 1.5))

        browser.close()

    print(f"\n\n¡C21 Terminado! Revisa '{ARCHIVO_CSV}'")


extraer_c21_inteligente()