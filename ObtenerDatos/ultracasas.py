from playwright.sync_api import sync_playwright
import csv
import time
import random
import os

ARCHIVO_LINKS = "ultracasas_links_final.txt"
ARCHIVO_CSV = "datos_ultracasas_rapido.csv"


def bloquear_pesados(route):
    if route.request.resource_type in ["image", "stylesheet", "font", "media", "other"]:
        route.abort()
    else:
        route.continue_()


def extraer_ultracasas_turbo():
    urls_ya_procesadas = set()
    archivo_existe = os.path.isfile(ARCHIVO_CSV)

    # 1. RESUMIR (Para no repetir trabajo)
    if archivo_existe:
        with open(ARCHIVO_CSV, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader, None)
            for row in reader:
                if row:
                    urls_ya_procesadas.add(row[0])
        print(f"--- RESUMIENDO: Ya tienes {len(urls_ya_procesadas)} casas guardadas. ---")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # MODO TURBO (Sin imágenes)
        page.route("**/*", bloquear_pesados)

        with open(ARCHIVO_CSV, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)

            if not archivo_existe:
                writer.writerow(["URL", "Titulo", "Ubicacion", "Precio_Crudo", "Descripcion", "Caracteristicas"])

            try:
                with open(ARCHIVO_LINKS, "r") as f:
                    todos_los_links = [line.strip() for line in f if line.strip()]
            except FileNotFoundError:
                print("No encuentro el archivo de links.")
                return

            links_pendientes = [link for link in todos_los_links if link not in urls_ya_procesadas]

            print(f"--- Total links: {len(todos_los_links)} | Faltan procesar: {len(links_pendientes)} ---")

            for i, url in enumerate(links_pendientes):
                print(f"[{i + 1}/{len(links_pendientes)}] Extrayendo...", end="\r")

                try:
                    page.goto(url, timeout=30000)

                    if "Just a moment" in page.title():
                        print(f"\n⚠️ Bloqueo detectado. Esperando 15s...")
                        time.sleep(15)

                    # Espera dinámica
                    try:
                        page.wait_for_selector('.numeros', timeout=3000)
                    except:
                        pass

                    # --- EXTRACCIÓN ---
                    titulo = page.locator('div.titular h1').first.inner_text() if page.locator(
                        'div.titular h1').count() > 0 else ""
                    ubicacion = page.locator('div.titular h2').first.inner_text() if page.locator(
                        'div.titular h2').count() > 0 else ""

                    # --- NUEVO: EXTRAER CABECERA CON RESUMEN (Dorms, Baños, Garajes) ---
                    # Aquí es donde dice "9 Dormitorios - 4 Baños - 3 Garajes"
                    resumen_cabecera = ""
                    if page.locator('div.titular h3').count() > 0:
                        resumen_cabecera = page.locator('div.titular h3').first.inner_text().strip()
                        resumen_cabecera = resumen_cabecera.replace('\n', ' ')  # Limpiar saltos

                    # --- CORRECCIÓN DEL PRECIO ---
                    precio = "0"
                    if page.locator('.numeros').count() > 0:
                        precio = page.locator('.numeros').first.inner_text().strip()
                        precio = precio.replace('\n', ' ')

                    # Descripción
                    descripcion = ""
                    if page.locator('div.parrafo').count() > 0:
                        descripcion = page.locator('div.parrafo').inner_text().replace("\n", " || ")

                    # Características (Feature List + Resumen Cabecera)
                    features = []

                    # Agregamos el resumen de cabecera primero para que sea fácil de leer
                    if resumen_cabecera:
                        features.append(f"RESUMEN: {resumen_cabecera}")

                    items = page.locator('ul.list-inline.listado-features li').all()
                    for item in items:
                        txt = item.inner_text().replace("\n", ": ")
                        if txt.strip():
                            features.append(txt)

                    features_str = " | ".join(features)

                    writer.writerow([url, titulo, ubicacion, precio, descripcion, features_str])
                    file.flush()

                except Exception as e:
                    pass

                time.sleep(random.uniform(0.5, 1.5))

        browser.close()

    print(f"\n\n¡Terminado! Revisa 'datos_ultracasas_rapido.csv'")


if __name__ == "__main__":
    extraer_ultracasas_turbo()