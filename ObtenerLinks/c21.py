from playwright.sync_api import sync_playwright
import time
import random


def obtener_links_century21_final(total_paginas=8):
    links_recolectados = []

    # --- CAMBIO AQUÍ: Nueva URL Base para Departamentos y Condominios ---
    base_url = "https://c21.com.bo/v/resultados/tipo_casa-en-condominio-o-departamento/operacion_venta/en-pais_bolivia/en-estado_santa-cruz"

    print(f"--- Iniciando Rastreo de Century21 (Deptos/Condominios) - {total_paginas} páginas ---")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        for i in range(1, total_paginas + 1):
            # Lógica de URL Correcta:
            # Pág 1: .../en-estado_santa-cruz
            # Pág 2: .../en-estado_santa-cruz/pagina_2
            if i == 1:
                url_actual = base_url
            else:
                url_actual = f"{base_url}/pagina_{i}"

            print(f"\n>>> Procesando Página {i}: {url_actual}")

            try:
                page.goto(url_actual, timeout=60000)

                try:
                    # Esperamos que cargue cualquier enlace
                    page.wait_for_selector('a', timeout=10000)
                except:
                    print("    ! Alerta: Tiempo de espera agotado, intentando extraer...")

                time.sleep(3)

                # Extracción
                todos_los_hrefs = page.eval_on_selector_all('a', 'elements => elements.map(el => el.href)')

                nuevos_en_esta_pag = 0
                for link in todos_los_hrefs:
                    if "c21.com.bo" in link and ("/p/" in link or "/propiedad/" in link):
                        if link not in links_recolectados and len(link) > 35:
                            links_recolectados.append(link)
                            nuevos_en_esta_pag += 1

                print(f"    -> Encontrados {nuevos_en_esta_pag} inmuebles nuevos.")

                time.sleep(random.uniform(2, 4))

            except Exception as e:
                print(f"    ❌ Error en página {i}: {e}")

        browser.close()

    print(f"\n--- FIN DEL PROCESO ---")
    print(f"Total recolectado: {len(links_recolectados)}")
    return links_recolectados


# --- EJECUCIÓN ---
# Te sugiero guardar esto en un archivo DIFERENTE para no mezclarlo con las casas normales todavía
links_c21 = obtener_links_century21_final(total_paginas=8)

nombre_archivo = "century21_links_deptos.txt"
with open(nombre_archivo, "w", encoding="utf-8") as f:
    for link in links_c21:
        f.write(link + "\n")

print(f"Enlaces guardados en '{nombre_archivo}'")