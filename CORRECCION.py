import pandas as pd
import numpy as np
import xgboost as xgb
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# 1. CARGAR DATOS (Usamos el archivo que aún tiene Titulo y URL)
# Necesitamos el archivo original unificado o filtrado, NO el que ya solo tiene números.
try:
    # Intenta cargar el filtrado que tenía texto
    df = pd.read_csv('datos_inmuebles_filtrados.csv')
except:
    # Si no, carga el unificado y filtra rápido
    df = pd.read_csv('datos_inmuebles_unificados.csv')
    df = df[(df['Precio'] >= 30000) & (df['Precio'] <= 300000)]
    patron = 'alquiler|anticretico'
    df = df[~df['URL'].str.contains(patron, case=False)]

# Limpieza de ubicación (necesaria si cargamos el archivo crudo)
def limpiar_ubicacion(t):
    if not isinstance(t, str): return 'Otros'
    t = t.lower()
    if 'urub' in t: return 'Urubó'
    if 'norte' in t or 'equipetrol' in t: return 'Norte'
    if 'sur' in t: return 'Sur'
    if 'oeste' in t: return 'Oeste'
    if 'este' in t: return 'Este'
    if 'centro' in t: return 'Centro'
    return 'Otros'

df['Ubicacion'] = df['Ubicacion'].apply(limpiar_ubicacion)

# --- PASO 1: MINERÍA DE TEXTO (EL SECRETO) ---
# Vamos a crear columnas binarias basadas en palabras clave en el Título o URL

def tiene_keyword(row, keyword):
    texto =str(row['Titulo']) + " " + str(row['URL'])
    return 1 if keyword in texto.lower() else 0

keywords = ['piscina', 'condominio', 'lujo', 'estrenar', 'esquina', 'amoblada', 'suite']

print("Extrayendo palabras clave del texto...")
for kw in keywords:
    df[f'Tiene_{kw.capitalize()}'] = df.apply(lambda row: tiene_keyword(row, kw), axis=1)

# Verificamos cuántas encontró
print(df[[f'Tiene_{kw.capitalize()}' for kw in keywords]].sum())

# --- PASO 2: FEATURE ENGINEERING CLÁSICO ---
df['Ratio_Construccion'] = df['Construccion_m2'] / (df['Terreno_m2'] + 1)
df['M2_por_Dormitorio'] = df['Construccion_m2'] / (df['Dormitorios'] + 1)
df['Banos_por_Dormitorio'] = df['Baños'] / (df['Dormitorios'] + 1)

# One-Hot Ubicación
df_proc = pd.get_dummies(df, columns=['Ubicacion'], prefix='Zona')

# --- PASO 3: SELECCIÓN FINAL DE FEATURES ---
columnas_keywords = [f'Tiene_{kw.capitalize()}' for kw in keywords]
columnas_zonas = [col for col in df_proc.columns if col.startswith('Zona_')]

features = [
    'Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2', 'Garaje',
    'Ratio_Construccion', 'M2_por_Dormitorio', 'Banos_por_Dormitorio'
] + columnas_zonas + columnas_keywords # <--- AQUI AGREGAMOS LAS NUEVAS

X = df_proc[features]
y_log = np.log1p(df_proc['Precio']) # Log Transform

# --- PASO 4: ENTRENAMIENTO XGBOOST ---
X_train, X_test, y_train_log, y_test_log = train_test_split(X, y_log, test_size=0.2, random_state=42)

model = xgb.XGBRegressor(
    n_estimators=1500,      # Más árboles
    learning_rate=0.01,
    max_depth=5,            # Un poco más profundo para captar combinaciones complejas
    subsample=0.6,          # Más aleatoriedad
    colsample_bytree=0.6,
    reg_alpha=0.5,          # Regularización L1
    reg_lambda=1.5,         # Regularización L2
    objective='reg:squarederror',
    random_state=42,
    n_jobs=-1
)

print(f"\nEntrenando con {X_train.shape[0]} datos y {len(features)} variables (incluyendo texto)...")
model.fit(X_train, y_train_log)

# --- PASO 5: EVALUACIÓN ---
y_pred_log = model.predict(X_test)
y_real = np.expm1(y_test_log)
y_pred = np.expm1(y_pred_log)

mae = mean_absolute_error(y_real, y_pred)
rmse = np.sqrt(mean_squared_error(y_real, y_pred))
r2 = r2_score(y_real, y_pred)

print(f"\n--- RESULTADOS CON TEXT MINING ---")
print(f"R2 Score: {r2:.4f}")
print(f"MAE:      ${mae:,.2f}")
print(f"RMSE:     ${rmse:,.2f}")

# Gráfico de importancia para ver si sirvió
plt.figure(figsize=(10, 6))
importances = model.feature_importances_
indices = np.argsort(importances)[::-1][:15] # Top 15
sns.barplot(x=importances[indices], y=np.array(features)[indices], palette='viridis')
plt.title('¿Sirvieron las palabras clave?')
plt.show()