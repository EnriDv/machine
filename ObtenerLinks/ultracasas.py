from playwright.sync_api import sync_playwright
import time
import random


def obtener_links_ultracasas_final(total_paginas=5):
    links_recolectados = []
    # Usamos el formato estándar de paginación de Ultracasas
    base_url = "https://www.ultracasas.com/buscar/casa-en-venta--en--santa-cruz-de-la-sierra---santa-cruz?page={}"

    print(f"--- Iniciando Misión Ultracasas ({total_paginas} páginas) ---")
    print("⚠️  ATENCIÓN: Si ves un Captcha ('Soy humano'), resuélvelo manualmente.")

    with sync_playwright() as p:
        # User Agent genérico para parecer un Chrome normal
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        for i in range(1, total_paginas + 1):
            url_actual = base_url.format(i)
            print(f"\n>>> Procesando Página {i}: {url_actual}")

            try:
                page.goto(url_actual, timeout=60000)

                # --- DETECCIÓN DE BLOQUEO ---
                titulo = page.title()
                if "Just a moment" in titulo or "Cloudflare" in titulo or "Challenge" in titulo:
                    print("    🛑 ¡BLOQUEO DETECTADO! Pausando 20 segundos...")
                    print("    >>> POR FAVOR, RESUELVE EL CAPTCHA EN LA VENTANA <<<")
                    time.sleep(20)  # Tiempo para que resuelvas el captcha

                # --- SCROLL AUTOMÁTICO (Truco para cargar todo) ---
                print("    Bajando para cargar imágenes (Lazy Loading)...")
                for _ in range(5):
                    page.mouse.wheel(0, 1000)  # Scrolear 1000px hacia abajo
                    time.sleep(0.5)

                # Esperamos un poco después del scroll
                time.sleep(2)

                # --- EXTRACCIÓN ---
                # Buscamos etiquetas 'a' cuyo href contenga '/inmueble/'
                hrefs = page.eval_on_selector_all(
                    'a[href*="/inmueble/"]',
                    'elements => elements.map(el => el.href)'
                )

                nuevos = 0
                for link in hrefs:
                    # Limpieza: A veces el link trae basura al final (?search_id=...)
                    link_limpio = link.split('?')[0]

                    # Filtros de calidad
                    if "ultracasas.com" in link_limpio and link_limpio not in links_recolectados:
                        links_recolectados.append(link_limpio)
                        nuevos += 1

                print(f"    -> Encontrados {nuevos} links válidos.")

                # Pausa para no alertar al sistema
                time.sleep(random.uniform(3, 5))

            except Exception as e:
                print(f"    ❌ Error en página {i}: {e}")

        browser.close()

    print(f"\n--- FIN DE ULTRACASAS ---")
    print(f"Total recolectado: {len(links_recolectados)}")
    return links_recolectados


# --- EJECUCIÓN ---
links_ultra = obtener_links_ultracasas_final(total_paginas=15)  # Prueba con 3 páginas primero

# Guardar
with open("ultracasas_links_final.txt", "w", encoding="utf-8") as f:
    for l in links_ultra:
        f.write(l + "\n")

print("Datos guardados en 'ultracasas_links_final.txt'")