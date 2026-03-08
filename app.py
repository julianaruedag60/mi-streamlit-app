import streamlit as st
import autogen
import time
import re
import os


# 1. Configuración de la página
st.set_page_config(page_title="Interacción de Agentes IA", page_icon="🤖", layout="wide")


# La API key se obtiene desde Streamlit Secrets o desde la variable de entorno
API_KEY = st.secrets.get("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY", ""))

st.title("🤖 Sistemas Multi Aagentes - Equipo 4: Agentes de Inteligencia Artificial")
st.markdown("Configura los agentes, lanza un tema y supervisa la interacción.")

# Inicializar variables de memoria en la sesión de Streamlit
if "chat_history" not in st.session_state:
    st.session_state.chat_history = [] 
if "agente_1" not in st.session_state:
    st.session_state.agente_1 = None
if "agente_2" not in st.session_state:
    st.session_state.agente_2 = None

# 2. Panel lateral (Sidebar)
with st.sidebar:
    st.header("⚙️ Configuración de los Agentes")
    
    st.markdown("### 🔵 Agente 1 (El que propone)")
    nombre_1 = st.text_input("Nombre Agente 1", value="Agente_1")
    rol_1 = st.text_area("Rol del Agente 1", value="", height=150, placeholder="Ej: Eres un experto en programacion...")
    
    st.markdown("### 🔴 Agente 2 (El que revisa/responde)")
    nombre_2 = st.text_input("Nombre Agente 2", value="Agente_2")
    rol_2 = st.text_area("Rol del Agente 2", value="", height=150, placeholder="Ej: Eres un crítico exigente...")
    
    st.divider()
    st.markdown("### 💬 Elige un tema y da una intrucción a los agentes")
    mensaje_inicial = st.text_area("Instrucción inicial:", value="", placeholder="Ej: Creen una campaña publicitaria para zapatos.")
    
    if st.button("🔄 Reiniciar todo", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.agente_1 = None
        st.session_state.agente_2 = None
        st.rerun()

# Limpiamos nombres y protegemos contra roles vacíos
nombre_1_limpio = re.sub(r'[^a-zA-Z0-9_-]', '_', nombre_1) if nombre_1 else "Agente_1"
nombre_2_limpio = re.sub(r'[^a-zA-Z0-9_-]', '_', nombre_2) if nombre_2 else "Agente_2"

rol_1_seguro = rol_1 if rol_1.strip() else "Eres el Agente 1. Tu trabajo es proponer una solución a la instrucción del humano."
rol_2_seguro = rol_2 if rol_2.strip() else "Eres el Agente 2. Tu trabajo es revisar la propuesta del Agente 1 y dar retroalimentación."

def renderizar_mensaje(rol_visual, nombre_mostrar, contenido, animar=False):
    with st.chat_message(rol_visual):
        st.markdown(f"**{nombre_mostrar}**")
        if animar:
            caja_texto = st.empty()
            
            # 1. Animación inicial de "pensando"
            for i in range(1, 4):
                caja_texto.markdown("✍️ Pensando" + "." * i)
                time.sleep(0.3) 
                
            # 2. Efecto de tecleo natural (palabra por palabra)
            texto_acumulado = ""
            # Separamos el contenido por espacios para imprimir palabra a palabra
            for palabra in contenido.split(" "):
                texto_acumulado += palabra + " "
                # Añadimos un cursor parpadeante ▌ al final para dar realismo
                caja_texto.markdown(texto_acumulado + "▌")
                time.sleep(0.05) # <-- Ajusta este número si quieres que teclee más rápido o lento
                
            # Mostramos el texto final sin el cursor
            caja_texto.markdown(texto_acumulado)
            
            # 3. Pausa dramática antes de que el otro agente "hable"
            time.sleep(1.5)
        else:
            st.markdown(contenido)

# 3. Dibujar historial antiguo al instante
for msg in st.session_state.chat_history:
    if msg["name"] == "Humano":
        renderizar_mensaje("user", "🧑‍💻 Humano (Tú)", msg["content"], animar=False)
    else:
        rol_visual = "user" if msg["name"] == nombre_1_limpio else "assistant"
        nombre_mostrar = nombre_1 if msg["name"] == nombre_1_limpio else nombre_2
        renderizar_mensaje(rol_visual, nombre_mostrar, msg["content"], animar=False)

if len(st.session_state.chat_history) == 0:
    if st.button("▶️ Iniciar Interacción", use_container_width=True):
        
        if not API_KEY or API_KEY.strip() == "":
            st.error("🚨 **Error:** No has configurado la API Key. Por favor, colócala al inicio del código.")
            st.stop()
            
        if not mensaje_inicial.strip():
            st.warning("⚠️ Debes escribir una instrucción en el panel izquierdo antes de iniciar.")
            st.stop()
            
        llm_config = {
            "config_list": [{"model": "gpt-4o-mini", "api_key": API_KEY}],
            "temperature": 0.8 
        }

        st.session_state.agente_1 = autogen.AssistantAgent(name=nombre_1_limpio, system_message=rol_1_seguro, llm_config=llm_config, human_input_mode="NEVER")
        st.session_state.agente_2 = autogen.AssistantAgent(name=nombre_2_limpio, system_message=rol_2_seguro, llm_config=llm_config, human_input_mode="NEVER")

        renderizar_mensaje("user", "(Tú)", mensaje_inicial, animar=False)
        st.session_state.chat_history.append({"name": "Humano", "content": mensaje_inicial})

        prompt_interno = f"El humano ha dado la siguiente instrucción: '{mensaje_inicial}'. Por favor, inicia dando tu primera propuesta o iniciativa."

        with st.spinner("Los agentes están procesando (esto puede tardar unos segundos)... ⏳"):
            try:
                st.session_state.agente_2.initiate_chat(st.session_state.agente_1, message=prompt_interno, max_turns=3)
            except Exception as e:
                st.error(f"🚨 **Error de AutoGen/OpenAI:** {e}")
                st.stop()
        
        st.divider()

        historial_ia = st.session_state.agente_2.chat_messages.get(st.session_state.agente_1, [])
        
        if len(historial_ia) > 1:
            for msg in historial_ia[1:]: 
                rol_visual = "user" if msg.get("name") == nombre_1_limpio else "assistant"
                nombre_mostrar = nombre_1 if msg.get("name") == nombre_1_limpio else nombre_2
                renderizar_mensaje(rol_visual, nombre_mostrar, msg.get("content"), animar=True)
                st.session_state.chat_history.append(msg)
                
        st.rerun()

# Intervención del Humano
if len(st.session_state.chat_history) > 0:
    instruccion_humano = st.chat_input("Confirma el resultado, pide un cambio o da una sugerencia...")
    
    if instruccion_humano:
        renderizar_mensaje("user", "🧑‍💻 Humano (Tú)", instruccion_humano, animar=False)
        st.session_state.chat_history.append({"name": "Humano", "content": instruccion_humano})
        
        prompt_agentes = f"El Humano dice: '{instruccion_humano}'. Ajusten su propuesta o continúen."
        
        mensajes_ia_anteriores = len(st.session_state.agente_2.chat_messages.get(st.session_state.agente_1, []))
        
        with st.spinner("Los agentes están procesando tu instrucción... ⏳"):
            try:
                st.session_state.agente_2.initiate_chat(st.session_state.agente_1, message=prompt_agentes, clear_history=False, max_turns=3)
            except Exception as e:
                st.error(f"🚨 **Error de AutoGen/OpenAI:** {e}")
                st.stop()
            
        historial_completo_ia = st.session_state.agente_2.chat_messages.get(st.session_state.agente_1, [])
        nuevos_mensajes = historial_completo_ia[mensajes_ia_anteriores + 1:]
        
        for msg in nuevos_mensajes:
            rol_visual = "user" if msg.get("name") == nombre_1_limpio else "assistant"
            nombre_mostrar = nombre_1 if msg.get("name") == nombre_1_limpio else nombre_2
            # Aquí se activa la animación para las respuestas tras tu intervención
            renderizar_mensaje(rol_visual, nombre_mostrar, msg.get("content"), animar=True)
            st.session_state.chat_history.append(msg)
            
        st.rerun()