import streamlit as st
from urllib.parse import quote

# Clave Pro
PRO_KEY = "pro-am33ok-2026"


def is_pro() -> bool:
    return st.session_state.get("is_pro", False)


def _wa_number_for_link(phone: str) -> str:
    # '+54 9 11 6630 8871' -> '5491166308871'
    return "".join(ch for ch in phone if ch.isdigit())


def pro_sidebar(
    paypal_link: str,
    mp_alias: str,
    mp_amount_ars: int,
    contact_email: str,
    contact_whatsapp: str,
):
    st.sidebar.header("Plan Pro")

    if is_pro():
        st.sidebar.success("Pro activo ✅ (ilimitado en esta sesión)")
        if st.sidebar.button("Desactivar Pro"):
            st.session_state.is_pro = False
            st.rerun()
        st.sidebar.caption("Nota: si cerrás el navegador o se reinicia la app, vas a tener que reactivar Pro.")
        return

    st.sidebar.write("Gratis: 5 evaluaciones/día")
    st.sidebar.write("Pro: ilimitado (en esta sesión)")

    st.sidebar.markdown("---")
    st.sidebar.subheader("Pagar (elegí una opción)")

    st.sidebar.markdown("**Opción A — PayPal (2 USD)**")
    st.sidebar.markdown(f"[Pagar con PayPal]({paypal_link})")

    st.sidebar.markdown("**Opción B — Mercado Pago (Argentina)**")
    st.sidebar.write(f"Transferí **${mp_amount_ars} ARS** al alias:")
    st.sidebar.code(mp_alias)

    st.sidebar.markdown("---")
    st.sidebar.subheader("Enviar comprobante (para recibir la clave)")

    default_msg = (
        "Hola! Pagué Pro de TradeFit.\n"
        "Método: (PayPal / Mercado Pago)\n"
        "Monto: (2 USD / $3000 ARS)\n"
        "Adjunto comprobante. Gracias!"
    )

    subject = "Comprobante pago Pro - TradeFit"
    mailto = f"mailto:{contact_email}?subject={quote(subject)}&body={quote(default_msg)}"

    wa_num = _wa_number_for_link(contact_whatsapp)
    wa_link = f"https://wa.me/{wa_num}?text={quote(default_msg)}"

    st.sidebar.write(f"📧 **Email:** {contact_email}")
    st.sidebar.markdown(f"[Abrir email listo para enviar]({mailto})")

    st.sidebar.write(f"📲 **WhatsApp:** {contact_whatsapp}")
    st.sidebar.markdown(f"[Abrir WhatsApp con mensaje listo]({wa_link})")

    st.sidebar.caption("En el comprobante idealmente que se vea: monto, fecha/hora y nombre/ID del pagador.")

    st.sidebar.markdown("---")
    st.sidebar.subheader("Activar Pro")
    st.sidebar.write("Cuando te enviemos la clave, pegala acá:")

    key = st.sidebar.text_input("Clave Pro", type="password", placeholder="Pegá la clave acá")

    if st.sidebar.button("Activar"):
        if key.strip() == PRO_KEY:
            st.session_state.is_pro = True
            st.sidebar.success("Pro activado ✅")
            st.rerun()
        else:
            st.sidebar.error("Clave incorrecta.")
