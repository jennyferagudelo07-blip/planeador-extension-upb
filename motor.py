from pathlib import Path
import json
import io
import joblib
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
META = json.loads((BASE/'metricas_apertura.json').read_text(encoding='utf-8'))
RESUMEN = json.loads((BASE/'resumen.json').read_text(encoding='utf-8'))
COLUMNAS = META['columnas']
MESES = [x['mes_inicio'] for x in RESUMEN['meses']]
NOMBRES = dict(zip(COLUMNAS, ['Modalidad','Tipo de formación','Unidad académica','Grupo','Programa nuevo','Formación abierta','Programa en convenio','Intensidad horaria','Mes de inicio','Jornada','Tipo de semana','Frecuencia en días','Cupo mínimo','Valor del programa']))

def cargar_modelo():
    obj = joblib.load(BASE/'modelo_apertura.joblib')  # solo artefacto local confiable
    return obj['pipeline']

def validar(datos):
    if not datos.columns.is_unique:
        raise ValueError('Hay encabezados duplicados.')
    faltantes = [c for c in COLUMNAS if c not in datos]
    if faltantes: raise ValueError('Faltan columnas: '+', '.join(faltantes))
    if datos.empty: raise ValueError('No hay ofertas para evaluar.')
    x = datos[COLUMNAS].copy()
    avisos=[]
    for c in META['categoricas']:
        # Respeta el vocabulario de entrenamiento; solo normaliza espacios y mayúsculas.
        mapa={v.casefold():v for v in RESUMEN['categorias'][c]}
        if c in ['programa_nuevo','formacion_abierta','programa_en_convenio']: mapa['sí']='SI'
        x[c]=x[c].astype('string').str.strip().str.replace(r'\s+',' ',regex=True).str.casefold().map(mapa)
        if x[c].isna().any(): raise ValueError(f'{NOMBRES[c]}: {x[c].isna().sum()} valores vacíos o fuera del catálogo. Consulte la plantilla y el formulario.')
        nuevas=sorted(set(x[c])-set(RESUMEN['categorias_entrenamiento'][c]))
        if nuevas: avisos.append(f'{NOMBRES[c]}: categorías no observadas en entrenamiento ({", ".join(nuevas)}); resultado de mayor incertidumbre.')
    for c in META['numericas']:
        x[c]=pd.to_numeric(x[c],errors='coerce')
        if (~np.isfinite(x[c]) | (x[c]<=0) | (x[c]%1!=0)).any(): raise ValueError(f'{NOMBRES[c]}: debe contener números enteros positivos, sin símbolos de moneda.')
        r=RESUMEN['rangos'][c]; n=((x[c]<r['min']) | (x[c]>r['max'])).sum()
        if n: avisos.append(f'{NOMBRES[c]}: {n} valores fuera del rango histórico ({r["min"]}–{r["max"]}).')
    return x,avisos

def predecir(datos, modelo, umbral=.5):
    if not 0<umbral<1: raise ValueError('Umbral no válido.')
    x,avisos=validar(datos)
    prob=modelo.predict_proba(x)[:,list(modelo.classes_).index(1)]
    out=x.copy()
    if 'nombre_programa' in datos: out.insert(0,'nombre_programa',datos['nombre_programa'].to_numpy())
    if 'anio_inicio' in datos: out.insert(0,'anio_inicio',datos['anio_inicio'].to_numpy())
    out['estimacion_apertura']=prob
    out['estimacion_no_apertura']=1-prob
    out['prediccion']=np.where(prob>=umbral,'SI','NO')
    return out,avisos

def filtrar_periodo(datos,mes,anio):
    if 'mes_inicio' not in datos: raise ValueError('Falta mes_inicio.')
    mes_norm=datos['mes_inicio'].astype('string').str.strip().str.casefold()
    mascara=mes_norm.eq(mes.casefold()).fillna(False)
    if 'anio_inicio' in datos:
        años=pd.to_numeric(datos['anio_inicio'],errors='coerce')
        if años.isna().any() or (años%1!=0).any(): raise ValueError('anio_inicio debe contener años enteros válidos.')
        mascara &= años.eq(anio)
    return datos.loc[mascara].copy()

def excel_bytes(tabla):
    buffer=io.BytesIO()
    # Evita interpretar texto de usuarios como fórmulas de Excel.
    segura=tabla.copy()
    for c in segura.select_dtypes(include=['object','string']):
        segura[c]=segura[c].map(lambda v: "'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v)
    with pd.ExcelWriter(buffer,engine='openpyxl') as w:
        segura.to_excel(w,index=False,sheet_name='Resultados')
    return buffer.getvalue()
