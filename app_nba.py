import streamlit as st
import google.generativeai as genai
import json
import requests
from datetime import datetime

# Configuración de página para Diseño Responsivo (Dual PC/Móvil)
st.set_page_config(
    page_title="NBA Value Protocol - Gemini Engine",
    page_icon="🤖🏀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS personalizados para mejorar la visualización en móvil y PC
st.markdown("""
    <style>
    .val-encontrado {
        color: white;
        background-color: #28a745;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
        display: inline-block;
        margin-top: 10px;
    }
    .sin-valor {
        color: white;
        background-color: #dc3545;
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
        display: inline-block;
        margin-top: 10px;
    }
    .stCard {
        background-color: #f8f9fa;
        padding: 20px;
        border-radius: 10px;
        border: 1px solid #e9ecef;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🏆 Motor Analítico NBA - Value Bets")
st.markdown("*Análisis Cuantitativo potenciado por Gemini AI*")

# --- BARRA LATERAL (CONFIGURACIÓN) ---
with st.sidebar:
    st.header("⚙️ Configuración del Sistema")
    api_key = st.text_input("Ingresa tu API Key de Gemini:", type="password")
    
    st.markdown("---")
    st.subheader("Simulación de Cuotas Reales")
    st.info("Para comparar el Fair Value, ingresa las cuotas promedio de tu casa de apuestas (ej. Bet365, 1xBet).")
    
    # Cuotas ficticias para comparar
    cuota_real_promedio = st.number_input("Cuota de la Casa a superar:", min_value=1.01, value=1.83, step=0.01)

# --- FUNCIÓN PRINCIPAL DE IA ---
def analizar_partidos_nba():
    if not api_key:
        st.warning("⚠️ Debes proporcionar una API Key de Gemini válida en la barra lateral.")
        return None
        
    genai.configure(api_key=api_key)
    
    # Detectar dinámicamente qué modelos soporta exactamente TU llave API
    modeles_disponibles = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
    
    if not modeles_disponibles:
        st.error("No se encontraron modelos compatibles con tu llave API. Verifica que la llave sea válida.")
        return None
        
    # Preferir gemini-1.5-flash por ser rápido y de tier gratuito, si no, tomar el primero que sirva
    nombre_modelo = next((m for m in modeles_disponibles if '1.5-flash' in m), modeles_disponibles[0])
    
    model = genai.GenerativeModel(nombre_modelo)
    
    # Fecha dinámica
    fecha_actual = datetime.now().strftime("%d-%m-%Y")
    
    # Obtener partidos EN VIVO reales de hoy para evitar Alucinaciones de la IA
    partidos_hoy = "No se pudieron cargar los partidos."
    try:
        url_espn = 'http://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'
        res = requests.get(url_espn, timeout=5)
        if res.status_code == 200:
            data = res.json()
            # 'pre' = Por empezar, 'in' = En Vivo, 'post' = Terminado
            # Solo conservamos los que NO han empezado
            games = [
                event['name'] for event in data.get('events', [])
                if event.get('status', {}).get('type', {}).get('state') == 'pre'
            ]
            if games:
                partidos_hoy = ", ".join(games)
            else:
                partidos_hoy = "No hay partidos programados para hoy en la cartelera."
    except Exception:
        pass
        
    prompt = f"""
    Actúa como un analista cuantitativo experto de la NBA. Hoy es {fecha_actual}.
    CARTELERA REAL DE HOY: {partidos_hoy}.
    ⚠️ REGLA 1: SOLO PUEDES elegir jugadores que pertenezcan a los equipos mencionados en la cartelera real de hoy. 
    ⚠️ REGLA 2: No recomiendes a un jugador si sabes que está lesionado frecuentemente o descartado para este partido.
    Genera el TOP 5 de mejores jugadas de valor (Value Bets) analizando Mercados: Puntos, Rebotes, Asistencias, Stocks, Triples, 2PM.
    Devuelve la respuesta ESTRICTAMENTE en este formato JSON (sin texto adicional, sin bloques de código markdown, solo el JSON puro):
    [
      {{
        "ranking": 1,
        "jugador": "Nombre Jugador (Equipo)",
        "mercado": "Nombre Mercado",
        "linea_sugerida": 20.5,
        "probabilidad_over": 65,
        "analisis_racha": "🔥 Caliente (detalles...)",
        "factor_clave": "Detalles tácticos y matchup..."
      }},
      ... hasta 5
    ]
    """
    
    try:
        with st.spinner(f"🤖 Ejecutando análisis para los partidos en vivo ({fecha_actual})..."):
            response = model.generate_content(prompt)
            # Limpiar posible markdown
            json_str = response.text.replace("```json", "").replace("```", "").strip()
            return json.loads(json_str)
    except Exception as e:
        st.error(f"Error al conectar con Gemini: {str(e)}")
        return None

# --- VISTA PRINCIPAL ---
if st.button("🚀 Ejecutar Análisis Top 5 del Día", type="primary"):
    resultados = analizar_partidos_nba()
    
    if resultados:
        st.success("✅ Análisis completado con éxito.")
        st.markdown("### 📊 Ranking Top 5: Mejores Oportunidades del Día")
        
        # Iterar sobre las 5 jugadas
        for pick in resultados:
            # Cálculos de Cuota Justa
            prob = float(pick["probabilidad_over"])
            cuota_justa = round(100 / prob, 2)
            
            # Lógica de Valor
            tiene_valor = cuota_real_promedio > cuota_justa
            
            # Layout de Tarjetas (Responsive: Se ve en 1 columna en móvil y en fila en PC)
            with st.container():
                col1, col2 = st.columns([1, 2])
                
                with col1:
                    st.markdown(f"**#{pick['ranking']} - {pick['jugador']}**")
                    st.write(f"**Mercado:** {pick['mercado']}")
                    st.write(f"**Línea Sugerida:** {pick['linea_sugerida']}")
                    st.write(f"**Probabilidad:** {prob}%")
                    st.write(f"⚖️ **Cuota Justa (Fair Value):** {cuota_justa}")
                    
                    if tiene_valor:
                        st.markdown(f'<div class="val-encontrado">💰 VALOR ENCONTRADO (+{round((cuota_real_promedio/cuota_justa - 1)*100, 1)}% Edge)</div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="sin-valor">❌ SIN VALOR MATEMÁTICO</div>', unsafe_allow_html=True)
                
                with col2:
                    st.write(f"**Análisis de Racha:** {pick['analisis_racha']}")
                    st.info(f"**Factor Clave:** {pick['factor_clave']}")
                
                st.divider()

st.markdown("---")
st.caption("Diseñado por Antigravity. Optimizado para Linux Mint (Local) y Oppo A58 (Móvil).")
