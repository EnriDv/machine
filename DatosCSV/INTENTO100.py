import pandas as pd
import re

# --- CONFIGURACIÓN ---
# Asegúrate de que tus archivos se llamen exactamente así o cambia los nombres aquí:
FILE_REMAX = '../DatosCSV/datos_remax_rapido.csv'
FILE_ULTRA = '../DatosCSV/datos_ultracasas_rapido.csv'
FILE_CENTURY = '../DatosCSV/datos_century21_rapido.csv'
OUTPUT_FILE = '../datos_inmuebles_unificados.csv'

TIPO_CAMBIO = 6.96


# --- 1. FUNCIONES DE LIMPIEZA DE NÚMEROS ---

def parse_num_flexible(n_str):
    """
    Convierte texto a float manejando puntos y comas.
    Ej: "1.200,50" -> 1200.50
    Ej: "1,200.50" -> 1200.50
    Ej: "250" -> 250.0
    """
    if not n_str: return 0.0
    s = str(n_str).strip()
    # Limpieza básica de texto
    clean = s.replace('m2', '').replace('mts', '').replace('USD', '').strip()

    if ',' in clean and '.' in clean:
        if clean.find(',') < clean.find('.'):  # Formato US: 1,200.00
            clean = clean.replace(',', '')
        else:  # Formato ES: 1.200,00
            clean = clean.replace('.', '').replace(',', '.')
    elif ',' in clean:
        # Si solo hay coma, asumimos decimal (ej: superficies 210,50)
        clean = clean.replace(',', '.')

    try:
        return float(clean)
    except:
        return 0.0


# --- 2. FUNCIONES DE LIMPIEZA DE PRECIOS (Específicas por fuente) ---

def clean_price_remax_ultra(price_val):
    """
    Para Remax y Ultracasas.
    Detecta 'Bs' o 'BOB' y divide por 6.96.
    Maneja formato estándar (1,200.00).
    """
    if pd.isna(price_val): return 0.0
    s = str(price_val)

    # Detectar moneda
    is_bs = 'Bs' in s or 'BOB' in s

    # Limpiar para obtener numero (eliminar comas de miles)
    # Ej: "1,200,000" -> "1200000"
    clean_s = s.replace(',', '').replace('$', '').replace('Bs', '').replace('BOB', '').replace('us', '').strip()

    # Extraer primer numero valido encontrado
    match = re.search(r'([\d.]+)', clean_s)
    if not match: return 0.0

    val = float(match.group(1))

    if is_bs:
        return round(val / TIPO_CAMBIO, 2)
    return val


def clean_price_century(price_val):
    """
    Para Century21.
    El formato suele ser "30.172 USD" donde el punto es MILES.
    """
    if pd.isna(price_val): return 0.0
    s = str(price_val).replace(' USD', '').strip()

    # Eliminar puntos (son miles) -> "30.172" se vuelve "30172"
    s = s.replace('.', '')
    # Si hubiera coma decimal -> "30172,50" se vuelve "30172.50"
    s = s.replace(',', '.')

    try:
        return float(s)
    except:
        return 0.0


# --- 3. MOTOR DE EXTRACCIÓN DE DATOS (Texto + Columnas) ---

def extract_features(row, source_type):
    """
    source_type: 'remax', 'ultra', 'century'
    """
    # A. Unificar todo el texto disponible en una sola variable para búsquedas regex
    desc = str(row.get('Descripcion', ''))

    if source_type == 'remax':
        carac = str(row.get('Caracteristicas', ''))
        full_text = desc + " " + carac
        special_col = carac  # Para búsqueda estructurada si hiciera falta

    elif source_type == 'ultra':
        carac = str(row.get('Caracteristicas', ''))
        full_text = desc + " " + carac
        special_col = carac  # Ultracasas tiene datos clave aquí (Terreno: : X)

    elif source_type == 'century':
        datos = str(row.get('Datos_Rapidos', ''))
        carac_det = str(row.get('Caracteristicas_Detalladas', ''))
        full_text = desc + " " + datos + " " + carac_det
        special_col = datos + " " + carac_det  # Century tiene datos aquí (Terreno 300 m2)

    full_text = full_text.lower()
    special_col_lower = special_col.lower()

    # --- EXTRACCIÓN 1: DATOS ESTRUCTURADOS (Prioridad Alta) ---
    terr_expl = 0.0
    const_expl = 0.0

    # Regex flexible para capturar "Terreno: : 250", "Terreno 300", "Construido: 100"
    # Soporta que haya dos puntos dobles, pipes, espacios, etc.

    # Terreno
    t_match = re.search(r'terreno\s*[:|]*\s*[:]*\s*([\d,.]+)', special_col_lower)
    if t_match:
        terr_expl = parse_num_flexible(t_match.group(1))

    # Construcción
    c_match = re.search(r'(?:construc|construido)\w*\s*[:|]*\s*[:]*\s*([\d,.]+)', special_col_lower)
    if c_match:
        const_expl = parse_num_flexible(c_match.group(1))

    # --- EXTRACCIÓN 2: BÚSQUEDA EN TEXTO (Respaldo) ---

    # Dormitorios
    dorms = 0
    dm = re.findall(r'(\d+)\s*(?:dorm|habitac)', full_text)
    if dm: dorms = max([int(x) for x in dm])
    # Century a veces pone "Dormitorios 4" en datos rapidos
    if dorms == 0:
        dm2 = re.search(r'dormitorios\s*[:]*\s*(\d+)', full_text)
        if dm2: dorms = int(dm2.group(1))

    # Baños
    baths = 0
    bm = re.findall(r'(\d+)\s*(?:bañ)', full_text)
    if bm: baths = max([int(x) for x in bm])

    # Inferencia inteligente de baños
    if baths == 0:
        inf = 0
        # Sumar suites (asumiendo 1 baño)
        suites = re.findall(r'(\d+)\s*(?:en suite|suite)', full_text)
        if suites:
            inf += sum([int(x) for x in suites])
        elif "suite" in full_text:
            inf += 1

        if "baño de visita" in full_text or "bano de visita" in full_text: inf += 1
        if "baño compartido" in full_text: inf += 1
        if "baño de servicio" in full_text: inf += 1

        baths = inf

    # Garaje
    garaje = 0
    gm = re.findall(r'(?:garaje|parqueo|cochera|estacionamiento).{0,30}?(\d+)', full_text)
    if gm:
        garaje = max([int(x) for x in gm])
    else:
        # Buscar "2 vehiculos"
        vm = re.findall(r'(\d+)\s*(?:veh[íi]culo|auto|movilidad)', full_text)
        if vm: garaje = max([int(x) for x in vm])

    # Superficies por Regex (si falló el estructurado)
    units_re = r'(?:m²|mts2|mts|mt2|m2)'

    terr_regex = 0.0
    tr_match = re.search(r'terreno\D{0,15}?(\d+(?:[.,]\d+)?)\s*' + units_re, full_text)
    if tr_match: terr_regex = parse_num_flexible(tr_match.group(1))

    const_regex = 0.0
    cr_match = re.search(r'(?:const|cubiert)\D{0,15}?(\d+(?:[.,]\d+)?)\s*' + units_re, full_text)
    if cr_match: const_regex = parse_num_flexible(cr_match.group(1))

    # --- CONSOLIDACIÓN ---
    final_terreno = terr_expl if terr_expl > 0 else terr_regex
    final_construccion = const_expl if const_expl > 0 else const_regex

    # Regla de Oro: Si falta construcción, rellenar con terreno
    if final_construccion == 0.0 and final_terreno > 0.0:
        final_construccion = final_terreno

    return pd.Series([dorms, baths, final_terreno, final_construccion, garaje])


# --- BLOQUE PRINCIPAL DE EJECUCIÓN ---

print("Iniciando unificación...")
dfs_to_concat = []

# 1. PROCESAR REMAX
try:
    print(f"Leyendo {FILE_REMAX}...")
    df_r = pd.read_csv(FILE_REMAX)
    df_r['Precio_USD'] = df_r['Precio'].apply(clean_price_remax_ultra)

    new_cols = df_r.apply(extract_features, axis=1, args=('remax',))
    new_cols.columns = ['Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2', 'Garaje']

    df_r = pd.concat([df_r, new_cols], axis=1)
    # Seleccionar columnas finales
    df_r_final = df_r[
        ['URL', 'Titulo', 'Ubicacion', 'Precio_USD', 'Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2',
         'Garaje']].rename(columns={'Precio_USD': 'Precio'})
    dfs_to_concat.append(df_r_final)
    print(" -> Remax OK")
except FileNotFoundError:
    print(f"ALERTA: No se encontró {FILE_REMAX}")

# 2. PROCESAR ULTRACASAS
try:
    print(f"Leyendo {FILE_ULTRA}...")
    df_u = pd.read_csv(FILE_ULTRA)
    df_u['Precio_USD'] = df_u['Precio_Crudo'].apply(clean_price_remax_ultra)

    new_cols = df_u.apply(extract_features, axis=1, args=('ultra',))
    new_cols.columns = ['Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2', 'Garaje']

    df_u = pd.concat([df_u, new_cols], axis=1)
    df_u_final = df_u[
        ['URL', 'Titulo', 'Ubicacion', 'Precio_USD', 'Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2',
         'Garaje']].rename(columns={'Precio_USD': 'Precio'})
    dfs_to_concat.append(df_u_final)
    print(" -> Ultracasas OK")
except FileNotFoundError:
    print(f"ALERTA: No se encontró {FILE_ULTRA}")

# 3. PROCESAR CENTURY21
try:
    print(f"Leyendo {FILE_CENTURY}...")
    df_c = pd.read_csv(FILE_CENTURY)
    df_c['Precio_USD'] = df_c['Precio'].apply(clean_price_century)

    new_cols = df_c.apply(extract_features, axis=1, args=('century',))
    new_cols.columns = ['Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2', 'Garaje']

    df_c = pd.concat([df_c, new_cols], axis=1)
    df_c_final = df_c[
        ['URL', 'Titulo', 'Ubicacion', 'Precio_USD', 'Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2',
         'Garaje']].rename(columns={'Precio_USD': 'Precio'})
    dfs_to_concat.append(df_c_final)
    print(" -> Century21 OK")
except FileNotFoundError:
    print(f"ALERTA: No se encontró {FILE_CENTURY}")

# 4. UNIR Y GUARDAR
if dfs_to_concat:
    df_master = pd.concat(dfs_to_concat, ignore_index=True)
    df_master.to_csv(OUTPUT_FILE, index=False)
    print("-" * 30)
    print(f"¡PROCESO TERMINADO! Archivo guardado como: {OUTPUT_FILE}")
    print(f"Total de inmuebles: {len(df_master)}")
    print(df_master.head())
else:
    print("No se procesó ningún archivo. Verifica los nombres.")