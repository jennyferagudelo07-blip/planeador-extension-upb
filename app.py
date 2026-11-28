import datetime as dt
from zoneinfo import ZoneInfo
import io
import pandas as pd
import streamlit as st
from motor import BASE, META, RESUMEN, COLUMNAS, MESES, NOMBRES, cargar_modelo, predecir, filtrar_periodo, excel_bytes

st.set_page_config(page_title='Planeador predictivo | Extensión UPB',layout='wide',page_icon='📊')
st.markdown('''<style>.block-container{max-width:1180px;padding-top:2rem} .stApp h1{letter-spacing:-.035em} [data-testid="stMetric"]{border:1px solid #d9dde2;padding:14px;border-radius:10px} .brand{background:#941d35;color:white;border-radius:12px;padding:22px 26px;margin-bottom:22px}.brand small{letter-spacing:.12em;font-weight:600}.brand h2{color:white;margin:8px 0;font-size:1.65rem}.brand p{margin:0;color:#f8e6ea}</style>''',unsafe_allow_html=True)
st.markdown('<div class="brand"><small>UPB · EXTENSIÓN UNIVERSITARIA</small><h2>Planeador predictivo de Educación Continua</h2><p>Prototipo académico | Maestría en Ciencia de Datos · 2026</p></div>',unsafe_allow_html=True)
@st.cache_resource
def modelo(): return cargar_modelo()

@st.cache_data
def leer_resultado(nombre): return pd.read_csv(BASE/nombre)

with st.sidebar:
    st.markdown('### Navegación')
    pagina=st.radio('Módulo',['Inicio','1 · Selección de factores','2 · Predicción de apertura','3 · Reglas de asociación','Evaluación y metodología'],label_visibility='collapsed')
    st.divider();st.caption('Modelo activo: red neuronal MLP · 14 variables')
    st.caption('Uso académico. No determina cancelaciones ni reemplaza el criterio del equipo de Extensión.')

st.caption('Validación exploratoria agrupada, no temporal. Estados históricos y significado de variables pendientes de confirmación.')

if pagina=='Inicio':
    st.header('Panorama de la oferta histórica')
    a,b,c,d=st.columns(4)
    a.metric('Ofertas registradas',RESUMEN['n']); b.metric('Abrieron',RESUMEN['apertura']['SI']); c.metric('No abrieron',RESUMEN['apertura']['NO']); d.metric('Tasa histórica',f"{RESUMEN['apertura']['SI']/RESUMEN['n']:.1%}")
    st.subheader('Aperturas por mes de inicio')
    t=pd.DataFrame(RESUMEN['meses']).set_index('mes_inicio').rename(columns={'SI':'Abrieron','NO':'No abrieron'})
    st.bar_chart(t[['Abrieron','No abrieron']],color=['#387b71','#b65c68'],sort=False)
    st.warning('La caída de aperturas en septiembre y octubre requiere verificar si los estados NO son definitivos. El histórico no equivale a una predicción.')
    st.subheader('Tres componentes del proyecto')
    a,b,c=st.columns(3)
    a.markdown('**01 / Factores**\n\nTres técnicas y seis variables candidatas.');b.markdown('**02 / Predicción**\n\nCuatro clasificadores; MLP seleccionado por F1 de la clase NO.');c.markdown('**03 / Asociación**\n\nApriori: 173 reglas, 123 consistentes en contraste.')

elif pagina.startswith('1'):
    st.header('Selección de factores')
    sin=st.checkbox('Excluir mes de inicio (sensibilidad)')
    t=leer_resultado('ranking_factores_sin_mes.csv' if sin else 'ranking_factores.csv').copy()
    st.metric('Variables candidatas por consenso',int((t.consenso>=2).sum()))
    metodo=st.selectbox('Técnica',['V de Cramér (chi-cuadrado)','Información mutua (nats)','Árbol de decisión (importancia)'])
    col={'V de Cramér (chi-cuadrado)':'v_cramer','Información mutua (nats)':'informacion_mutua','Árbol de decisión (importancia)':'importancia_arbol'}[metodo]
    t['Factor']=t.variable.map(NOMBRES)
    st.bar_chart(t.sort_values(col,ascending=False).set_index('Factor')[[col]],horizontal=True,color='#941d35',sort=False)
    st.dataframe(t[['Factor','v_cramer','informacion_mutua','importancia_arbol','rango_chi','rango_mi','rango_arbol','consenso','alerta_chi']],hide_index=True,use_container_width=True)
    st.caption('Consenso: entre las cinco primeras posiciones, con puntuación positiva, en al menos dos técnicas. Alerta chi indica frecuencias esperadas bajas. Las puntuaciones no representan probabilidades.')
    st.info('El modelo seleccionado conservó las 14 variables: la reducción no mejoró su F1 en la comparación exploratoria.')
    st.download_button('Descargar ranking CSV',t.to_csv(index=False).encode('utf-8-sig'),'ranking_factores.csv','text/csv')

elif pagina.startswith('2'):
    st.header('Predicción de apertura')
    st.warning('Estimaciones sin calibración ni validación temporal. No utilizar como decisión automática.')
    ahora=dt.datetime.now(ZoneInfo('America/Bogota')); mes_sig=ahora.month%12+1; anio_sig=ahora.year+(ahora.month==12)
    modo=st.radio('Modalidad de consulta',['Individual','Masiva: oferta mensual'],horizontal=True)
    umbral=float(META['umbral'])
    st.caption('Umbral fijo evaluado: 50 % de estimación de apertura.')
    if modo=='Individual':
        with st.form('individual'):
            nombre=st.text_input('Nombre del programa (opcional)'); fila={}; cols=st.columns(2)
            for i,c in enumerate(COLUMNAS):
                with cols[i%2]:
                    if c in META['categoricas']:
                        opciones=RESUMEN['categorias'][c]; idx=opciones.index(MESES[mes_sig-1]) if c=='mes_inicio' else 0
                        fila[c]=st.selectbox(NOMBRES[c],opciones,index=idx,key='ind_'+c)
                    else:
                        r=RESUMEN['rangos'][c]; default={'grupo':1,'intensidad_horaria':40,'frecuencia_dias':2,'cupo_minimo':15,'valor_programa':500000}[c]
                        fila[c]=st.number_input(NOMBRES[c],min_value=1,value=default,step=1000 if c=='valor_programa' else 1,key='ind_'+c,help=f'Rango histórico: {r["min"]}–{r["max"]}')
            enviar=st.form_submit_button('Predecir apertura',type='primary')
        if enviar:
            try:
                fila['nombre_programa']=nombre
                resultado,avisos=predecir(pd.DataFrame([fila]),modelo(),umbral)
                for av in avisos: st.warning(av)
                r=resultado.iloc[0]; a,b,c=st.columns(3); a.metric('Predicción',r.prediccion);b.metric('Estimación de apertura',f'{r.estimacion_apertura:.1%}');c.metric('Estimación de no apertura',f'{r.estimacion_no_apertura:.1%}')
                st.progress(float(r.estimacion_apertura));st.info('Priorizar revisión comercial.' if r.prediccion=='NO' else 'Mantener seguimiento comercial y académico.')
                st.download_button('Descargar resultado Excel',excel_bytes(resultado),'prediccion_individual.xlsx',on_click='ignore')
            except ValueError as e: st.error(str(e))
    else:
        st.write('Cargue un Excel (.xlsx) o CSV con los encabezados de la plantilla. No incluya estados finales ni información personal.')
        plantilla=pd.DataFrame(columns=['nombre_programa','anio_inicio']+COLUMNAS)
        st.download_button('Descargar plantilla Excel vacía',excel_bytes(plantilla),'plantilla_oferta.xlsx')
        with st.expander('Consultar categorías admitidas'):
            st.dataframe(pd.DataFrame([{'Variable':NOMBRES[c],'Valores':' | '.join(v)} for c,v in RESUMEN['categorias'].items()]),hide_index=True)
        a,b=st.columns(2); mes=a.selectbox('Mes objetivo',MESES,index=mes_sig-1);anio=b.number_input('Año objetivo',min_value=2000,max_value=2100,value=anio_sig,step=1)
        f=st.file_uploader('Archivo de oferta',type=['xlsx','csv'])
        if f is not None:
            try:
                if f.size>10*1024*1024: raise ValueError('Archivo demasiado grande (máximo 10 MB).')
                datos=pd.read_excel(io.BytesIO(f.getvalue())) if f.name.lower().endswith('.xlsx') else pd.read_csv(io.BytesIO(f.getvalue()),sep=None,engine='python',encoding='utf-8-sig')
                if len(datos)>10000: raise ValueError('Máximo 10.000 filas por carga.')
                datos.columns=datos.columns.astype(str).str.strip()
                if 'anio_inicio' not in datos: st.warning('No hay año en el archivo. Se asume que todas las filas corresponden al año seleccionado. Verifique antes de ejecutar.')
                confirma=st.checkbox('Confirmo que las ofertas corresponden al período indicado y que tengo autorización para procesarlas.')
                if st.button('Evaluar oferta del mes',type='primary',disabled=not confirma):
                    seleccion=filtrar_periodo(datos,mes,anio)
                    if seleccion.empty: st.info('No hay ofertas para el período seleccionado.')
                    else:
                        resultado,avisos=predecir(seleccion,modelo(),umbral)
                        for av in avisos:st.warning(av)
                        st.caption(f'{len(seleccion)} de {len(datos)} filas corresponden al período seleccionado.')
                        a,b,c=st.columns(3);a.metric('Evaluadas',len(resultado));b.metric('Predicción SI',int(resultado.prediccion.eq('SI').sum()));c.metric('Predicción NO',int(resultado.prediccion.eq('NO').sum()))
                        resultado=resultado.sort_values('estimacion_no_apertura',ascending=False)
                        st.dataframe(resultado,hide_index=True,column_config={'estimacion_apertura':st.column_config.NumberColumn('Estimación SI',format='percent'),'estimacion_no_apertura':st.column_config.NumberColumn('Estimación NO',format='percent')})
                        st.download_button('Descargar predicciones Excel',excel_bytes(resultado),f'predicciones_{mes}_{anio}.xlsx',on_click='ignore')
            except Exception as e:st.error(f'No se pudo procesar el archivo: {e}')

elif pagina.startswith('3'):
    st.header('Reglas de asociación · Apriori')
    t=leer_resultado('reglas_asociacion.csv');cons=t.consistente_prueba.astype(str).str.lower().eq('true')
    a,b,c=st.columns(3);a.metric('Reglas depuradas',len(t));b.metric('Consistentes',int(cons.sum()));c.metric('Consistentes NO',int((cons&t.consecuente.eq('NO')).sum()))
    a,b,c=st.columns(3);estado=a.selectbox('Resultado',['Todas','SI','NO']);conf=b.slider('Confianza mínima (%)',70,100,70);lift=c.slider('Lift mínimo',1.2,3.,1.2,.1)
    solo=st.checkbox('Solo reglas consistentes en contraste',True)
    mask=(t.confianza>=conf/100)&(t.lift>=lift)
    if estado!='Todas':mask &= t.consecuente.eq(estado)
    if solo:mask &= cons
    v=t.loc[mask].sort_values(['lift','confianza'],ascending=False)
    st.caption(f'{len(v)} reglas cumplen los filtros. Las métricas principales corresponden a descubrimiento (636); contraste sobre 158 registros.')
    if not v.empty:
        st.dataframe(v,hide_index=True,column_config={k:st.column_config.NumberColumn(k.replace('_',' ').title(),format='percent') for k in ['soporte','confianza','soporte_prueba','confianza_prueba']})
        st.download_button('Descargar reglas filtradas',v.to_csv(index=False).encode('utf-8-sig'),'reglas_filtradas.csv','text/csv')
    else:st.info('No hay reglas con estos criterios.')
    st.caption('Soporte: frecuencia conjunta; confianza: frecuencia condicional histórica; lift: relación frente a frecuencia base. No implica causalidad.')

else:
    st.header('Evaluación y metodología')
    m=META['metricas_prueba']; a,b,c,d=st.columns(4);a.metric('Accuracy',f"{m['accuracy']:.2%}");b.metric('Recall NO',f"{m['recall_no']:.2%}");c.metric('F1 NO',f"{m['f1_no']:.2%}");d.metric('ROC-AUC',f"{m['roc_auc']:.2%}")
    st.subheader('Matriz de confusión · 158 registros reservados')
    st.table(pd.DataFrame(META['matriz_prueba'],index=['Real NO','Real SI'],columns=['Predicho NO','Predicho SI']))
    st.subheader('Comparación de modelos · validación cruzada interna')
    t=leer_resultado('comparacion_modelos.csv');st.dataframe(t,hide_index=True,column_config={k:st.column_config.NumberColumn(k.replace('_',' '),format='percent') for k in ['accuracy','precision_no','recall_no','f1_no','roc_auc','balanced_accuracy','ap_no']})
    st.markdown('**CRISP-DM:** entendimiento del negocio → datos → preparación → modelamiento → evaluación → despliegue.\n\n**Evaluación:** 636 registros para desarrollo y validación cruzada estratificada y agrupada de cinco pliegues; 158 para prueba final. Selección por F1 de la clase NO. Sin balanceo artificial.\n\n**Limitaciones:** sin evaluación cronológica ni calibración, estados históricos pendientes de confirmación, posibles diferencias en el significado de precio y número de grupo. Las métricas son exploratorias.')
