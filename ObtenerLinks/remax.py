from playwright.sync_api import sync_playwright
import time
import random


def scrapear_multiples_paginas(paginas_a_buscar=3):
    # URL base sin el número final
    base_url = "https://remax.bo/search/casa/santa-cruz-de-la-sierra?page={}"

    todos_los_links = []

    with sync_playwright() as p:
        # headless=False para que veas el proceso. Ponlo en True para que vaya más rápido y sin ventana.
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        print(f"--- Iniciando Scraping de {paginas_a_buscar} páginas ---")

        for i in range(1, paginas_a_buscar + 1):
            url_actual = base_url.format(i)
            print(f"\n--> Procesando Página {i}: {url_actual}")

            try:
                page.goto(url_actual)

                # Esperamos a que carguen las tarjetas (timeout de 15 segundos por si el internet va lento)
                page.wait_for_selector('a[href^="https://remax.bo/propiedad/"]', timeout=15000)

                # Pequeña pausa humana para asegurar que carguen imágenes/scripts secundarios
                time.sleep(2)

                # Extracción
                nuevos_links = page.eval_on_selector_all(
                    'a[href^="https://remax.bo/propiedad/"]',
                    'elements => elements.map(el => el.href)'
                )

                # Agregamos solo los únicos (evitar duplicados)
                contador_nuevos = 0
                for link in nuevos_links:
                    if link not in todos_los_links:
                        todos_los_links.append(link)
                        contador_nuevos += 1

                print(f"    Encontrados {contador_nuevos} links nuevos en esta página.")

            except Exception as e:
                print(f"    Error en la página {i}: {e}")
                # Si falla una página, seguimos con la siguiente
                continue

        browser.close()

    return todos_los_links


# --- EJECUCIÓN ---
# Cambia el 5 por el número de páginas que quieras recorrer
links_totales = scrapear_multiples_paginas(paginas_a_buscar=5)

print(f"\n--- RESUMEN FINAL ---")
print(f"Total de propiedades recolectadas: {len(links_totales)}")

# Guardamos en archivo
with open("remax_links_full.txt", "w") as f:
    for l in links_totales:
        f.write(l + "\n")