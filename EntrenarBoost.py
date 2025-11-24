import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# 1. CARGAR DATOS
try:
    df = pd.read_csv('datos_ml_final_ubicacion.csv')
    print("Datos cargados correctamente.")
except FileNotFoundError:
    print("No se encontró 'datos_ml_final_ubicacion.csv'. Asegúrate de haber corrido el paso de limpieza de ubicación.")
    # Aquí podrías poner el fallback de limpieza si fuera necesario

# 2. ONE-HOT ENCODING (Convertir Zona en Números)
# Al igual que antes, transformamos 'Ubicacion' en columnas 'Zona_Norte', 'Zona_Sur', etc.
df_procesado = pd.get_dummies(df, columns=['Ubicacion'], prefix='Zona')

# 3. SELECCIÓN DE FEATURES (Lo que entra al modelo)
# Filtramos explícitamente SOLO las columnas numéricas y las zonas.
# Dejamos fuera URL, Titulo y Precio (que es el target).
features = [
               'Dormitorios', 'Baños', 'Terreno_m2', 'Construccion_m2', 'Garaje'
           ] + [col for col in df_procesado.columns if col.startswith('Zona_')]

print(f"Entrenando con {len(features)} variables: {features}")

X = df_procesado[features]
y = df_procesado['Precio']

# 4. DIVISIÓN DE DATOS
# Usamos 80% Train para el GridSearch (que hará su propia validación interna) y 20% Test.
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 5. CONFIGURACIÓN DEL GRID SEARCH (La Búsqueda del Tesoro)
# Inicializamos el modelo base
xgb_model = xgb.XGBRegressor(objective='reg:squarederror', random_state=42)

# Definimos los hiperparámetros a probar.
# XGBoost probará todas las combinaciones posibles de esta lista.
param_grid = {
    'n_estimators': [500, 1000],  # Cantidad de árboles
    'learning_rate': [0.01, 0.05],  # Velocidad de aprendizaje (paso)
    'max_depth': [3, 5, 7],  # Profundidad (complejidad del árbol)
    'subsample': [0.7, 0.8],  # % de datos usados por árbol (evita overfitting)
    'colsample_bytree': [0.7, 0.8]  # % de columnas usadas por árbol
}

print("\nIniciando GridSearch (Buscando la mejor configuración)...")
print("Esto puede tardar unos minutos dependiendo de tu PC...")

grid_search = GridSearchCV(
    estimator=xgb_model,
    param_grid=param_grid,
    cv=5,  # Validación cruzada de 5 pliegues
    scoring='neg_mean_absolute_error',  # Buscamos minimizar el Error Absoluto
    verbose=1,
    n_jobs=-1  # Usar todos los núcleos del CPU
)

# Entrenamos con la búsqueda
grid_search.fit(X_train, y_train)

# 6. OBTENER EL MEJOR MODELO
best_model = grid_search.best_estimator_
print("\n--- MEJOR CONFIGURACIÓN ENCONTRADA ---")
print(grid_search.best_params_)

# 7. EVALUACIÓN FINAL
y_pred = best_model.predict(X_test)

mae = mean_absolute_error(y_test, y_pred)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
r2 = r2_score(y_test, y_pred)

print("\n--- RESULTADOS XGBOOST OPTIMIZADO (TEST SET) ---")
print(f"MAE (Error Promedio): ${mae:,.2f}")
print(f"RMSE: ${rmse:,.2f}")
print(f"R2 Score: {r2:.4f}")

# 8. GUARDAR MODELO Y COLUMNAS
joblib.dump(best_model, 'modelo_xgboost_final.pkl')
joblib.dump(features, 'columnas_modelo_xgb.pkl')
print("\nModelo guardado como 'modelo_xgboost_final.pkl'")

print("-" * 30)
print("FUNCIÓN PARA APLICAR EL MODELO (USO FUTURO):")


# --- FUNCIÓN DE PREDICCIÓN (IGUAL QUE LA ANTERIOR PERO PARA XGBOOST) ---
def predecir_precio_xgb(dorm, banos, terreno, const, garaje, zona_texto):
    # 1. Cargar
    modelo = joblib.load('modelo_xgboost_final.pkl')
    cols_modelo = joblib.load('columnas_modelo_xgb.pkl')

    # 2. Datos
    data = {
        'Dormitorios': [dorm],
        'Baños': [banos],
        'Terreno_m2': [terreno],
        'Construccion_m2': [const],
        'Garaje': [garaje]
    }

    # 3. Zonas (One-Hot Manual)
    # Ponemos todas en 0 primero
    # Identificamos las columnas de zona que espera el modelo
    cols_zona = [c for c in cols_modelo if c.startswith('Zona_')]
    for z in cols_zona:
        data[z] = [0]

    # Activamos la correcta
    zona_clave = f"Zona_{zona_texto}"
    # Mapeo seguro: si la zona escrita coincide con una del modelo, poner 1.
    # Si no (ej: "Oeste" y el modelo no tiene Oeste por alguna razón), poner en 'Zona_Otros' si existe.
    if zona_clave in data:
        data[zona_clave] = [1]
    elif 'Zona_Otros' in data:
        data['Zona_Otros'] = [1]

    # 4. DataFrame
    df_nuevo = pd.DataFrame(data)
    # Reordenar exactamente como aprendió el modelo
    df_final = df_nuevo.reindex(columns=cols_modelo, fill_value=0)

    # 5. Predecir
    precio_est = modelo.predict(df_final)[0]
    return precio_est


# Prueba rápida
print("\nEjemplo de Predicción con XGBoost:")
precio = predecir_precio_xgb(3, 2, 300, 150, 2, 'Norte')
print(f"Casa Zona Norte (300m2 terreno, 150m2 const): ${precio:,.2f}")