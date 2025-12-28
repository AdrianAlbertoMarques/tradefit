import streamlit as st
from datetime import date
from score import evaluate_symbol
from pro import pro_sidebar, is_pro

FREE_LIMIT_PER_DAY = 5

# Pagos
PAYPAL_LINK = "https://www.paypal.me/am33ok/2USD"
MP_ALIAS = "adrian.marques"
MP_AMOUNT_ARS = 3000

# Contacto para comprobantes
CONTACT_EMAIL = "adrian.alberto.marques@gmail.com"
CONTACT_WHATSAPP = "+54 9 11 6630 8871"

st.set_page_config(page_title="TradeFit (Swing)", layout="centered")

pro_sidebar(
    paypal_link=PAYPAL_LINK,
    mp_alias=MP_ALIAS,
    mp_amount_ars=MP_AMOUNT_ARS,
    contact_email=CONTACT_EMAIL,
    contact_whatsapp=CONTACT_WHATSAPP,
)

st.title("TradeFit — Swing Tradeability Score")
st.write("Poné un ticker (NYSE/Nasdaq) y te digo si es *tradeable* para swing con score + explicación.")
st.caption("Informativo/educativo. No es recomendación financiera.")

# ---- Freemium por sesión/día ----
today = str(date.today())
if "usage" not in st.session_state:
    st.session_state.usage = {}
if today not in st.session_state.usage:
    st.session_state.usage[today] = 0

used_today = st.session_state.usage[today]
remaining = max(0, FREE_LIMIT_PER_DAY - used_today)

if is_pro():
    st.info("Pro: ilimitado ✅ (en esta sesión)")
else:
    st.info(f"Gratis: {FREE_LIMIT_PER_DAY}/día. Te quedan: {remaining}")

symbol = st.text_input("Ticker (ej: AAPL, MSFT, TSLA)", value="AAPL").strip().upper()
run = st.button("Evaluar")

if run:
    if not symbol:
        st.error("Escribí un ticker.")
    elif (not is_pro()) and used_today >= FREE_LIMIT_PER_DAY:
        st.warning("Llegaste al límite gratis de hoy. Activá Pro en la barra lateral.")
    else:
        try:
            if not is_pro():
                st.session_state.usage[today] += 1

            res = evaluate_symbol(symbol)

            if res.label == "GREEN":
                st.success(f"{res.symbol} → Score {res.score} (GREEN)")
            elif res.label == "YELLOW":
                st.warning(f"{res.symbol} → Score {res.score} (YELLOW)")
            else:
                st.error(f"{res.symbol} → Score {res.score} (RED)")

            st.subheader("Razones")
            for r in res.reasons:
                st.write(f"• {r}")

            if res.warnings:
                st.subheader("Advertencias")
                for w in res.warnings:
                    st.write(f"• {w}")

            st.subheader("Componentes")
            st.json(res.components)

        except Exception as e:
            st.error(f"Error: {e}")
