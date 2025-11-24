import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from sklearn.model_selection import train_test_split, cross_val_score, KFold
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error

sns.set(style="whitegrid")
plt.rcParams.update({'figure.max_open_warning': 0})



def detectar_lujo(texto):
    if not isinstance(texto, str): return 0
    texto = texto.lower()
    palabras = ['piscina', 'churrasquera', 'club', 'condominio', 'lujo', 'suite', 'amoblada', 'estrenar', 'seguridad',
                'terraza']
    score = 0
    for p in palabras:
        if p in texto: score += 1
    return score


def refinar_zona(texto):
    if not isinstance(texto, str): return 'Otra'
    texto = texto.lower()
    if 'equipetrol' in texto: return 'Zona_Top'
    if 'las palmas' in texto: return 'Zona_Top'
    if 'sirari' in texto: return 'Zona_Top'
    if 'urubo' in texto or 'urubó' in texto: return 'Zona_Urubo'
    if 'norte' in texto: return 'Norte'
    if 'sur' in texto: return 'Sur'
    if 'este' in texto: return 'Este'
    if 'oeste' in texto: return 'Oeste'
    if 'centro' in texto: return 'Centro'
    return 'Otra'


def clasificar_tipo(url):
    if not isinstance(url, str): return 'Otro'
    url = url.lower()
    if 'departamento' in url: return 'Departamento'
    if 'casa' in url: return 'Casa'
    if 'terreno' in url: return 'Terreno'
    return 'Otro'


def es_venta_valida(row):
    url = str(row.get('URL', '')).lower()
    titulo = str(row.get('Titulo', '')).lower()
    if 'alquiler' in url or 'alquiler' in titulo: return False
    if 'anticretico' in url or 'anticrético' in titulo: return False
    if row.get('Precio_USD', 0) < 10000: return False
    return True



def entrenar_modelo_final_v2():
    print("--- ENTRENAMIENTO V2 + REPORTE GRÁFICO COMPLETO ---")

    try:
        df = pd.read_csv('datos_inmuebles_filtrados.csv')
        print("✅ Dataset cargado.")
    except FileNotFoundError:
        print("⚠️ Error: No encuentro 'datos_inmuebles_filtrados.csv'.")
        return

    if 'Precio_USD' not in df.columns and 'Precio' in df.columns:
        df['Precio_USD'] = df['Precio']

    mask_valida = df.apply(es_venta_valida, axis=1)
    df = df[mask_valida].copy()
    df = df[df['Precio_USD'] > 15000]
    df = df[df['Terreno_m2'] > 10]

    print(f"Registros válidos para VENTA: {len(df)}")

    cols_texto = [c for c in ['Titulo', 'Descripcion', 'Caracteristicas', 'Ubicacion'] if c in df.columns]
    df['Texto_Completo'] = df[cols_texto].apply(lambda x: ' '.join(x.dropna().astype(str)), axis=1)

    df['Nivel_Lujo'] = df['Texto_Completo'].apply(detectar_lujo)
    df['Zona_Fina'] = df['Ubicacion'].apply(refinar_zona)

    if 'URL' in df.columns:
        df['Tipo_Inmueble'] = df['URL'].apply(clasificar_tipo)
    else:
        df['Tipo_Inmueble'] = 'Casa'

    mask_depto = df['Tipo_Inmueble'] == 'Departamento'
    df.loc[mask_depto, 'Construccion_m2'] = df.loc[mask_depto, 'Construccion_m2'].fillna(
        df.loc[mask_depto, 'Terreno_m2'])
    df['Construccion_m2'] = df['Construccion_m2'].fillna(df['Terreno_m2'] * 0.6)

    df['Densidad'] = df['Construccion_m2'] / df['Terreno_m2'].replace(0, 1)

    df_procesado = pd.get_dummies(df, columns=['Zona_Fina', 'Tipo_Inmueble'], prefix=['Z', 'Tipo'])

    mapper = {'Baños': 'Banos', 'Garaje': 'Garajes'}
    df_procesado.rename(columns=mapper, inplace=True)

    features_base = ['Dormitorios', 'Banos', 'Garajes', 'Terreno_m2', 'Construccion_m2', 'Nivel_Lujo', 'Densidad']
    features_dummies = [c for c in df_procesado.columns if c.startswith('Z_') or c.startswith('Tipo_')]
    all_features = features_base + features_dummies

    for col in all_features:
        if col not in df_procesado.columns: df_procesado[col] = 0
        df_procesado[col] = df_procesado[col].fillna(df_procesado[col].median())

    X = df_procesado[all_features]
    y = df_procesado['Precio_USD']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    modelo = GradientBoostingRegressor(
        n_estimators=700,
        learning_rate=0.03,
        max_depth=5,
        subsample=0.5,
        max_features='sqrt',
        min_samples_split=15,
        min_samples_leaf=10,
        loss='absolute_error',
        random_state=42
    )

    print("Entrenando modelo...")
    modelo.fit(X_train, y_train)

    y_pred = modelo.predict(X_test)
    r2_test = r2_score(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)

    print(f"\n>>> RESULTADOS <<<")
    print(f"R2 Test: {r2_test:.2%}")
    print(f"MAE:     ${mae:,.2f}")


    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(modelo, X, y, cv=kf, scoring='r2')
    print(f"Estabilidad (CV): {cv_scores.mean():.2%} (+/- {cv_scores.std():.2%})")

    joblib.dump(modelo, 'modelo_final_v2.pkl')
    joblib.dump(all_features, 'features_v2.pkl')
    print("Modelo guardado.")

    print("\n--- 🧪 PROBANDO EL MODELO CON TUS 10 CASOS DE PRUEBA ---")

    datos_prueba = [
        {'Dormitorios': 3, 'Banos': 2, 'Terreno_m2': 300, 'Construccion_m2': 180, 'Garajes': 2, 'Zona': 'Norte',
         'Desc': 'Casa Estándar Zona Norte'},
        {'Dormitorios': 4, 'Banos': 5, 'Terreno_m2': 600, 'Construccion_m2': 450, 'Garajes': 2, 'Zona': 'Urubó',
         'Desc': 'Mansión en el Urubó (Lujo)'},
        {'Dormitorios': 2, 'Banos': 1, 'Terreno_m2': 180, 'Construccion_m2': 90, 'Garajes': 0, 'Zona': 'Este',
         'Desc': 'Casa Económica Zona Este'},
        {'Dormitorios': 3, 'Banos': 1, 'Terreno_m2': 500, 'Construccion_m2': 120, 'Garajes': 1, 'Zona': 'Sur',
         'Desc': 'Casa Antigua (Terreno Grande)'},
        {'Dormitorios': 3, 'Banos': 2, 'Terreno_m2': 150, 'Construccion_m2': 145, 'Garajes': 1, 'Zona': 'Norte',
         'Desc': 'Casa Compacta en Condominio'},
        {'Dormitorios': 4, 'Banos': 2, 'Terreno_m2': 250, 'Construccion_m2': 200, 'Garajes': 0, 'Zona': 'Centro',
         'Desc': 'Casa Comercial Centro'},
        {'Dormitorios': 3, 'Banos': 3, 'Terreno_m2': 350, 'Construccion_m2': 280, 'Garajes': 2, 'Zona': 'Norte',
         'Desc': 'Propiedad en Equipetrol (Premium)'},
        {'Dormitorios': 3, 'Banos': 2, 'Terreno_m2': 300, 'Construccion_m2': 150, 'Garajes': 1, 'Zona': 'Oeste',
         'Desc': 'Casa Zona Oeste (Mercado Medio)'},
        {'Dormitorios': 1, 'Banos': 1, 'Terreno_m2': 100, 'Construccion_m2': 50, 'Garajes': 0, 'Zona': 'Sur',
         'Desc': 'Huevito (Minimalista)'},
        {'Dormitorios': 4, 'Banos': 4, 'Terreno_m2': 400, 'Construccion_m2': 300, 'Garajes': 2, 'Zona': 'Norte',
         'Desc': 'La Casa Con Todo (Keywords)'}
    ]

    df_prueba = pd.DataFrame(datos_prueba)


    df_prueba['Nivel_Lujo'] = df_prueba['Desc'].apply(detectar_lujo)
    df_prueba['Densidad'] = df_prueba['Construccion_m2'] / df_prueba['Terreno_m2']


    for col in all_features:
        if col not in df_prueba.columns:
            df_prueba[col] = 0

    for i, row in df_prueba.iterrows():
        zona_real = refinar_zona(row['Zona'])
        col_zona = f"Z_{zona_real}"
        if col_zona in df_prueba.columns:
            df_prueba.at[i, col_zona] = 1

        if 'Tipo_Casa' in df_prueba.columns:
            df_prueba.at[i, 'Tipo_Casa'] = 1

    X_prueba = df_prueba[all_features]

    # 4. Predecir
    predicciones = modelo.predict(X_prueba)

    # 5. Mostrar Resultados
    print(f"{'DESCRIPCIÓN':<35} | {'PRECIO PREDICHO':<15}")
    print("-" * 55)
    for desc, precio in zip(df_prueba['Desc'], predicciones):
        print(f"{desc:<35} | ${precio:,.2f}")


if __name__ == "__main__":
    entrenar_modelo_final_v2()