import uuid
import base64
import requests
import streamlit as st
from PIL import Image
from io import BytesIO

# Configuración de página y experiencia de usuario (UX)
st.set_page_config(
    page_title="CarbonoBot | Hamburguesas a la Parrilla",
    page_icon="🍔",
    layout="wide"
)

# Estilos personalizados acordes al dominio gastronómico de "Carbono"
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1E1E1E 0%, #B22222 100%);
        padding: 1.2rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 1rem;
    }
    .order-card {
        background-color: #f8f9fa;
        border-left: 5px solid #B22222;
        padding: 1rem;
        border-radius: 8px;
        color: #1E1E1E;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-header">
    <h2>🍔 CarbonoBot — Asistente Inteligente Multimodal</h2>
    <p>Consulta nuestro menú, envía fotos de tus antojos o arma tu pedido en tiempo real.</p>
</div>
""", unsafe_allow_html=True)

# Inicialización de estado en Streamlit
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "historial" not in st.session_state:
    st.session_state.historial = [
        {
            "rol": "assistant",
            "contenido": "¡Hola! Soy **CarbonoBot** 🍔. Pregúntame por nuestro menú, métodos de pago, envíos a domicilio o sube una foto del platillo que se te antoja.",
            "meta": None
        }
    ]
if "estado_orden" not in st.session_state:
    st.session_state.estado_orden = {"carrito": [], "modalidad": None, "metodo_pago": None, "total": 0}

# ------------------------------------------------------------------------------
# BARRA LATERAL: CONEXIÓN API REST, CARRITO EN VIVO Y MONITOREO
# ------------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Conexión Backend API")
    api_url = st.text_input(
        "URL Pública API Flask (Cloudflare Tunnel):",
        value="http://localhost:5000",
        help="Pega aquí la URL https://xxxx.trycloudflare.com generada en Google Colab."
    ).rstrip("/")

    # Verificación de salud (/health)
    col_b1, col_b2 = st.columns(2)
    with col_b1:
        if st.button("🔌 Probar API"):
            try:
                r = requests.get(f"{api_url}/health", timeout=5)
                if r.status_code == 200:
                    st.success("API en línea")
                else:
                    st.error(f"Error HTTP {r.status_code}")
            except Exception as e:
                st.error("Sin conexión con API")

    with col_b2:
        if st.button("📊 Telemetría"):
            try:
                m = requests.get(f"{api_url}/metrics", timeout=5).json()
                st.info(f"Peticiones: {m['telemetria_runtime']['total_peticiones']} | Latencia: {m['telemetria_runtime']['latencia_promedio_ms']} ms")
            except Exception:
                st.warning("Telemetría no disponible")

    st.divider()

    # Resumen en vivo del Agente Deliberativo (Carrito)
    st.header("🛒 Tu Orden Actual")
    orden = st.session_state.estado_orden
    if orden["carrito"]:
        for idx, item in enumerate(orden["carrito"], 1):
            st.write(f"{idx}. **{item['nombre']}** — ${item['precio']} MXN")
        st.markdown(f"""
        <div class="order-card">
            <b>Total:</b> ${orden['total']} MXN<br>
            <b>Entrega:</b> {orden['modalidad'] or 'Pendiente ⏳'}<br>
            <b>Pago:</b> {orden['metodo_pago'] or 'Pendiente ⏳'}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.caption("Aún no has agregado productos a tu orden.")

    if st.button("🗑️ Reiniciar Orden"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.estado_orden = {"carrito": [], "modalidad": None, "metodo_pago": None, "total": 0}
        st.session_state.historial.append({
            "rol": "assistant",
            "contenido": "🔄 Orden reiniciada. ¿Qué te gustaría pedir hoy?",
            "meta": None
        })
        st.rerun()

# ------------------------------------------------------------------------------
# ÁREA PRINCIPAL: ENTRADA MULTIMODAL (IMAGEN + CHAT)
# ------------------------------------------------------------------------------
col_chat, col_vision = st.columns([2, 1])

with col_vision:
    st.subheader("📸 Reconocimiento Visual")
    st.caption("Sube una foto de hamburguesa, papas o refresco para identificarlo con ResNet50.")
    archivo_img = st.file_uploader("Adjuntar imagen (JPG/PNG)", type=["jpg", "jpeg", "png"])
    imagen_b64 = None
    if archivo_img is not None:
        img_pil = Image.open(archivo_img)
        st.image(img_pil, caption="Imagen lista para enviar", use_container_width=True)
        buf = BytesIO()
        img_pil.convert("RGB").save(buf, format="JPEG")
        imagen_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

with col_chat:
    st.subheader("💬 Conversación con CarbonoBot")

    # Botones rápidos para mejorar la UX
    st.caption("Consultas rápidas:")
    q1, q2, q3, q4 = st.columns(4)
    prompt_rapido = None
    if q1.button("📋 Ver Menú"): prompt_rapido = "Muéstrame el menú con precios"
    if q2.button("🛵 ¿Tienen envío?"): prompt_rapido = "¿Tienen envío a domicilio?"
    if q3.button("💳 Métodos de pago"): prompt_rapido = "¿Aceptan tarjeta o transferencia?"
    if q4.button("📍 Horarios"): prompt_rapido = "¿Dónde están ubicados y a qué hora abren?"

    # Renderizar historial
    for msg in st.session_state.historial:
        with st.chat_message(msg["rol"]):
            st.markdown(msg["contenido"])
            if msg.get("meta"):
                st.caption(msg["meta"])

    entrada_usuario = st.chat_input("Escribe tu mensaje aquí (ej. Quiero ordenar una hamburguesa BBQ para llevar)...")
    texto_enviar = prompt_rapido or entrada_usuario

    if texto_enviar or (imagen_b64 and st.button("📤 Enviar solo imagen al asistente")):
        texto_mostrar = texto_enviar if texto_enviar else "📸 [Imagen enviada para análisis]"
        st.session_state.historial.append({"rol": "user", "contenido": texto_mostrar, "meta": None})

        payload = {
            "session_id": st.session_state.session_id,
            "mensaje": texto_enviar or "",
            "imagen_base64": imagen_b64
        }

        try:
            resp = requests.post(f"{api_url}/chat", json=payload, timeout=15)
            if resp.status_code == 200:
                datos = resp.json()
                st.session_state.estado_orden = datos["estado_orden"]
                meta_info = f"🧠 Intención SVM: `{datos['intencion']}` ({datos['confianza_pln']*100:.1f}%)"
                if datos.get("vision"):
                    meta_info += f" | 👁️ Visión ResNet50: `{datos['vision']['clase']}` ({datos['vision']['confianza']}%)"

                st.session_state.historial.append({
                    "rol": "assistant",
                    "contenido": datos["respuesta"],
                    "meta": meta_info
                })
            else:
                error_msg = resp.json().get("error", "Error desconocido en la API")
                st.session_state.historial.append({
                    "rol": "assistant",
                    "contenido": f"⚠️ La API devolvió un error controlado: {error_msg}",
                    "meta": None
                })
        except requests.exceptions.Timeout:
            st.session_state.historial.append({
                "rol": "assistant",
                "contenido": "⏳ Tiempo de espera agotado al conectar con el servidor de inferencia. Intenta de nuevo.",
                "meta": None
            })
        except Exception as e:
            st.session_state.historial.append({
                "rol": "assistant",
                "contenido": f"🚫 No se pudo conectar con la API REST (`{api_url}`). Verifica que Google Colab y Cloudflare Tunnel estén activos.",
                "meta": None
            })
        st.rerun()
