# Planeador predictivo de Formación Continua · Extensión UPB

Prototipo académico de minería de datos, 2026. Integra selección de factores, clasificación supervisada y Apriori. No contiene la sábana histórica, notebooks con salidas individuales, identificadores ni datos personales. Los agregados, nombres de categorías y modelo entrenado pueden constituir información institucional: solicitar autorización antes de compartir. Mantener repositorio y aplicación privados cuando corresponda.

## Ejecutar localmente
Usar Python 3.13 (entorno de entrenamiento: 3.13.5). En una terminal ubicada en la carpeta descomprimida:

```bash
python -m venv .venv
```

Activar en Windows PowerShell: `.\.venv\Scripts\Activate.ps1` (o ejecutar los comandos con `.\.venv\Scripts\python.exe` directamente); en macOS/Linux: `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abrir la URL local que muestra la terminal. Para detener, Ctrl+C.

## GitHub y Streamlit Community Cloud
1. Crear repositorio privado `planeador-extension-upb` en https://github.com/new (revisar autorización institucional).
2. Descomprimir ZIP. Subir el contenido de `streamlit_upb/` a la raíz del repositorio (incluyendo `.streamlit/config.toml` y `.gitignore`; puede ser necesario mostrar archivos ocultos). No subir el ZIP ni el Excel histórico. Confirmar que `app.py` está en la raíz. Si no se permite subir resultados institucionales, usar un entorno privado autorizado o datos sintéticos en una versión pública.
3. Acceder a https://share.streamlit.io/ y conectar cuenta GitHub. Crear app desde repositorio existente; elegir repositorio, rama `main`, archivo `app.py`.
4. En ajustes avanzados elegir Python 3.13. Desplegar. Verificar configuración de acceso de la app y compartir únicamente con usuarios autorizados.
5. Abrir cada módulo, ejecutar la predicción individual y descargar la plantilla para probar una carga masiva con datos ficticios. Capturar pantallas reales de la app; registrar enlace GitHub y enlace Streamlit en CRISP-DM.

## Archivos
- `app.py`: interfaz de cinco módulos.
- `motor.py`: carga del modelo, normalización, validación, predicción, filtro mensual y exportación.
- `modelo_apertura.joblib`: pipeline MLP con One-Hot y StandardScaler (solo cargar el archivo confiable incluido).
- `metricas_apertura.json`: métricas de prueba, configuración y versiones.
- `comparacion_modelos.csv`: validación cruzada interna de modelos.
- `ranking_factores*.csv`: selección de características con/sin mes.
- `reglas_asociacion.csv`: reglas y métricas de contraste.
- `resumen.json`: agregados históricos, rangos y catálogos de entrada.
- `requirements.txt`: dependencias.

## Uso y alcance
En predicción masiva, descargar la plantilla y rellenar las 14 columnas predictoras con los nombres exactos. `nombre_programa` es opcional; `anio_inicio` se usa solo como filtro y no fue predictor de entrenamiento. Si no existe columna año, el usuario debe confirmar que el archivo pertenece al año elegido. No incluir la variable objetivo. Los valores numéricos deben ser enteros positivos sin separadores de miles ni símbolos de moneda. El formulario individual muestra todas las categorías admitidas; los valores no observados en entrenamiento (pero presentes en el catálogo histórico) generan advertencia. Las estimaciones no están calibradas. Umbral fijo 0.5. No se guarda ni se cachea la oferta cargada por el usuario en el código; el proveedor de alojamiento puede tener sus propias políticas de tratamiento.

## Validación y pruebas
- 794 ofertas históricas (470 SI, 324 NO); 636 entrenamiento y 158 prueba. Validación cruzada estratificada agrupada de 5 pliegues, no cronológica. F1 NO de validación: 68,35%; Accuracy prueba: 75,95%; F1 NO prueba: 69,35%.
- Verificar etiquetas definitivas, significado de grupo y precio, disponibilidad previa y validación temporal antes de uso operativo.
- Se verificó sintaxis Python y el motor comparando las 794 predicciones con el pipeline original, el filtro mensual, exportación Excel y rechazo de entradas inválidas. La interfaz Streamlit no pudo ejecutarse en el entorno de generación porque no estaba instalada y la instalación no estaba disponible. Falta prueba visual y de despliegue real.
