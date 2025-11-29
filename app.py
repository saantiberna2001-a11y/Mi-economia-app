import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3
from datetime import datetime, date
import numpy as np

# ==========================================
# 🔧 CONFIGURACIÓN Y BACKEND (Base de Datos)
# ==========================================

st.set_page_config(page_title="Centro de Control Financiero", layout="wide", page_icon="🏦")

# Función para conectar a la base de datos
def get_db_connection():
    conn = sqlite3.connect('finanzas_personales.db')
    conn.row_factory = sqlite3.Row
    return conn

# Inicializar tablas si no existen
def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Tabla Movimientos (Ingresos y Gastos)
    c.execute('''CREATE TABLE IF NOT EXISTS movimientos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT,
                    tipo TEXT,
                    categoria TEXT,
                    concepto TEXT,
                    monto REAL,
                    medio_pago TEXT,
                    es_cuota BOOLEAN,
                    cuotas_totales INTEGER,
                    cuota_actual INTEGER
                )''')
    
    # Tabla Proyectos
    c.execute('''CREATE TABLE IF NOT EXISTS proyectos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT,
                    costo_total REAL,
                    meses_planeados INTEGER,
                    fecha_inicio TEXT,
                    aporte_mensual REAL,
                    prioridad INTEGER
                )''')
    
    # Tabla Metas
    c.execute('''CREATE TABLE IF NOT EXISTS metas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT,
                    monto_objetivo REAL,
                    monto_actual REAL,
                    fecha_limite TEXT
                )''')
                
    conn.commit()
    conn.close()

# Inicializamos la DB al arrancar
init_db()

# --- FUNCIONES CRUD (Create, Read, Update, Delete) ---

def agregar_movimiento(fecha, tipo, categoria, concepto, monto, medio, es_cuota=False, c_totales=1, c_actual=1):
    conn = get_db_connection()
    conn.execute('INSERT INTO movimientos (fecha, tipo, categoria, concepto, monto, medio_pago, es_cuota, cuotas_totales, cuota_actual) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                 (fecha, tipo, categoria, concepto, monto, medio, es_cuota, c_totales, c_actual))
    conn.commit()
    conn.close()

def obtener_datos():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM movimientos", conn)
    conn.close()
    if not df.empty:
        df['fecha'] = pd.to_datetime(df['fecha'])
    return df

def agregar_proyecto(nombre, costo, meses, inicio, aporte):
    conn = get_db_connection()
    conn.execute('INSERT INTO proyectos (nombre, costo_total, meses_planeados, fecha_inicio, aporte_mensual) VALUES (?, ?, ?, ?, ?)',
                 (nombre, costo, meses, inicio, aporte))
    conn.commit()
    conn.close()

def obtener_proyectos():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM proyectos", conn)
    conn.close()
    return df

# Nuevas funciones para METAS
def agregar_meta(nombre, objetivo, limite):
    conn = get_db_connection()
    conn.execute('INSERT INTO metas (nombre, monto_objetivo, monto_actual, fecha_limite) VALUES (?, ?, 0, ?)',
                 (nombre, objetivo, limite))
    conn.commit()
    conn.close()

def obtener_metas():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM metas", conn)
    conn.close()
    return df

def actualizar_meta(id_meta, nuevo_monto):
    conn = get_db_connection()
    conn.execute('UPDATE metas SET monto_actual = ? WHERE id = ?', (nuevo_monto, id_meta))
    conn.commit()
    conn.close()

def borrar_meta(id_meta):
    conn = get_db_connection()
    conn.execute('DELETE FROM metas WHERE id = ?', (id_meta,))
    conn.commit()
    conn.close()

def borrar_proyecto(id_proy):
    conn = get_db_connection()
    conn.execute('DELETE FROM proyectos WHERE id = ?', (id_proy,))
    conn.commit()
    conn.close()

# ==========================================
# 🎨 FRONTEND Y LÓGICA DE UI
# ==========================================

# --- SIDEBAR DE NAVEGACIÓN ---
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/2830/2830284.png", width=50)
st.sidebar.title("Menú Principal")
menu = st.sidebar.radio("Navegación", ["📊 Dashboard", "📝 Registrar Movimientos", "🚀 Proyectos & Metas", "📈 Simuladores", "📂 Datos Crudos"])

# --- LÓGICA DE DATOS GLOBAL ---
df = obtener_datos()

# ------------------------------------------------------
# 1. PANTALLA: DASHBOARD PRINCIPAL
# ------------------------------------------------------
if menu == "📊 Dashboard":
    st.title("📊 Tablero de Comando Financiero")
    
    if df.empty:
        st.info("👋 ¡Hola! Aún no tienes datos. Ve a la pestaña 'Registrar Movimientos' para comenzar.")
    else:
        # Filtros de fecha (Por defecto mes actual)
        col_filtro1, col_filtro2 = st.columns(2)
        mes_actual = datetime.now().month
        anio_actual = datetime.now().year
        
        # Filtrar DF por mes actual para KPIs
        df_mes = df[(df['fecha'].dt.month == mes_actual) & (df['fecha'].dt.year == anio_actual)]
        
        # --- CÁLCULO DE KPIS ---
        ingresos = df_mes[df_mes['tipo'] == 'Ingreso']['monto'].sum()
        gastos = df_mes[df_mes['tipo'] == 'Gasto']['monto'].sum()
        inversiones = df_mes[df_mes['categoria'] == 'Inversión']['monto'].sum()
        
        # Gastos en tarjeta (Todo lo que sea medio_pago Tarjeta Crédito en el mes)
        gastos_tarjeta = df_mes[df_mes['medio_pago'] == 'Tarjeta Crédito']['monto'].sum()
        
        disponible = ingresos - gastos
        tasa_ahorro = ((ingresos - gastos) / ingresos * 100) if ingresos > 0 else 0
        tasa_uso_tarjeta = (gastos_tarjeta / ingresos * 100) if ingresos > 0 else 0
        
        # --- TARJETAS DE MÉTRICAS (ROW 1) ---
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💰 Ingresos (Mes)", f"${ingresos:,.0f}", delta_color="normal")
        col2.metric("💸 Gastos Totales", f"${gastos:,.0f}", delta="-Gastos", delta_color="inverse")
        col3.metric("💳 Disponible Real", f"${disponible:,.0f}", delta=f"{tasa_ahorro:.1f}% Ahorro")
        col4.metric("🏦 Inversiones", f"${inversiones:,.0f}")

        # --- SEMÁFORO Y TARJETAS (ROW 2) ---
        st.divider()
        c1, c2, c3 = st.columns(3)
        
        # Semáforo de Salud Financiera
        estado_color = "green" if tasa_ahorro > 20 else "orange" if tasa_ahorro > 0 else "red"
        estado_texto = "Excelente" if tasa_ahorro > 20 else "Cuidado" if tasa_ahorro > 0 else "Crítico"
        c1.markdown(f"### Salud Financiera: :{estado_color}[{estado_texto}]")
        c1.progress(min(max(tasa_ahorro, 0), 100) / 100)
        c1.caption(f"Tasa de Ahorro: {tasa_ahorro:.1f}% (Meta: >20%)")
        
        c2.metric("Uso de Tarjeta (Saturación)", f"{tasa_uso_tarjeta:.1f}%", help="Mide qué % de tu ingreso se va en pagar la tarjeta.")
        
        # Patrimonio Neto (Simulado acumulado histórico)
        patrimonio = df[df['tipo'] == 'Ingreso']['monto'].sum() - df[df['tipo'] == 'Gasto']['monto'].sum()
        c3.metric("🏛️ Patrimonio Neto Acumulado", f"${patrimonio:,.0f}")

        # --- GRÁFICOS ---
        st.divider()
        g1, g2 = st.columns([2, 1])
        
        with g1:
            st.subheader("Evolución de Ingresos vs Gastos")
            # Agrupar por mes
            df_hist = df.copy()
            df_hist['mes_año'] = df_hist['fecha'].dt.strftime('%Y-%m')
            grouped = df_hist.groupby(['mes_año', 'tipo'])['monto'].sum().reset_index()
            
            fig_bar = px.bar(grouped, x='mes_año', y='monto', color='tipo', barmode='group', 
                             color_discrete_map={'Ingreso': '#00CC96', 'Gasto': '#EF553B'})
            st.plotly_chart(fig_bar, use_container_width=True)
            
        with g2:
            st.subheader("Gastos por Categoría")
            gastos_totales = df[df['tipo'] == 'Gasto']
            if not gastos_totales.empty:
                fig_pie = px.donut(gastos_totales, values='monto', names='categoria', hole=0.4)
                st.plotly_chart(fig_pie, use_container_width=True)

# ------------------------------------------------------
# 2. PANTALLA: REGISTRAR MOVIMIENTOS
# ------------------------------------------------------
elif menu == "📝 Registrar Movimientos":
    st.title("📝 Gestión de Ingresos y Gastos")
    
    tab1, tab2, tab3 = st.tabs(["Nuevo Movimiento", "Ver Historial", "Control de Tarjetas"])
    
    with tab1:
        with st.form("form_movimiento", clear_on_submit=True):
            col_a, col_b = st.columns(2)
            fecha = col_a.date_input("Fecha", date.today())
            tipo = col_b.selectbox("Tipo", ["Gasto", "Ingreso"])
            
            col_c, col_d = st.columns(2)
            categorias = ["Supermercado", "Alquiler", "Servicios", "Salidas", "Ropa", "Salud", "Educación", "Inversión", "Sueldo", "Freelance", "Otros"]
            categoria = col_c.selectbox("Categoría", categorias)
            concepto = col_d.text_input("Concepto (Detalle)")
            
            col_e, col_f = st.columns(2)
            monto = col_e.number_input("Monto", min_value=0.0, step=100.0)
            medio = col_f.selectbox("Medio de Pago", ["Efectivo/Débito", "Tarjeta Crédito", "Transferencia"])
            
            # Lógica de Cuotas
            es_cuota = False
            cuotas_totales = 1
            cuota_actual = 1
            
            if medio == "Tarjeta Crédito" and tipo == "Gasto":
                st.markdown("---")
                st.info("💳 Configuración de Cuotas")
                col_g, col_h = st.columns(2)
                cuotas_totales = col_g.number_input("Cantidad de Cuotas", 1, 24, 1)
                cuota_actual = col_h.number_input("Cuota Actual (si es compra pasada)", 1, 24, 1)
                es_cuota = True if cuotas_totales > 1 else False
                if es_cuota:
                    monto_cuota = monto / cuotas_totales
                    st.caption(f"Se registrará un gasto de ${monto_cuota:,.2f} por mes.")
            
            submitted = st.form_submit_button("💾 Guardar Movimiento")
            
            if submitted:
                # ESTRATEGIA: Registramos el monto ingresado tal cual.
                agregar_movimiento(fecha, tipo, categoria, concepto, monto, medio, es_cuota, cuotas_totales, cuota_actual)
                st.success("¡Movimiento guardado exitosamente!")
                st.rerun()

    with tab2:
        st.subheader("Historial Completo")
        if not df.empty:
            # Agregamos filtros
            filtro_cat = st.multiselect("Filtrar por Categoría", df['categoria'].unique())
            df_show = df if not filtro_cat else df[df['categoria'].isin(filtro_cat)]
            st.dataframe(df_show.sort_values(by='fecha', ascending=False), use_container_width=True)
        else:
            st.write("No hay datos.")
            
    with tab3:
        st.subheader("💳 Proyección de Tarjetas")
        if not df.empty:
            # Filtramos solo tarjetas
            df_tarjeta = df[(df['medio_pago'] == 'Tarjeta Crédito') & (df['tipo'] == 'Gasto')]
            if not df_tarjeta.empty:
                st.write("Gastos realizados con tarjeta:")
                st.dataframe(df_tarjeta[['fecha', 'concepto', 'monto', 'cuotas_totales', 'cuota_actual']])
                
                total_deuda = df_tarjeta['monto'].sum()
                st.metric("Deuda Total Tarjeta (Estimada)", f"${total_deuda:,.0f}")
            else:
                st.info("No tienes gastos registrados con tarjeta.")

# ------------------------------------------------------
# 3. PANTALLA: PROYECTOS Y METAS
# ------------------------------------------------------
elif menu == "🚀 Proyectos & Metas":
    st.title("🚀 Gestión de Futuro")
    
    tab_proy, tab_metas = st.tabs(["🏗️ Proyectos (Gastos)", "🎯 Metas (Ahorro)"])
    
    # --- TAB PROYECTOS ---
    with tab_proy:
        col_input, col_view = st.columns([1, 2])
        
        with col_input:
            st.subheader("Nuevo Proyecto")
            with st.form("nuevo_proyecto"):
                p_nombre = st.text_input("Nombre (ej: Auto, Viaje)")
                p_costo = st.number_input("Costo Total", min_value=0.0)
                p_meses = st.number_input("Meses para pagar/ahorrar", 1, 60, 12)
                p_inicio = st.date_input("Fecha de Inicio")
                
                # Cálculo automático del aporte
                p_aporte = p_costo / p_meses if p_meses > 0 else 0
                st.markdown(f"**Aporte Mensual Necesario:** ${p_aporte:,.2f}")
                
                submit_proy = st.form_submit_button("Crear Proyecto")
                if submit_proy:
                    agregar_proyecto(p_nombre, p_costo, p_meses, p_inicio, p_aporte)
                    st.success("Proyecto Creado")
                    st.rerun()
                    
        with col_view:
            st.subheader("Factibilidad de Proyectos Activos")
            df_proy = obtener_proyectos()
            
            # Necesitamos saber la capacidad de ahorro real del usuario
            if not df.empty:
                ingreso_promedio = df[df['tipo']=='Ingreso']['monto'].mean() # Simplificado
                gasto_promedio = df[df['tipo']=='Gasto']['monto'].mean()
                capacidad_real = ingreso_promedio - gasto_promedio
            else:
                capacidad_real = 0
                
            st.info(f"💰 Tu capacidad de ahorro promedio estimada es: **${capacidad_real:,.2f}**")
            
            if not df_proy.empty:
                for index, row in df_proy.iterrows():
                    factible = "✅ SI" if row['aporte_mensual'] <= capacidad_real else "❌ NO (Ajustar plazo)"
                    color = "green" if row['aporte_mensual'] <= capacidad_real else "red"
                    
                    with st.expander(f"📁 {row['nombre']} - ${row['costo_total']:,.0f}"):
                        c1, c2, c3, c4 = st.columns(4)
                        c1.metric("Costo", f"${row['costo_total']:,.0f}")
                        c2.metric("Cuota Mensual", f"${row['aporte_mensual']:,.2f}")
                        c3.markdown(f"**Factibilidad:** :{color}[{factible}]")
                        
                        if c4.button("🗑️", key=f"del_proy_{row['id']}"):
                            borrar_proyecto(row['id'])
                            st.rerun()
                        
                        # Impacto en la billetera
                        impacto = (row['aporte_mensual'] / capacidad_real * 100) if capacidad_real > 0 else 100
                        st.progress(min(impacto, 100)/100)
                        st.caption(f"Este proyecto consumiría el {impacto:.1f}% de tu capacidad de ahorro actual.")
            else:
                st.write("No tienes proyectos activos.")

    # --- TAB METAS ---
    with tab_metas:
        col_m_input, col_m_view = st.columns([1, 2])
        
        with col_m_input:
            st.subheader("Nueva Meta de Ahorro")
            with st.form("nueva_meta"):
                m_nombre = st.text_input("Nombre (ej: Fondo de Emergencia)")
                m_objetivo = st.number_input("Monto Objetivo ($)", min_value=0.0)
                m_limite = st.date_input("Fecha Límite")
                
                submit_meta = st.form_submit_button("Crear Meta")
                if submit_meta:
                    agregar_meta(m_nombre, m_objetivo, m_limite)
                    st.success("Meta creada")
                    st.rerun()
        
        with col_m_view:
            st.subheader("Seguimiento de Metas")
            df_metas = obtener_metas()
            
            if not df_metas.empty:
                for index, row in df_metas.iterrows():
                    progreso = (row['monto_actual'] / row['monto_objetivo']) if row['monto_objetivo'] > 0 else 0
                    
                    with st.container():
                        st.write(f"### 🎯 {row['nombre']}")
                        cm1, cm2, cm3 = st.columns([2, 2, 1])
                        cm1.progress(min(progreso, 1.0))
                        cm1.caption(f"${row['monto_actual']:,.0f} / ${row['monto_objetivo']:,.0f} ({progreso*100:.1f}%)")
                        
                        # Actualizar saldo de la meta
                        nuevo_saldo = cm2.number_input(f"Actualizar saldo", value=float(row['monto_actual']), key=f"meta_{row['id']}")
                        if cm2.button("💾 Actualizar", key=f"btn_upd_{row['id']}"):
                            actualizar_meta(row['id'], nuevo_saldo)
                            st.rerun()
                            
                        if cm3.button("🗑️ Borrar", key=f"btn_del_meta_{row['id']}"):
                            borrar_meta(row['id'])
                            st.rerun()
                        st.divider()
            else:
                st.info("No tienes metas definidas. ¡Crea una para empezar a ahorrar!")

# ------------------------------------------------------
# 4. PANTALLA: SIMULADORES
# ------------------------------------------------------
elif menu == "📈 Simuladores":
    st.title("🔮 Laboratorio Financiero")
    
    sim_type = st.selectbox("Elegir Simulador", ["Interés Compuesto (Inversiones)", "Planificador de Compras"])
    
    if sim_type == "Interés Compuesto (Inversiones)":
        st.subheader("🚀 Proyección de Inversiones")
        c1, c2, c3 = st.columns(3)
        inicial = c1.number_input("Inversión Inicial", value=100000.0)
        mensual = c2.number_input("Aporte Mensual", value=50000.0)
        tasa = c3.number_input("Tasa Anual Estimada (%)", value=60.0)
        anios = st.slider("Años a proyectar", 1, 30, 5)
        
        # Cálculo
        meses = anios * 12
        tasa_mensual = (tasa / 100) / 12
        
        datos_sim = []
        saldo = inicial
        total_aportado = inicial
        
        for m in range(1, meses + 1):
            saldo = saldo * (1 + tasa_mensual) + mensual
            total_aportado += mensual
            if m % 12 == 0: # Guardamos año a año para gráfico limpio
                datos_sim.append({"Año": m/12, "Saldo": saldo, "Aportado": total_aportado, "Interés": saldo - total_aportado})
                
        df_sim = pd.DataFrame(datos_sim)
        
        st.metric("Patrimonio Final Estimado", f"${saldo:,.2f}", delta=f"Ganancia: ${(saldo - total_aportado):,.2f}")
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_sim['Año'], y=df_sim['Saldo'], fill='tozeroy', name='Patrimonio Total'))
        fig.add_trace(go.Scatter(x=df_sim['Año'], y=df_sim['Aportado'], fill='tozeroy', name='Dinero de tu bolsillo'))
        st.plotly_chart(fig, use_container_width=True)

    elif sim_type == "Planificador de Compras":
        st.subheader("🛒 ¿Me conviene Contado o Cuotas?")
        precio_contado = st.number_input("Precio de Contado", value=100000.0)
        precio_lista = st.number_input("Precio de Lista (Cuotas)", value=120000.0)
        cant_cuotas = st.number_input("Cantidad de Cuotas", value=12)
        inflacion_estimada = st.number_input("Inflación Mensual Estimada (%)", value=5.0)
        
        if st.button("Calcular Mejor Opción"):
            cuota = precio_lista / cant_cuotas
            # Traer cuotas a Valor Presente (VPN)
            tasa_desc = inflacion_estimada / 100
            vpn_cuotas = 0
            for i in range(1, int(cant_cuotas) + 1):
                vpn_cuotas += cuota / ((1 + tasa_desc) ** i)
            
            st.metric("Costo Real en Cuotas (VPN)", f"${vpn_cuotas:,.2f}")
            
            diff = precio_contado - vpn_cuotas
            if vpn_cuotas < precio_contado:
                st.success(f"✅ **CONVIENE CUOTAS.** Ahorras ${diff:,.2f} en términos reales (por inflación).")
            else:
                st.error(f"❌ **CONVIENE CONTADO.** Pagarías ${-diff:,.2f} de más financiando.")

# ------------------------------------------------------
# 5. PANTALLA: DATOS CRUDOS
# ------------------------------------------------------
elif menu == "📂 Datos Crudos":
    st.title("📂 Base de Datos")
    st.write("Aquí puedes ver y descargar tus registros.")
    if not df.empty:
        st.dataframe(df)
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("Descargar CSV", csv, "finanzas.csv", "text/csv")
        
        st.warning("Zona de Peligro")
        if st.button("Borrar TODOS los datos (Reset de Fábrica)"):
            conn = get_db_connection()
            conn.execute("DELETE FROM movimientos")
            conn.execute("DELETE FROM proyectos")
            conn.execute("DELETE FROM metas") # Agregado para limpiar metas también
            conn.commit()
            conn.close()
            st.success("Base de datos limpia.")
            st.rerun()
    else:
        st.write("Base de datos vacía.")