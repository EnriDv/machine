import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

# 1. CARGAR DATOS
df = pd.read_csv('datos_ml_final_ubicacion.csv')

# 2. ONE-HOT ENCODING (Transformar Zona en Números)
# Esto crea Zona_Norte, Zona_Sur, etc. Mantenemos el DataFrame completo por ahora.
df_procesado = pd.get_dummies(df, columns=['Ubicacion'], prefix='Zona')

# 3. DEFINIR QUÉ ENTRA AL MODELO Y QUÉ SE QUEDA FUERA
# Identificadores (Información para ti, NO para el modelo)
cols_meta = ['URL', 'Titulo', 'Precio']

# Features (Información matemática para el modelo)
# Seleccionamos todas las columnas numéricas y las nuevas de Zona
features = [
               'Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2', 'Garaje'
           ] + [col for col in df_procesado.columns if col.startswith('Zona_')]

print(f"Entrenando con estas columnas: {features}")

# Definimos X (Matriz Matemática) e y (Objetivo)
X = df_procesado[features]
y = df_procesado['Precio']

# 4. DIVISIÓN (Train/Test)
# OJO: Aquí dividimos X e y, pero si quisieras rastrear qué URL es cada predicción,
# deberías dividir también el dataframe original usando los mismos índices.
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 5. ENTRENAMIENTO
rf_model = RandomForestRegressor(n_estimators=500, max_depth=15, random_state=42)
rf_model.fit(X_train, y_train)

# 6. EVALUACIÓN
mae = mean_absolute_error(y_test, rf_model.predict(X_test))
print(f"Error Promedio (MAE): ${mae:,.2f}")

# Guardar el modelo
joblib.dump(rf_model, 'modelo_rf_final.pkl')
# IMPORTANTE: Guardar también los nombres de las columnas que usamos,
# para saber en qué orden pedirlas después.
joblib.dump(features, 'columnas_modelo.pkl')

print("-" * 30)
print("COMO USAR ESTE MODELO (APLICACIÓN):")


# --- FUNCIÓN PARA APLICAR EL MODELO ---
def predecir_precio(dorm, banos, terreno, const, garaje, zona_texto):
    # 1. Cargar modelo y columnas
    modelo = joblib.load('modelo_rf_final.pkl')
    cols_modelo = joblib.load('columnas_modelo.pkl')

    # 2. Crear un diccionario con los datos
    data = {
        'Dormitorios': [dorm],
        'Baños': [banos],
        'Terreno_m2': [terreno],
        'Construccion_m2': [const],
        'Garaje': [garaje]
    }

    # 3. Transformar la zona (Manual One-Hot Encoding)
    # Creamos todas las zonas en 0
    posibles_zonas = ['Zona_Norte', 'Zona_Sur', 'Zona_Este', 'Zona_Oeste', 'Zona_Centro', 'Zona_Urubó', 'Zona_Otros']
    for z in posibles_zonas:
        data[z] = [0]

    # Ponemos en 1 la zona correcta
    zona_clave = f"Zona_{zona_texto}"
    if zona_clave in data:
        data[zona_clave] = [1]
    else:
        data['Zona_Otros'] = [1]  # Si no coincide, es Otros

    # 4. Crear DataFrame y ordenar columnas exactamente como en el entrenamiento
    df_nuevo = pd.DataFrame(data)
    # Asegurarnos de que solo tenga las columnas que el modelo conoce
    # (y rellenar con 0 si falta alguna por seguridad)
    df_final = df_nuevo.reindex(columns=cols_modelo, fill_value=0)

    # 5. Predecir
    precio_estimado = modelo.predict(df_final)[0]
    return precio_estimado


# --- PRUEBA REAL ---
print("\nEjemplo: Prediciendo una casa nueva...")
precio = predecir_precio(
    dorm=3,
    banos=2,
    terreno=300,
    const=150,
    garaje=2,
    zona_texto='Norte'
)
print(f"Una casa en Zona Norte de 300m2 terreno y 150m2 const debería costar: ${precio:,.2f}")