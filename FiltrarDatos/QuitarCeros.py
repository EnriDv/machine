import pandas as pd

# 1. Cargar el archivo unificado
file_path = 'datos_inmuebles_unificados.csv'
df = pd.read_csv(file_path)

print(f"Filas iniciales: {len(df)}")

# 2. APLICAR FILTROS
# Filtro A: Quitar Dormitorios = 0
df = df[df['Dormitorios'] > 0]

# Filtro B: Quitar Terreno_m2 = 0
df = df[df['Terreno_m2'] > 0]

# Filtro C: Quitar Título = "Aviso terminado"
# Usamos fillna('') por seguridad si hubiera algún título vacío
df = df[df['Titulo'].fillna('') != 'Aviso terminado']

print(f"Filas finales tras limpieza: {len(df)}")

# 3. Guardar archivo final filtrado
output_file = 'datos_inmuebles_filtrados.csv'
df.to_csv(output_file, index=False)

print(f"¡Listo! Archivo guardado: {output_file}")
print(df.head())