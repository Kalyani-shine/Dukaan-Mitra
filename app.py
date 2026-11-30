"""Dukaan-Mitra – Voice-First Smart Business Assistant for Retail & Kirana Stores.
Clean, modern SaaS-style dashboard inspired by minimalist executive layouts.
"""
import hashlib
import html
import io
import os
import uuid
from datetime import date, datetime, timedelta
from datetime import time as dtime

import altair as alt
import pandas as pd
import streamlit as st

import assistant as ai
import database as db
import voice

try:
    import segno  # QR codes
except Exception:
    segno = None

# =========================================================================== page config
st.set_page_config(
    page_title="Dukaan-Mitra | Smart Business Assistant",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="expanded",
)

inr, fq = ai.inr, ai.fq

SHOP_PAGES = [
    "📊 Dashboard",
    "🎙️ Voice Assistant",
    "🧾 Sales",
    "💸 Expenses",
    "📦 Inventory",
    "📒 Udhaar",
    "👥 Customers",
    "📈 Reports",
    "🔳 QR Code",
    "⚙️ Settings",
]

CUST_PAGES = [
    "🛍️ Shopping Assistant",
    "🔎 Browse Products",
    "📍 Switch Store",
]

SHOP_ID = None
SHOP = None
OWNER = None


@st.cache_resource
def boot():
    db.init_db()
    return True


boot()

# =========================================================================== design system & CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, button, input, textarea, select {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

[data-testid="stToolbar"], [data-testid="stDecoration"], footer {
    display: none !important;
}

header[data-testid="stHeader"] {
    background: transparent !important;
}

/* Main background: warm light grey / off-white */
.stApp {
    background-color: #F7F6F2 !important;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 3.5rem !important;
    max-width: 1280px !important;
}

/* Headings */
h1, h2, h3, h4 {
    color: #1E1B24 !important;
    letter-spacing: -0.02em;
    font-weight: 700;
}

/* Sidebar styling: dark navy */
section[data-testid="stSidebar"] {
    background: #0F172A !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}

section[data-testid="stSidebar"] * {
    color: #E2E8F0;
}

section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stRadio label {
    color: #94A3B8 !important;
}

/* Sidebar navigation radio buttons */
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
    padding: 10px 14px !important;
    border-radius: 12px !important;
    margin-bottom: 3px !important;
    width: 100% !important;
    cursor: pointer !important;
    transition: all 0.15s ease !important;
    color: #CBD5E1 !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
    background: rgba(255, 255, 255, 0.06) !important;
    color: #FFFFFF !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {
    display: none !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: rgba(13, 148, 136, 0.18) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    border-left: 3px solid #0D9488 !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.2) !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) * {
    color: #FFFFFF !important;
}

/* Primary buttons: clean teal accent */
[data-testid="stBaseButton-primary"], .stButton > button[kind="primary"] {
    background: #0D9488 !important;
    border: none !important;
    color: #FFFFFF !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.25rem !important;
    box-shadow: 0 2px 8px rgba(13, 148, 136, 0.25) !important;
    transition: all 0.15s ease !important;
}

[data-testid="stBaseButton-primary"]:hover, .stButton > button[kind="primary"]:hover {
    background: #0F766E !important;
    box-shadow: 0 4px 12px rgba(13, 148, 136, 0.35) !important;
}

[data-testid="stBaseButton-secondary"], .stButton > button[kind="secondary"] {
    background: #FFFFFF !important;
    border: 1px solid #E5E1D8 !important;
    color: #37323E !important;
    border-radius: 12px !important;
    font-weight: 500 !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03) !important;
}

[data-testid="stBaseButton-secondary"]:hover, .stButton > button[kind="secondary"]:hover {
    border-color: #0D9488 !important;
    color: #0D9488 !important;
}

/* Sidebar buttons */
section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {
    background: rgba(255, 255, 255, 0.06) !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    color: #FFFFFF !important;
}

section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {
    background: rgba(255, 255, 255, 0.12) !important;
}

/* Form inputs */
input, textarea, select {
    border-radius: 10px !important;
    border: 1px solid #E5E1D8 !important;
    background-color: #FFFFFF !important;
    color: #1E1B24 !important;
}

input:focus, textarea:focus, select:focus {
    border-color: #0D9488 !important;
    box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.15) !important;
}

/* Custom SaaS Cards */
.dm-card {
    background: #FFFFFF;
    border: 1px solid #ECE8E1;
    border-radius: 18px;
    padding: 20px 22px;
    box-shadow: 0 2px 14px rgba(35, 22, 42, 0.03);
    margin-bottom: 16px;
}

.dm-metric-card {
    background: #FFFFFF;
    border: 1px solid #ECE8E1;
    border-radius: 18px;
    padding: 18px 20px;
    box-shadow: 0 2px 12px rgba(35, 22, 42, 0.03);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
}

.dm-metric-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
}

.dm-metric-label {
    font-size: 13px;
    color: #7A7382;
    font-weight: 500;
}

.dm-metric-icon {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
    background: #F4F1EC;
}

.dm-metric-value {
    font-size: 24px;
    font-weight: 700;
    color: #1E1B24;
    line-height: 1.15;
    margin-bottom: 4px;
}

.dm-metric-sub {
    font-size: 12px;
    color: #8C8494;
    font-weight: 400;
}

/* Header greeting */
.dm-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 20px;
    padding-bottom: 14px;
    border-bottom: 1px solid #EAE6DF;
}

.dm-title {
    font-size: 26px;
    font-weight: 700;
    color: #1E1B24;
    margin: 0;
}

.dm-subtitle {
    font-size: 13.5px;
    color: #7A7382;
    margin: 2px 0 0;
}

.dm-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
}

.dm-pill.teal {
    background: #F0FDFA;
    color: #0F766E;
    border: 1px solid #CCFBF1;
}

.dm-pill.plum {
    background: #F5EEF8;
    color: #4A2E55;
    border: 1px solid #EAD8F0;
}

.dm-pill.amber {
    background: #FFFBEB;
    color: #B45309;
    border: 1px solid #FDE68A;
}

.dm-pill.red {
    background: #FEF2F2;
    color: #B91C1C;
    border: 1px solid #FECACA;
}

/* Sidebar branding */
.dm-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 4px 16px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    margin-bottom: 14px;
}

.dm-brand .logo-icon {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #0D9488;
    color: #FFFFFF;
    font-size: 20px;
}

.dm-brand .name {
    font-size: 18px;
    font-weight: 700;
    color: #FFFFFF !important;
    line-height: 1.15;
}

.dm-brand .tag {
    font-size: 11px;
    color: #A99FB2 !important;
}

.dm-active-shop-box {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 10px 12px;
    margin-bottom: 14px;
}

/* Voice panel */
.dm-mic-orb {
    width: 88px;
    height: 88px;
    border-radius: 50%;
    background: linear-gradient(135deg, #0D9488, #0F766E);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 38px;
    color: #FFFFFF;
    box-shadow: 0 10px 25px rgba(13, 148, 136, 0.35);
    margin: 10px auto;
}

.dm-result-card {
    background: #FFFFFF;
    border-left: 4px solid #0D9488;
    border-radius: 12px;
    padding: 14px 18px;
    margin-top: 14px;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.03);
}

.dm-result-card.err {
    border-left-color: #F59E0B;
}

/* Auth container */
.dm-auth-wrap {
    max-width: 500px;
    margin: 30px auto;
}

.dm-auth-card {
    background: #FFFFFF;
    border: 1px solid #ECE8E1;
    border-radius: 22px;
    padding: 34px 38px;
    box-shadow: 0 8px 30px rgba(35, 22, 42, 0.05);
}

/* Empty state */
.dm-empty {
    text-align: center;
    color: #9CA3AF;
    padding: 24px 12px;
}
.dm-empty .icon {
    font-size: 32px;
    margin-bottom: 6px;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# =========================================================================== UI helper functions
def esc(x):
    return html.escape(str(x)).replace("\n", "<br>")


def header(title, sub=""):
    st.markdown(
        f'<div class="dm-header"><div><p class="dm-title">{title}</p>'
        f'<p class="dm-subtitle">{sub}</p></div></div>',
        unsafe_allow_html=True,
    )


def section(title):
    st.markdown(
        f'<div style="font-size:15px;font-weight:600;color:#1E1B24;margin:12px 0 8px;">{title}</div>',
        unsafe_allow_html=True,
    )


def empty(icon, text):
    st.markdown(
        f'<div class="dm-card dm-empty"><div class="icon">{icon}</div>{text}</div>',
        unsafe_allow_html=True,
    )


def flash(kind, msg):
    st.session_state["_flash"] = (kind, msg)


def show_flash():
    f = st.session_state.pop("_flash", None)
    if f:
        {"success": st.success, "error": st.error, "warning": st.warning}.get(f[0], st.info)(f[1])
        st.toast(f[1], icon="✅" if f[0] == "success" else "⚠️")


def go(page):
    key = "nav_shop" if st.session_state.get("mode") == "shop" else "nav_cust"
    st.session_state[key] = page


def set_mode(m):
    st.session_state["mode"] = m


def date_range(label, key, days=30):
    today = date.today()
    val = st.date_input(label, value=(today - timedelta(days=days), today), key=key)
    if isinstance(val, (tuple, list)):
        if len(val) == 2:
            return val[0].strftime("%Y-%m-%d"), val[1].strftime("%Y-%m-%d")
        return val[0].strftime("%Y-%m-%d"), val[0].strftime("%Y-%m-%d")
    return val.strftime("%Y-%m-%d"), val.strftime("%Y-%m-%d")


def mask_phone(p):
    return ("•" * max(len(p) - 3, 0) + p[-3:]) if p else "—"


def stock_status(p):
    return "🔴 Out" if p["stock"] <= 0 else ("🟠 Low" if p["stock"] <= p["min_stock"] else "🟢 OK")


def quick_demo_login():
    """1-click instant login for hackathon evaluators & demo testing."""
    owner = db.authenticate("demo", "demo123")
    if owner:
        st.session_state["owner"] = owner
        st.session_state["mode"] = "shop"
        st.session_state["nav_shop"] = "📊 Dashboard"
        st.session_state.pop("active_shop", None)
        flash("success", "Welcome back, Demo Shopkeeper! Explore your live store dashboard.")


# =========================================================================== modern chart generators
def sales_trend_chart(df, height=240):
    """Clean curved line chart with subtle area gradient fill matching the reference design."""
    if df.empty:
        return None
    base = alt.Chart(df).encode(
        x=alt.X("Day:N", sort=None, title=None, axis=alt.Axis(labelColor="#7A7382", tickColor="transparent", domainColor="#EAE6DF")),
        y=alt.Y("Amount:Q", title=None, axis=alt.Axis(labelColor="#7A7382", gridColor="#F0ECE4", domainColor="transparent")),
        tooltip=["Day", "Amount"],
    )
    area = base.mark_area(
        interpolate="monotone",
        color="#23172A",
        opacity=0.08,
    )
    line = base.mark_line(
        interpolate="monotone",
        color="#23172A",
        strokeWidth=2.5,
    )
    points = base.mark_circle(
        size=45,
        color="#0D9488",
    )
    return (area + line + points).properties(height=height)


def expenses_bar_chart(df, height=240):
    """Clean vertical bar chart with rounded tops in modern muted tones."""
    if df.empty:
        return None
    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#0D9488")
        .encode(
            x=alt.X("Day:N", sort=None, title=None, axis=alt.Axis(labelColor="#7A7382", tickColor="transparent", domainColor="#EAE6DF")),
            y=alt.Y("Amount:Q", title=None, axis=alt.Axis(labelColor="#7A7382", gridColor="#F0ECE4", domainColor="transparent")),
            tooltip=["Day", "Amount"],
        )
        .properties(height=height)
    )
    return chart


# =========================================================================== voice interaction panel
def process_command(text, mode):
    res = ai.run_shopkeeper(text, SHOP_ID) if mode == "shop" else ai.run_customer(text, st.session_state["sid"], SHOP_ID)
    res = {**res, "heard": text, "spoken": False}
    st.session_state[f"result_{mode}"] = res
    st.session_state.setdefault(f"history_{mode}", []).insert(0, res)
    st.session_state[f"history_{mode}"] = st.session_state[f"history_{mode}"][:8]


def queue_example(cmd, mode):
    st.session_state[f"pending_{mode}"] = cmd


def voice_panel(mode):
    examples = ai.EXAMPLES_SHOP if mode == "shop" else ai.EXAMPLES_CUST
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown(
            '<div style="font-size:15px;color:#4A4553;margin-bottom:8px;">'
            "Speak naturally into your microphone or type a command below. "
            "Dukaan-Mitra records sales, expenses, stock, and udhaar automatically.</div>",
            unsafe_allow_html=True,
        )
    with c2:
        lang_label = st.selectbox("🌐 Speaking Language", list(voice.LANGS), key=f"lang_{mode}")

    st.markdown('<div class="dm-mic-orb">🎙️</div>', unsafe_allow_html=True)

    pending = st.session_state.pop(f"pending_{mode}", None)
    if pending:
        process_command(pending, mode)

    if hasattr(st, "audio_input"):
        audio = st.audio_input("Tap microphone to record voice command", key=f"audio_{mode}")
        if audio is not None:
            data = audio.getvalue()
            digest = hashlib.md5(data).hexdigest()
            if st.session_state.get(f"hash_{mode}") != digest:
                st.session_state[f"hash_{mode}"] = digest
                with st.spinner("Understanding your voice..."):
                    text, err = voice.transcribe(data, voice.LANGS[lang_label])
                if err:
                    st.session_state[f"result_{mode}"] = {
                        "ok": False,
                        "intent": "voice_error",
                        "heard": "(Audio not recognized)",
                        "message": err,
                        "spoken": True,
                    }
                else:
                    process_command(text, mode)
    else:
        st.info("Browser audio recorder not supported in this environment; you can type commands below.")

    with st.form(f"typed_{mode}", clear_on_submit=True):
        f1, f2 = st.columns([5, 1])
        typed = f1.text_input("Or type command", placeholder="e.g. I sold rice for 500 rupees", label_visibility="collapsed")
        if f2.form_submit_button("Execute ▶", use_container_width=True) and typed.strip():
            process_command(typed.strip(), mode)

    section("💡 Quick Voice Prompts")
    cols = st.columns(2)
    for i, ex in enumerate(examples[:6]):
        cols[i % 2].button(
            f"💬 {ex}",
            key=f"ex_{mode}_{i}",
            on_click=queue_example,
            args=(ex, mode),
            use_container_width=True,
        )

    res = st.session_state.get(f"result_{mode}")
    if not res:
        empty("🎙️", "Recognized voice commands and their database actions will appear here.")
        return

    cls = "" if res["ok"] else "err"
    status_pill = (
        '<span class="dm-pill teal">✅ Action Done</span>'
        if res["ok"]
        else '<span class="dm-pill amber">⚠️ Needs Attention</span>'
    )
    intent = res["intent"].replace("_", " ").title()
    st.markdown(
        f'<div class="dm-result-card {cls}">'
        f'<div style="font-size:12px;color:#7A7382;font-weight:600;">VOICE INPUT</div>'
        f'<div style="font-size:16px;font-weight:700;color:#1E1B24;margin:4px 0 8px;">“{esc(res["heard"])}”</div>'
        f'{status_pill} <span class="dm-pill plum">Intent: {esc(intent)}</span>'
        f'<div style="font-size:14.5px;color:#37323E;margin-top:10px;line-height:1.5;">{esc(res["message"])}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    voice.speak(res["message"], auto=not res["spoken"])
    res["spoken"] = True


# =========================================================================== LOGIN PORTAL (FIRST SCREEN)
def page_login_portal():
    st.markdown('<div class="dm-auth-wrap">', unsafe_allow_html=True)
    st.markdown(
        '<div class="dm-auth-card">'
        '<div style="text-align:center;margin-bottom:20px;">'
        '<div style="display:inline-flex;width:48px;height:48px;border-radius:14px;background:#0D9488;color:#fff;'
        'align-items:center;justify-content:center;font-size:24px;margin-bottom:10px;">🎙️</div>'
        '<h2 style="margin:0;font-size:26px;">Dukaan-Mitra</h2>'
        '<p style="color:#7A7382;font-size:13.5px;margin:4px 0 0;">Your Shop, Your Voice, Your Business.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    portal_type = st.radio(
        "Select Portal",
        ["🏪 Shopkeeper Portal", "🛒 Customer Portal"],
        horizontal=True,
        label_visibility="collapsed",
        key="auth_portal_radio",
    )
    st.write("")

    if "Shopkeeper" in portal_type:
        tab_login, tab_signup = st.tabs(["Sign In", "Register New Store"])
        with tab_login:
            st.button(
                "🚀 Quick Demo Login (Instant Access)",
                type="primary",
                use_container_width=True,
                on_click=quick_demo_login,
                key="btn_quick_demo_top",
            )
            st.caption("One click logs in as the pre-loaded storekeeper (no typing required).")
            st.write("")
            with st.form("form_shop_login"):
                u = st.text_input("Username / Email", placeholder="e.g. demo")
                p = st.text_input("Password", type="password", placeholder="••••••••")
                if st.form_submit_button("Sign In to Dashboard", type="primary", use_container_width=True):
                    owner = db.authenticate(u, p)
                    if owner:
                        st.session_state["owner"] = owner
                        st.session_state["mode"] = "shop"
                        st.session_state["nav_shop"] = "📊 Dashboard"
                        st.rerun()
                    st.error("Invalid username or password. (Demo: username 'demo', password 'demo123')")

        with tab_signup:
            with st.form("form_shop_register"):
                st.markdown("**Account Information**")
                name = st.text_input("Full Name", placeholder="e.g. Ramesh Kumar")
                uname = st.text_input("Choose Username", placeholder="e.g. ramesh_kirana")
                p1 = st.text_input("Password (min 6 characters)", type="password")
                p2 = st.text_input("Confirm Password", type="password")
                st.markdown("**First Store Details**")
                sname = st.text_input("Store Name", placeholder="e.g. Ramesh Kirana & General Store")
                stype = st.selectbox("Store Type", db.SHOP_TYPES)
                saddr = st.text_area("Store Address", placeholder="Street, Area, City", height=70)
                scontact = st.text_input("Contact Phone / WhatsApp")
                sample_data = st.checkbox("Pre-fill with sample inventory and transactions", value=True)

                if st.form_submit_button("Create Account & Store", type="primary", use_container_width=True):
                    if not uname.strip() or not name.strip() or not sname.strip():
                        st.error("Please fill in all required fields.")
                    elif p1 != p2:
                        st.error("Passwords do not match.")
                    elif len(p1) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        try:
                            oid = db.create_owner(uname.strip(), name.strip(), p1)
                            db.create_shop(
                                oid,
                                sname.strip(),
                                saddr.strip() or "Not provided",
                                scontact.strip() or "Not provided",
                                stype,
                                "08:00",
                                "21:00",
                                sample=sample_data,
                            )
                            st.session_state["owner"] = db.authenticate(uname.strip(), p1)
                            st.session_state["mode"] = "shop"
                            st.session_state["nav_shop"] = "📊 Dashboard"
                            flash("success", "Account and store created successfully!")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
    else:
        # Customer Portal
        st.markdown("**Find and Enter Your Local Store**")
        st.caption("Check real-time prices, stock availability, shelf locations, and build a shopping list.")
        search_q = st.text_input("🔍 Search Store Name or Area", placeholder="e.g. Lakshmi Kirana, Ring Road")
        shops = db.search_shops(search_q)
        if not shops:
            empty("🔎", "No store found matching your search.")
        else:
            for s in shops[:4]:
                state_txt = "🟢 Open" if db.is_open_now(s) else "🔴 Closed"
                st.markdown(
                    f'<div style="border:1px solid #EAE6DF;border-radius:12px;padding:12px 14px;margin-bottom:10px;background:#FAF9F6;">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                    f'<span style="font-weight:700;color:#1E1B24;">🏪 {esc(s["name"])}</span>'
                    f'<span class="dm-pill plum">{s["shop_code"]}</span></div>'
                    f'<div style="font-size:12.5px;color:#7A7382;margin-top:4px;">📍 {esc(s["address"])} · {state_txt}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.button(
                    f"Enter {s['name']} →",
                    key=f"cust_enter_{s['id']}",
                    use_container_width=True,
                    type="primary",
                    on_click=lambda sid=s["id"]: st.session_state.update(mode="cust", cust_shop_id=sid, nav_cust="🛍️ Shopping Assistant"),
                )

    st.markdown("</div></div>", unsafe_allow_html=True)


# =========================================================================== DASHBOARD OVERVIEW
def page_dashboard():
    today = db.today_str()
    s_total, s_n = db.sales_summary(SHOP_ID, today, today)
    e_total = db.expense_total(SHOP_ID, today, today)
    prods = db.list_products(SHOP_ID)
    low = db.low_stock(SHOP_ID)
    customers = db.list_customers(SHOP_ID)
    debtors = [c for c in customers if c["balance"] > 0]
    outstanding = sum(c["balance"] for c in debtors)

    # Clean Header
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else ("Good afternoon" if hour < 17 else "Good evening")
    state_pill = '<span class="dm-pill teal">🟢 Store Open</span>' if db.is_open_now(SHOP) else '<span class="dm-pill red">🔴 Store Closed</span>'

    st.markdown(
        f'<div class="dm-header">'
        f'<div><p class="dm-title">{greeting}, {esc(OWNER["full_name"].split()[0])}</p>'
        f'<p class="dm-subtitle">Managing <b>{esc(SHOP["name"])}</b> · {SHOP["shop_code"]} · {SHOP["shop_type"]}</p></div>'
        f'<div style="display:flex;align-items:center;gap:8px;">{state_pill}'
        f'<span class="dm-pill plum">📅 {date.today().strftime("%d %b %Y")}</span></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # 5 Summary Cards in a neat responsive row
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.markdown(
            f'<div class="dm-metric-card">'
            f'<div class="dm-metric-header"><span class="dm-metric-label">Today\'s Sales</span>'
            f'<span class="dm-metric-icon">💰</span></div>'
            f'<div class="dm-metric-value">{inr(s_total)}</div>'
            f'<div class="dm-metric-sub">{s_n} sales recorded today</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="dm-metric-card">'
            f'<div class="dm-metric-header"><span class="dm-metric-label">Total Expenses</span>'
            f'<span class="dm-metric-icon">💸</span></div>'
            f'<div class="dm-metric-value">{inr(e_total)}</div>'
            f'<div class="dm-metric-sub">Daily operational costs</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f'<div class="dm-metric-card">'
            f'<div class="dm-metric-header"><span class="dm-metric-label">Inventory Items</span>'
            f'<span class="dm-metric-icon">📦</span></div>'
            f'<div class="dm-metric-value">{len(prods)}</div>'
            f'<div class="dm-metric-sub">{"⚠️ " + str(len(low)) + " low on stock" if low else "All items healthy"}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f'<div class="dm-metric-card">'
            f'<div class="dm-metric-header"><span class="dm-metric-label">Pending Udhaar</span>'
            f'<span class="dm-metric-icon">📒</span></div>'
            f'<div class="dm-metric-value">{inr(outstanding)}</div>'
            f'<div class="dm-metric-sub">Across {len(debtors)} customer ledger(s)</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with m5:
        st.markdown(
            f'<div class="dm-metric-card">'
            f'<div class="dm-metric-header"><span class="dm-metric-label">Total Customers</span>'
            f'<span class="dm-metric-icon">👥</span></div>'
            f'<div class="dm-metric-value">{len(customers)}</div>'
            f'<div class="dm-metric-sub">Registered store profiles</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.write("")

    # Analytics Row: Sales Curve (Left) + Expenses Bar Chart (Right) - Inspired by Reference Image
    c_left, c_right = st.columns([1.25, 1])
    with c_left:
        st.markdown(
            '<div class="dm-card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
            '<div><span style="font-weight:700;color:#1E1B24;font-size:16px;">Sales Overview</span><br>'
            '<span style="font-size:12.5px;color:#7A7382;">Daily revenue trajectory (Last 7 Days)</span></div>'
            '<span class="dm-pill teal">Revenue Trend</span></div>',
            unsafe_allow_html=True,
        )
        sales_data = pd.DataFrame(db.daily_sales(SHOP_ID, 7))
        ch = sales_trend_chart(sales_data, height=210)
        if ch:
            st.altair_chart(ch, use_container_width=True)
        else:
            empty("📈", "No sales data recorded in this period.")
        st.markdown("</div>", unsafe_allow_html=True)

    with c_right:
        st.markdown(
            '<div class="dm-card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
            '<div><span style="font-weight:700;color:#1E1B24;font-size:16px;">Expense Analysis</span><br>'
            '<span style="font-size:12.5px;color:#7A7382;">Operational expenses (Last 7 Days)</span></div>'
            '<span class="dm-pill plum">Cost Flow</span></div>',
            unsafe_allow_html=True,
        )
        exp_data = pd.DataFrame(db.daily_expenses(SHOP_ID, 7))
        ch_exp = expenses_bar_chart(exp_data, height=210)
        if ch_exp:
            st.altair_chart(ch_exp, use_container_width=True)
        else:
            empty("💸", "No expense records logged in this period.")
        st.markdown("</div>", unsafe_allow_html=True)

    # Operations Row: Recent Transactions Table (Left) + Alerts & Quick Actions (Right)
    t_left, t_right = st.columns([1.35, 1])
    with t_left:
        st.markdown(
            '<div class="dm-card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
            '<span style="font-weight:700;color:#1E1B24;font-size:16px;">Recent Transactions</span>'
            '<span class="dm-pill plum">Live Ledger</span></div>',
            unsafe_allow_html=True,
        )
        recent = db.list_sales(SHOP_ID, "2000-01-01", today)[:6]
        if recent:
            df = pd.DataFrame([
                {
                    "Time": r["created_at"][11:16] if len(r["created_at"]) >= 16 else r["created_at"],
                    "Customer": r["customer"] or "Walk-in",
                    "Items": r["items"],
                    "Payment": r["payment_type"].capitalize(),
                    "Amount": inr(r["total"]),
                }
                for r in recent
            ])
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            empty("🧾", "No transactions yet. Record your first sale by voice or form.")
        st.markdown("</div>", unsafe_allow_html=True)

    with t_right:
        st.markdown(
            '<div class="dm-card"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
            '<span style="font-weight:700;color:#1E1B24;font-size:16px;">Stock Health & Alerts</span>'
            f'<span class="dm-pill {"amber" if low else "teal"}">{"⚠️ " + str(len(low)) + " Low" if low else "All Healthy"}</span></div>',
            unsafe_allow_html=True,
        )
        if low:
            for p in low[:4]:
                st.markdown(
                    f'<div style="display:flex;justify-content:space-between;align-items:center;padding:7px 0;border-bottom:1px solid #F0ECE4;">'
                    f'<span style="font-weight:600;color:#1E1B24;font-size:13.5px;">{esc(p["name"])}</span>'
                    f'<span class="dm-pill amber">{fq(p["stock"])} {p["unit"]} left</span></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div style="color:#0F766E;font-size:13.5px;padding:6px 0;">'
                "✅ All catalog items are maintained above minimum threshold levels.</div>",
                unsafe_allow_html=True,
            )

        st.write("")
        section("⚡ Quick Actions")
        q1, q2 = st.columns(2)
        q1.button("🎙️ Voice Assistant", type="primary", use_container_width=True, on_click=go, args=("🎙️ Voice Assistant",), key="q_voice")
        q2.button("🧾 Record Sale", use_container_width=True, on_click=go, args=("🧾 Sales",), key="q_sale")
        q3, q4 = st.columns(2)
        q3.button("💸 Add Expense", use_container_width=True, on_click=go, args=("💸 Expenses",), key="q_exp")
        q4.button("📒 Udhaar Ledger", use_container_width=True, on_click=go, args=("📒 Udhaar Management",), key="q_udh")
        st.markdown("</div>", unsafe_allow_html=True)


# =========================================================================== VOICE ASSISTANT PAGE
def page_voice_shop():
    header("🎙️ Voice Assistant", "Hands-free natural spoken commands for shop management")
    voice_panel("shop")


# =========================================================================== SALES PAGE
def page_sales():
    header("🧾 Sales Management", "Record new transactions, view history, and inspect revenue")
    tab1, tab2, tab3 = st.tabs(["➕ New Sale", "📜 Sales History", "📊 Sales Summary"])

    with tab1:
        cart = st.session_state.setdefault("cart", [])
        products = db.list_products(SHOP_ID)
        if not products:
            empty("📦", "Your inventory has no products yet. Add products in Inventory first.")
        else:
            c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2])
            sel = c1.selectbox(
                "Product",
                products,
                key="sale_prod_sel",
                format_func=lambda p: f"{p['name']} — {inr(p['price'])}/{p['unit']} ({fq(p['stock'])} in stock)",
            )
            qty = c2.number_input("Qty", min_value=0.1, value=1.0, step=1.0, key=f"sale_qty_{sel['id']}")
            price = c3.number_input("Price (₹)", min_value=0.0, value=float(sel["price"]), key=f"sale_pr_{sel['id']}")
            c4.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            if c4.button("➕ Add to Bill", use_container_width=True):
                cart.append({"product_id": sel["id"], "name": sel["name"], "qty": qty, "price": price, "unit": sel["unit"]})
                if qty > sel["stock"]:
                    st.warning(f"Only {fq(sel['stock'])} {sel['unit']} of {sel['name']} in stock — stock will drop to 0.")
                st.rerun()

        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section("🧺 Current Bill Items")
        if not cart:
            empty("🧺", "Your bill is currently empty. Select a product above to add items.")
        else:
            for i, it in enumerate(cart):
                a, b, c = st.columns([5, 2, 1])
                a.write(f"**{it['name']}** — {fq(it['qty'])} {it['unit']} × {inr(it['price'])}")
                b.write(inr(it["qty"] * it["price"]))
                if c.button("✖", key=f"rm_bill_{i}"):
                    cart.pop(i)
                    st.rerun()
            total = sum(i["qty"] * i["price"] for i in cart)
            st.markdown(f"### Total: {inr(total)}")
            customers = db.list_customers(SHOP_ID)
            d1, d2 = st.columns(2)
            cust = d1.selectbox(
                "Customer Profile (Optional)",
                [None] + customers,
                key="sale_cust_opt",
                format_func=lambda c: "Walk-in Customer" if c is None else f"{c['name']} (Owes: {inr(c['balance'])})",
            )
            pay = d2.radio("Payment Method", ["Cash / Online UPI", "Udhaar (Store Credit)"], horizontal=True, key="sale_pay_mode")
            note = st.text_input("Transaction Note (Optional)", key="sale_note_input")
            b1, b2 = st.columns(2)
            if b1.button("✅ Confirm & Save Sale", type="primary", use_container_width=True):
                try:
                    sid = db.record_sale(
                        SHOP_ID,
                        cart,
                        cust["id"] if cust else None,
                        "credit" if pay.startswith("Udhaar") else "cash",
                        note,
                    )
                    st.session_state["cart"] = []
                    flash("success", f"Sale #{sid} saved successfully for {inr(total)}. Inventory updated.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
            if b2.button("🗑️ Clear Bill", use_container_width=True):
                st.session_state["cart"] = []
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with tab2:
        start, end = date_range("Select Date Range", "sales_history_rng", 30)
        f1, f2 = st.columns([3, 1])
        search = f1.text_input("🔍 Search by item, customer, note, or ID", key="sales_hist_q")
        pay_f = f2.selectbox("Payment Type", ["All", "cash", "credit"], key="sales_hist_pay")
        rows = db.list_sales(SHOP_ID, start, end, None if pay_f == "All" else pay_f, search)
        if not rows:
            empty("🔎", "No transactions found matching the selected filters.")
        else:
            st.caption(f"{len(rows)} transaction(s) found · Total revenue: {inr(sum(r['total'] for r in rows))}")
            df = pd.DataFrame([
                {
                    "#": r["id"],
                    "Date & Time": r["created_at"],
                    "Items": r["items"],
                    "Customer": r["customer"] or "Walk-in",
                    "Payment": r["payment_type"].capitalize(),
                    "Total": inr(r["total"]),
                    "Note": r["note"] or "",
                }
                for r in rows
            ])
            st.dataframe(df, hide_index=True, use_container_width=True)
            with st.expander("🗑️ Delete a Transaction Record"):
                pick = st.selectbox(
                    "Select Transaction to Delete",
                    rows,
                    key="del_sale_pick",
                    format_func=lambda r: f"#{r['id']} · {r['created_at'][:16]} · {inr(r['total'])} · {r['items']}",
                )
                ok = st.checkbox("Confirm permanent deletion. Inventory will be restored and any udhaar removed.", key="del_sale_confirm")
                if st.button("Delete Transaction", disabled=not ok, key="btn_del_sale"):
                    db.delete_sale(SHOP_ID, pick["id"])
                    flash("success", f"Sale #{pick['id']} deleted. Product stock restored.")
                    st.rerun()

    with tab3:
        today = db.today_str()
        t, n = db.sales_summary(SHOP_ID, today, today)
        m, mn = db.sales_summary(SHOP_ID, today[:8] + "01", today)
        c = st.columns(4)
        c[0].metric("Today's Sales", inr(t), f"{n} sales")
        c[1].metric("Month-to-Date", inr(m), f"{mn} sales")
        c[2].metric("Average Order Value", inr(m / mn if mn else 0))
        c[3].metric("Outstanding Udhaar", inr(db.outstanding_total(SHOP_ID)))
        st.write("")
        section("📈 14-Day Sales Trajectory")
        st.altair_chart(sales_trend_chart(pd.DataFrame(db.daily_sales(SHOP_ID, 14)), height=260), use_container_width=True)


# =========================================================================== EXPENSES PAGE
def page_expenses():
    header("💸 Expenses Management", "Monitor operational outlays, supplier costs, and shop utility bills")
    tab1, tab2 = st.tabs(["➕ Add Expense", "📜 Expense History & Analytics"])

    with tab1:
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section("Log a New Expense")
        with st.form("form_add_exp", clear_on_submit=True):
            a, b = st.columns(2)
            cat = a.selectbox("Category", db.EXPENSE_CATEGORIES)
            amt = b.number_input("Amount (₹)", min_value=1.0, step=10.0)
            desc = st.text_input("Description / Notes", placeholder="e.g. Electric bill for November")
            d1, d2 = st.columns(2)
            dt = d1.date_input("Date", value=date.today())
            tm = d2.time_input("Time", value=db.now().time().replace(second=0, microsecond=0))
            if st.form_submit_button("Save Expense Entry", type="primary"):
                try:
                    db.add_expense(SHOP_ID, cat, amt, desc, f"{dt} {tm.strftime('%H:%M:%S')}")
                    flash("success", f"Expense of {inr(amt)} for {cat} saved.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        st.markdown("</div>", unsafe_allow_html=True)

    with tab2:
        today = db.today_str()
        c = st.columns(3)
        c[0].metric("Today's Expenses", inr(db.expense_total(SHOP_ID, today, today)))
        c[1].metric("This Month", inr(db.expense_total(SHOP_ID, today[:8] + "01", today)))
        c[2].metric("Last 30 Days", inr(db.expense_total(SHOP_ID, (date.today() - timedelta(days=30)).strftime("%Y-%m-%d"), today)))

        start, end = date_range("Filter Range", "exp_hist_rng", 30)
        f1, f2 = st.columns([3, 2])
        search = f1.text_input("🔍 Search description", key="exp_q")
        cats = f2.multiselect("Filter Categories", db.EXPENSE_CATEGORIES, key="exp_cat_filter")
        rows = db.list_expenses(SHOP_ID, start, end, cats, search)
        if not rows:
            empty("💸", "No expense entries found for the selected period.")
        else:
            st.caption(f"{len(rows)} entry/entries · Total outgoings: {inr(sum(r['amount'] for r in rows))}")
            g1, g2 = st.columns([1.4, 1])
            with g1:
                df = pd.DataFrame([
                    {"#": r["id"], "Date & Time": r["created_at"], "Category": r["category"], "Description": r["description"], "Amount": inr(r["amount"])}
                    for r in rows
                ])
                st.dataframe(df, hide_index=True, use_container_width=True)
            with g2:
                bycat = pd.DataFrame(db.expense_by_category(SHOP_ID, start, end))
                if not bycat.empty:
                    st.altair_chart(
                        alt.Chart(bycat)
                        .mark_bar(cornerRadiusTopRight=5, cornerRadiusBottomRight=5, color="#0D9488")
                        .encode(y=alt.Y("Category:N", sort="-x", title=None), x=alt.X("Amount:Q", title=None), tooltip=["Category", "Amount"])
                        .properties(height=240),
                        use_container_width=True,
                    )
            with st.expander("🗑️ Delete an Expense Record"):
                pick = st.selectbox("Choose Expense", rows, key="del_exp_pick", format_func=lambda r: f"#{r['id']} · {r['created_at'][:16]} · {r['category']} · {inr(r['amount'])}")
                ok = st.checkbox("Confirm deletion of this expense record.", key="del_exp_confirm")
                if st.button("Delete Expense", disabled=not ok, key="btn_del_exp"):
                    db.delete_expense(SHOP_ID, pick["id"])
                    flash("success", "Expense entry deleted.")
                    st.rerun()


# =========================================================================== INVENTORY PAGE
def page_inventory():
    header("📦 Inventory & Stock", "Catalog items, pricing, physical shelf locations, and low-stock alerts")
    low = db.low_stock(SHOP_ID)
    if low:
        st.warning("⚠️ Low stock alert: " + ", ".join(f"{p['name']} ({fq(p['stock'])} {p['unit']} left)" for p in low))

    tab1, tab2, tab3, tab4 = st.tabs(["📋 Product Catalog", "➕ Add Product", "✏️ Edit / Delete", "🔄 Restock Item"])

    with tab1:
        c1, c2 = st.columns([3, 1])
        search = c1.text_input("🔍 Search products by name", key="inv_search_q")
        prods = db.list_products(SHOP_ID, search)
        cats = ["All"] + sorted({p["category"] for p in prods})
        cat_filter = c2.selectbox("Filter Category", cats, key="inv_cat_sel")
        if cat_filter != "All":
            prods = [p for p in prods if p["category"] == cat_filter]

        if not prods:
            empty("📦", "No products found matching your search.")
        else:
            st.dataframe(
                pd.DataFrame([
                    {
                        "Product": p["name"],
                        "Category": p["category"],
                        "Price": inr(p["price"]),
                        "Unit": p["unit"],
                        "In Stock": f"{fq(p['stock'])} {p['unit']}",
                        "Min Threshold": f"{fq(p['min_stock'])} {p['unit']}",
                        "Shelf Location": p.get("location") or "—",
                        "Health": stock_status(p),
                    }
                    for p in prods
                ]),
                hide_index=True,
                use_container_width=True,
            )

    with tab2:
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section("Register a New Product")
        with st.form("form_add_prod", clear_on_submit=True):
            a, b, c = st.columns(3)
            name = a.text_input("Product Name", placeholder="e.g. Basmati Rice")
            cat = b.selectbox("Category", db.PRODUCT_CATEGORIES)
            unit = c.selectbox("Unit of Measure", db.UNITS)
            d, e, f = st.columns(3)
            price = d.number_input("Selling Price (₹)", min_value=0.0, step=1.0)
            stock = e.number_input("Initial Stock Quantity", min_value=0.0, step=1.0)
            mn = f.number_input("Minimum Stock Alert Level", min_value=0.0, value=5.0, step=1.0)
            loc = st.text_input("Shelf / Rack Location", placeholder="e.g. Aisle 2 · Shelf B")
            if st.form_submit_button("Add Product to Inventory", type="primary"):
                try:
                    db.add_product(SHOP_ID, name, cat, price, stock, mn, unit, loc)
                    flash("success", f"'{name.strip()}' added to inventory.")
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))
        st.markdown("</div>", unsafe_allow_html=True)

    prods_all = db.list_products(SHOP_ID)
    with tab3:
        if not prods_all:
            empty("📦", "No products available to edit.")
        else:
            p = st.selectbox("Select Product to Modify", prods_all, format_func=lambda x: f"{x['name']} ({inr(x['price'])})", key="edit_prod_pick")
            k = p["id"]
            with st.form(f"edit_form_{k}"):
                a, b, c = st.columns(3)
                name = a.text_input("Product Name", p["name"], key=f"en_{k}")
                cat = b.selectbox(
                    "Category",
                    db.PRODUCT_CATEGORIES,
                    index=db.PRODUCT_CATEGORIES.index(p["category"]) if p["category"] in db.PRODUCT_CATEGORIES else 0,
                    key=f"ec_{k}",
                )
                unit = c.selectbox("Unit", db.UNITS, index=db.UNITS.index(p["unit"]) if p["unit"] in db.UNITS else 0, key=f"eu_{k}")
                d, e, f = st.columns(3)
                price = d.number_input("Selling Price (₹)", min_value=0.0, value=float(p["price"]), key=f"ep_{k}")
                stock = e.number_input("Stock Quantity", min_value=0.0, value=float(p["stock"]), key=f"es_{k}")
                mn = f.number_input("Minimum Stock Level", min_value=0.0, value=float(p["min_stock"]), key=f"em_{k}")
                loc = st.text_input("Shelf Location", value=p.get("location") or "", key=f"el_{k}")
                if st.form_submit_button("Save Changes", type="primary"):
                    try:
                        db.update_product(SHOP_ID, k, name, cat, price, stock, mn, unit, loc)
                        flash("success", f"'{name.strip()}' updated.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
            with st.expander("🗑️ Delete this Product"):
                ok = st.checkbox(f"Confirm permanent deletion of {p['name']}.", key=f"delp_{k}")
                if st.button("Delete Product", disabled=not ok, key=f"delpb_{k}"):
                    db.delete_product(SHOP_ID, k)
                    flash("success", f"'{p['name']}' deleted from catalog.")
                    st.rerun()

    with tab4:
        if prods_all:
            st.markdown('<div class="dm-card">', unsafe_allow_html=True)
            section("Quick Stock Restock")
            p = st.selectbox("Select Product", prods_all, key="restk_pick", format_func=lambda x: f"{x['name']} (Current: {fq(x['stock'])} {x['unit']})")
            mode_stk = st.radio("Update Mode", ["Add to existing stock (Received Delivery)", "Set exact physical count"], horizontal=True, key="rstk_mode")
            q = st.number_input("Quantity", min_value=0.1, step=1.0, key=f"rstk_q_{p['id']}")
            if st.button("Apply Stock Adjustment", type="primary"):
                if mode_stk.startswith("Add"):
                    new = db.adjust_stock(SHOP_ID, p["id"], q)
                else:
                    db.set_stock(SHOP_ID, p["id"], q)
                    new = q
                flash("success", f"Stock for {p['name']} is now {fq(new)} {p['unit']}.")
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)


# =========================================================================== UDHAAR MANAGEMENT PAGE
def page_udhaar():
    header("📒 Udhaar Management", "Track store credit, record customer repayments, and review debt balances")
    customers = db.list_customers(SHOP_ID)
    owing = [c for c in customers if c["balance"] > 0]
    total_due = sum(c["balance"] for c in owing)

    u1, u2, u3 = st.columns(3)
    u1.metric("Total Udhaar Outstanding", inr(total_due), "To be collected")
    u2.metric("Active Debtors", len(owing), "Customers with balance")
    u3.metric("Registered Accounts", len(customers), "Store credit profiles")

    st.write("")
    tab1, tab2 = st.tabs(["👥 Customer Credit Ledger", "📜 Full Audit Trail"])

    with tab1:
        if not customers:
            empty("👥", "No customer profiles found. Add customers in the Customers tab.")
        else:
            search_u = st.text_input("🔍 Search Customer Ledger", key="udh_search_q")
            shown = [c for c in customers if search_u.lower() in c["name"].lower() or (c["phone"] and search_u in c["phone"])] if search_u else customers

            df_cust = pd.DataFrame([
                {
                    "Customer Name": c["name"],
                    "Phone": mask_phone(c["phone"]),
                    "Outstanding Balance": inr(c["balance"]) if c["balance"] > 0 else "₹0.00",
                    "Status": "🔴 Debt Pending" if c["balance"] > 0 else "🟢 Settled",
                }
                for c in shown
            ])
            st.dataframe(df_cust, hide_index=True, use_container_width=True)

            section("💳 Manage Individual Customer Ledger")
            sel_c = st.selectbox("Select Customer Profile", shown, format_func=lambda x: f"{x['name']} — Due: {inr(x['balance'])}", key="udh_cust_sel")
            cid = sel_c["id"]
            c_info = db.get_customer(SHOP_ID, cid)

            col_cr, col_pay = st.columns(2)
            with col_cr:
                st.markdown('<div class="dm-card">', unsafe_allow_html=True)
                st.markdown(f"**Give Credit (Udhaar) to {c_info['name']}**")
                with st.form(f"form_cr_{cid}", clear_on_submit=True):
                    cr_amt = st.number_input("Credit Amount (₹)", min_value=1.0, step=10.0, key=f"cr_a_{cid}")
                    cr_note = st.text_input("Reason / Items", placeholder="e.g. Weekly grocery supplies", key=f"cr_n_{cid}")
                    if st.form_submit_button("Record Credit Given", type="primary"):
                        try:
                            db.add_credit(SHOP_ID, cid, cr_amt, cr_note or "Credit given")
                            flash("success", f"Recorded {inr(cr_amt)} credit for {c_info['name']}.")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
                st.markdown("</div>", unsafe_allow_html=True)

            with col_pay:
                st.markdown('<div class="dm-card">', unsafe_allow_html=True)
                st.markdown(f"**Receive Repayment from {c_info['name']}**")
                with st.form(f"form_pay_{cid}", clear_on_submit=True):
                    pay_amt = st.number_input(
                        "Payment Amount (₹)",
                        min_value=1.0,
                        max_value=max(float(c_info["balance"]), 1.0),
                        value=min(float(c_info["balance"]), 100.0) if c_info["balance"] > 0 else 0.0,
                        step=10.0,
                        key=f"pay_a_{cid}",
                    )
                    pay_note = st.text_input("Payment Note", placeholder="e.g. Cash settlement", key=f"pay_n_{cid}")
                    if st.form_submit_button("Record Payment Received", type="primary"):
                        try:
                            db.add_payment(SHOP_ID, cid, pay_amt, pay_note or "Payment received")
                            flash("success", f"Recorded {inr(pay_amt)} repayment from {c_info['name']}.")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
                st.markdown("</div>", unsafe_allow_html=True)

            # Customer specific history
            hist = db.credit_history(SHOP_ID, cid)
            if hist:
                st.markdown(f"**Ledger History for {c_info['name']}**")
                st.dataframe(
                    pd.DataFrame([
                        {
                            "Date & Time": h["created_at"],
                            "Type": "🔴 Credit Given" if h["kind"] == "credit" else "🟢 Repayment Received",
                            "Amount": inr(h["amount"]),
                            "Note": h["note"],
                        }
                        for h in hist
                    ]),
                    hide_index=True,
                    use_container_width=True,
                )

    with tab2:
        all_tx = db.credit_ledger_all(SHOP_ID)
        if not all_tx:
            empty("📒", "No credit transactions recorded yet.")
        else:
            st.dataframe(
                pd.DataFrame([
                    {
                        "Date & Time": t["created_at"],
                        "Customer": t["customer"],
                        "Type": "🔴 Credit Given" if t["kind"] == "credit" else "🟢 Payment Received",
                        "Amount": inr(t["amount"]),
                        "Note": t["note"],
                    }
                    for t in all_tx
                ]),
                hide_index=True,
                use_container_width=True,
            )


# =========================================================================== CUSTOMERS DIRECTORY PAGE
def page_customers():
    header("👥 Customer Directory", "Customer contact profiles, ledger status, and purchase history")
    customers = db.list_customers(SHOP_ID)

    tab1, tab2 = st.tabs(["📋 Customer List", "➕ Add New Customer"])

    with tab1:
        search_c = st.text_input("🔍 Search Customers", key="cust_dir_q")
        shown = [c for c in customers if search_c.lower() in c["name"].lower() or (c["phone"] and search_c in c["phone"])] if search_c else customers
        if not shown:
            empty("👥", "No customer profiles found.")
        else:
            st.caption(f"{len(shown)} customer profile(s)")
            st.dataframe(
                pd.DataFrame([
                    {
                        "Customer Name": c["name"],
                        "Phone": mask_phone(c["phone"]),
                        "Outstanding Credit": inr(c["balance"]) if c["balance"] > 0 else "₹0.00",
                        "Registered": c["created_at"][:10],
                    }
                    for c in shown
                ]),
                hide_index=True,
                use_container_width=True,
            )

            sel_cust = st.selectbox("Inspect Customer Profile", shown, format_func=lambda x: x["name"], key="inspect_cust_sel")
            cid = sel_cust["id"]
            cust_data = db.get_customer(SHOP_ID, cid)
            st.markdown(f"### {cust_data['name']}")
            if cust_data["phone"] and st.toggle("Show Phone Number", key=f"unmask_{cid}"):
                st.write(f"📞 Contact: **{cust_data['phone']}**")

            purchases = db.customer_sales(SHOP_ID, cid)
            if purchases:
                st.markdown("**Order History**")
                st.dataframe(
                    pd.DataFrame([{"Date": s["created_at"], "Items": s["items"], "Mode": s["payment_type"], "Total": inr(s["total"])} for s in purchases]),
                    hide_index=True,
                    use_container_width=True,
                )

    with tab2:
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section("Create Customer Account")
        with st.form("form_add_customer", clear_on_submit=True):
            cn = st.text_input("Customer Name *", placeholder="e.g. Anita Sharma")
            cp = st.text_input("Phone Number (Optional)", placeholder="e.g. 9876543210")
            if st.form_submit_button("Save Customer Profile", type="primary"):
                if not cn.strip():
                    st.error("Customer name cannot be empty.")
                else:
                    try:
                        db.add_customer(SHOP_ID, cn.strip(), cp.strip())
                        flash("success", f"Customer '{cn.strip()}' registered successfully.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
        st.markdown("</div>", unsafe_allow_html=True)


# =========================================================================== REPORTS & ANALYTICS
def page_reports():
    header("📈 Reports & Analytics", "Comprehensive business health, sales vs expenses, and CSV exports")
    today = db.today_str()
    mstart = today[:8] + "01"
    s, sn = db.sales_summary(SHOP_ID, today, today)
    e = db.expense_total(SHOP_ID, today, today)
    ms, msn = db.sales_summary(SHOP_ID, mstart, today)
    me = db.expense_total(SHOP_ID, mstart, today)

    r1, r2, r3 = st.columns(3)
    r1.metric("Today's Net Profit", inr(s - e), f"Sales: {inr(s)} | Exp: {inr(e)}")
    r2.metric("Monthly Net Profit", inr(ms - me), f"Sales: {inr(ms)} | Exp: {inr(me)}")
    r3.metric("Total Udhaar Due", inr(db.outstanding_total(SHOP_ID)), "Store receivables")

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            '<div class="dm-card"><span style="font-weight:700;color:#1E1B24;font-size:15px;">🏆 Top-Selling Products (This Month)</span>',
            unsafe_allow_html=True,
        )
        top = db.top_products(SHOP_ID, mstart, today)
        if top:
            st.altair_chart(
                alt.Chart(pd.DataFrame(top))
                .mark_bar(cornerRadiusTopRight=5, cornerRadiusBottomRight=5, color="#0D9488")
                .encode(y=alt.Y("name:N", sort="-x", title=None), x=alt.X("qty:Q", title="Quantity Sold"), tooltip=["name", "qty"])
                .properties(height=240),
                use_container_width=True,
            )
        else:
            empty("🏆", "No product sales recorded this month yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown(
            '<div class="dm-card"><span style="font-weight:700;color:#1E1B24;font-size:15px;">📈 Sales vs Expenses (14 Days)</span>',
            unsafe_allow_html=True,
        )
        d1, d2 = pd.DataFrame(db.daily_sales(SHOP_ID, 14)), pd.DataFrame(db.daily_expenses(SHOP_ID, 14))
        both = pd.concat([d1.assign(Type="Sales"), d2.assign(Type="Expenses")])
        if not both.empty:
            st.altair_chart(
                alt.Chart(both)
                .mark_line(point=True, strokeWidth=2.5)
                .encode(
                    x=alt.X("Day:N", sort=None, title=None),
                    y=alt.Y("Amount:Q", title=None),
                    color=alt.Color("Type:N", scale=alt.Scale(domain=["Sales", "Expenses"], range=["#0D9488", "#23172A"])),
                    tooltip=["Day", "Type", "Amount"],
                )
                .properties(height=240),
                use_container_width=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    section("⬇️ Export Business Data (CSV)")
    d = st.columns(4)
    sales = pd.DataFrame(db.list_sales(SHOP_ID, "2000-01-01", today))
    exps = pd.DataFrame(db.list_expenses(SHOP_ID, "2000-01-01", today))
    prods = pd.DataFrame(db.list_products(SHOP_ID))
    credit = pd.DataFrame(db.credit_ledger_all(SHOP_ID))

    d[0].download_button("⬇️ Export Sales", sales.to_csv(index=False).encode("utf-8"), f"{SHOP['shop_code']}_sales.csv", "text/csv", use_container_width=True, disabled=sales.empty)
    d[1].download_button("⬇️ Export Expenses", exps.to_csv(index=False).encode("utf-8"), f"{SHOP['shop_code']}_expenses.csv", "text/csv", use_container_width=True, disabled=exps.empty)
    d[2].download_button("⬇️ Export Inventory", prods.to_csv(index=False).encode("utf-8"), f"{SHOP['shop_code']}_inventory.csv", "text/csv", use_container_width=True, disabled=prods.empty)
    d[3].download_button("⬇️ Export Udhaar", credit.to_csv(index=False).encode("utf-8"), f"{SHOP['shop_code']}_udhaar.csv", "text/csv", use_container_width=True, disabled=credit.empty)


# =========================================================================== QR CODE GENERATOR
def qr_png(url):
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="png", scale=8, border=2, dark="#23172A")
    return buf.getvalue()


def page_qrcode():
    header("🔳 Store QR Code", "Download and print your store QR code for customers to scan at the counter")
    base = os.environ.get("DUKAAN_MITRA_PUBLIC_URL", os.environ.get("VOICELEDGER_PUBLIC_URL", "http://localhost:8501")).strip().rstrip("/")
    url = f"{base}/?shop={SHOP['shop_code']}"

    c1, c2 = st.columns([1, 1.4])
    with c1:
        st.markdown('<div class="dm-card" style="text-align:center;">', unsafe_allow_html=True)
        if segno is None:
            st.warning("QR library not installed: pip install segno")
        else:
            png = qr_png(url)
            st.image(png, width=240)
            st.download_button("⬇️ Download QR Code (PNG)", png, f"{SHOP['shop_code']}_qr.png", "image/png", use_container_width=True)
        st.caption(f"Shop ID: **{SHOP['shop_code']}**")
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section("How Customers Use This QR Code")
        st.markdown(
            "1. **Print & Display**: Place this QR code on your store counter or checkout desk.<br>"
            "2. **Customer Scans**: Shoppers scan it with their smartphone camera.<br>"
            "3. **Instant Self-Service**: Opens your store directly in Customer Mode.<br>"
            "4. **Voice Queries**: Customers can ask *“Do you have sugar?”* or *“Where is the milk?”*.<br>"
            "5. **Smart Shopping List**: Builds an estimated cart total before reaching the checkout counter.",
            unsafe_allow_html=True,
        )
        st.write("")
        st.code(url, language=None)
        st.caption("Deep-link URL embedded inside the QR code.")
        st.markdown("</div>", unsafe_allow_html=True)


# =========================================================================== SETTINGS PAGE
def page_settings():
    header("⚙️ Store Settings & Management", "Configure shop details, multi-store management, and AI status")
    tab1, tab2, tab3 = st.tabs(["🏪 Store Profile", "🏬 Manage All Stores", "🔑 AI & Key Status"])

    with tab1:
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section(f"Edit Details for {SHOP['name']}")
        with st.form("form_edit_active_shop"):
            a, b = st.columns(2)
            name = a.text_input("Store Name", value=SHOP["name"])
            stype = b.selectbox("Store Type", db.SHOP_TYPES, index=db.SHOP_TYPES.index(SHOP["shop_type"]))
            address = st.text_area("Address", value=SHOP["address"], height=70)
            contact = st.text_input("Contact Info", value=SHOP["contact"])
            c, d = st.columns(2)
            opens = c.time_input("Opening Time", value=dtime.fromisoformat(SHOP["open_time"]))
            closes = d.time_input("Closing Time", value=dtime.fromisoformat(SHOP["close_time"]))
            if st.form_submit_button("Save Store Changes", type="primary"):
                try:
                    db.update_shop(
                        OWNER["id"],
                        SHOP["id"],
                        name=name,
                        address=address,
                        contact=contact,
                        shop_type=stype,
                        open_time=opens.strftime("%H:%M"),
                        close_time=closes.strftime("%H:%M"),
                    )
                    flash("success", "Store profile updated successfully.")
                    st.rerun()
                except Exception as err:
                    st.error(str(err))
        st.markdown("</div>", unsafe_allow_html=True)

    with tab2:
        shops = db.owner_shops(OWNER["id"])
        st.markdown(f"**Your Registered Stores ({len(shops)})**")
        for s in shops:
            is_active = s["id"] == SHOP_ID
            badge = '<span class="dm-pill teal">Active</span>' if is_active else '<span class="dm-pill plum">Secondary</span>'
            st.markdown(
                f'<div style="background:#FFFFFF;border:1px solid #ECE8E1;border-radius:14px;padding:14px 18px;margin-bottom:10px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<span style="font-weight:700;color:#1E1B24;">🏪 {esc(s["name"])} ({s["shop_code"]})</span>'
                f'{badge}</div>'
                f'<div style="font-size:12.5px;color:#7A7382;margin-top:4px;">📍 {esc(s["address"])} · {s["shop_type"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if not is_active:
                st.button(f"Switch to {s['name']}", key=f"sw_{s['id']}", on_click=lambda sid=s["id"]: st.session_state.update(active_shop=sid))

        with st.expander("➕ Register Another Store under this Account"):
            with st.form("form_reg_second_shop"):
                sn = st.text_input("New Store Name")
                styp = st.selectbox("Type", db.SHOP_TYPES, key="new_s_type")
                sa = st.text_area("Address", key="new_s_addr")
                sc = st.text_input("Contact", key="new_s_cont")
                sample_b = st.checkbox("Pre-fill with sample items", value=True)
                if st.form_submit_button("Register Store", type="primary"):
                    try:
                        nid = db.create_shop(OWNER["id"], sn, sa, sc, styp, "08:00", "21:00", sample=sample_b)
                        st.session_state["active_shop"] = nid
                        flash("success", f"Store '{sn}' registered with Shop ID {db.get_shop(nid)['shop_code']}.")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

    with tab3:
        ai_stat, ai_m = ai.get_cloud_ai_status()
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        section("AI Engine & Secret Key Compliance")
        st.markdown(
            f"**Local NLU Engine:** 🟢 Active (Offline Rule-Based)\n\n"
            f"**External Cloud LLM Key:** `{'Set' if ai_stat == 'configured' else 'Not set (Optional)'}`\n\n"
            f"Dukaan-Mitra operates 100% out-of-the-box using its built-in multilingual speech parsing engine. "
            f"No external API keys or secret credentials are required to use any feature in this build.",
        )
        st.markdown("</div>", unsafe_allow_html=True)


# =========================================================================== CUSTOMER PORTAL SCREENS
def page_customer_assistant():
    header(f"🛒 Shopping at {SHOP['name']}", f"Shop ID: {SHOP['shop_code']} · 📍 {SHOP['address']}")
    voice_panel("cust")

    section("🧺 Your Current Shopping List")
    sid = st.session_state["sid"]
    items = db.sl_get(SHOP_ID, sid)
    if not items:
        empty("🛒", "Your shopping list is empty. Speak or browse products below to add items.")
    else:
        st.markdown('<div class="dm-card">', unsafe_allow_html=True)
        for r in items:
            c1, c2, c3 = st.columns([4, 2, 1])
            c1.write(f"**{r['name']}** — {fq(r['qty'])} {r['unit']} × {inr(r['price'])}")
            c2.write(f"**{inr(r['line_total'])}**")
            if c3.button("✖", key=f"c_rm_{r['product_id']}"):
                db.sl_remove(SHOP_ID, sid, r["product_id"])
                st.rerun()
        st.markdown(f"#### Estimated Bill: {inr(db.sl_total(SHOP_ID, sid))}")
        st.caption("Estimated amount only — please pay at the counter.")
        if st.button("Clear Shopping List"):
            db.sl_clear(SHOP_ID, sid)
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


def page_browse():
    header(f"🔎 Browse Catalog — {SHOP['name']}", "Real-time stock availability, prices, and shelf locations")
    q = st.text_input("Search catalog", placeholder="Search by product name...", key="cust_br_q")
    prods = db.list_products(SHOP_ID, q)
    cats = ["All"] + sorted({p["category"] for p in prods})
    cat = st.radio("Category", cats, horizontal=True, key="cust_br_cat")
    if cat != "All":
        prods = [p for p in prods if p["category"] == cat]

    if not prods:
        empty("🔎", "No products found matching your search.")
    else:
        cols = st.columns(3)
        for i, p in enumerate(prods):
            tag = "🔴 Out of Stock" if p["stock"] <= 0 else ("🟠 Few Left" if p["stock"] <= p["min_stock"] else "🟢 In Stock")
            with cols[i % 3]:
                st.markdown(
                    f'<div class="dm-card">'
                    f'<div style="font-size:12px;color:#7A7382;font-weight:600;">{esc(p["category"])}</div>'
                    f'<div style="font-size:17px;font-weight:700;color:#1E1B24;margin:2px 0;">{esc(p["name"])}</div>'
                    f'<div style="font-size:20px;font-weight:800;color:#0D9488;">{inr(p["price"])} '
                    f'<span style="font-size:12px;color:#7A7382;font-weight:400;">/{p["unit"]}</span></div>'
                    f'<div style="font-size:12.5px;color:#4A4553;margin-top:6px;">{tag}<br>'
                    f'📍 {esc(p.get("location") or "Ask at counter")}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if p["stock"] > 0:
                    st.button(
                        "➕ Add to List",
                        key=f"cust_add_{p['id']}",
                        use_container_width=True,
                        on_click=lambda pid=p["id"]: db.sl_add(SHOP_ID, st.session_state["sid"], pid, 1),
                    )


# =========================================================================== MAIN ROUTER & APP ORCHESTRATION
st.session_state.setdefault("mode", None)
st.session_state.setdefault("sid", uuid.uuid4().hex)

# QR Code Deep Link Routing: http://host:8501/?shop=VL-XXXXXX
_qp = st.query_params.get("shop")
if _qp and not st.session_state.get("qr_done"):
    st.session_state["qr_done"] = True
    _s = db.get_shop_by_code(_qp)
    if _s:
        st.session_state.update(mode="cust", cust_shop_id=_s["id"])
    else:
        flash("error", f"Shop ID '{_qp}' not found.")
        st.session_state["mode"] = "cust"

OWNER = st.session_state.get("owner")
mode = st.session_state.get("mode")
owner_shops = []

# Persistent Left Sidebar
with st.sidebar:
    st.markdown(
        '<div class="dm-brand">'
        '<div class="logo-icon">🎙️</div>'
        '<div><div class="name">Dukaan-Mitra</div>'
        '<div class="tag">Smart Business Assistant</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    page = None
    if mode == "shop" and OWNER:
        st.markdown(f'<div style="font-size:13px;font-weight:600;color:#FFFFFF;margin-bottom:8px;">👤 {esc(OWNER["full_name"])}</div>', unsafe_allow_html=True)
        owner_shops = db.owner_shops(OWNER["id"])
        if owner_shops:
            ids = [s["id"] for s in owner_shops]
            cur = st.session_state.get("active_shop")
            cur = cur if cur in ids else ids[0]
            SHOP_ID = st.selectbox(
                "Active Store",
                ids,
                index=ids.index(cur),
                format_func=lambda i: next(f"{s['name']} ({s['shop_code']})" for s in owner_shops if s["id"] == i),
                key="sidebar_active_shop_sel",
            )
            st.session_state["active_shop"] = SHOP_ID
            if not db.owner_owns_shop(OWNER["id"], SHOP_ID):
                st.stop()
            SHOP = db.get_shop(SHOP_ID)
            page = st.radio("Navigation", SHOP_PAGES, key="nav_shop", label_visibility="collapsed")

        st.write("")
        if st.button("🚪 Sign Out", key="logout_btn", use_container_width=True):
            st.session_state.update(owner=None, active_shop=None, mode=None)
            st.rerun()

    elif mode == "cust":
        SHOP = db.get_shop(st.session_state["cust_shop_id"]) if st.session_state.get("cust_shop_id") else None
        if SHOP:
            SHOP_ID = SHOP["id"]
            st.markdown(
                f'<div class="dm-active-shop-box">'
                f'<div style="font-weight:700;color:#FFFFFF;font-size:14px;">🏪 {esc(SHOP["name"])}</div>'
                f'<div style="font-size:12px;color:#A99FB2;margin-top:2px;">📍 {esc(SHOP["address"])}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            page = st.radio("Navigation", CUST_PAGES, key="nav_cust", label_visibility="collapsed")
            if page == "📍 Switch Store":
                st.session_state.update(cust_shop_id=None, mode=None)
                st.rerun()
        if st.button("🏠 Exit Customer Mode", key="cust_exit_btn", use_container_width=True):
            st.session_state.update(mode=None, cust_shop_id=None)
            st.rerun()
    else:
        st.markdown(
            '<div style="font-size:13px;color:#C8BFCE;line-height:1.5;padding:6px 2px;">'
            "Welcome to Dukaan-Mitra. Please sign in or choose Customer Mode to continue.</div>",
            unsafe_allow_html=True,
        )

    st.write("")
    ai_status, _ = ai.get_cloud_ai_status()
    with st.expander("🔑 AI & Key Status", expanded=False):
        st.markdown(
            "**Engine:** 🟢 Local NLU\n\n"
            f"**Cloud Key:** {'🟢 Configured' if ai_status == 'configured' else '⚪ Not set (Optional)'}\n\n"
            "Dukaan-Mitra operates 100% offline without external keys."
        )

# Context isolation
_ctx = (mode, SHOP_ID)
if st.session_state.get("_ctx") != _ctx:
    st.session_state["_ctx"] = _ctx
    for _k in ["cart", "result_shop", "result_cust", "history_shop", "history_cust", "pending_shop", "pending_cust"]:
        st.session_state.pop(_k, None)

show_flash()

# Router Execution
if mode is None or (mode == "shop" and not OWNER):
    page_login_portal()
elif mode == "shop":
    if not owner_shops:
        header("🏬 Register Your First Store", "Set up your initial shop profile to start managing inventory and sales")
        # Direct user to create store if none exists
        with st.form("form_first_shop_init"):
            sn = st.text_input("Store Name")
            styp = st.selectbox("Type", db.SHOP_TYPES)
            sa = st.text_area("Address")
            sc = st.text_input("Contact")
            if st.form_submit_button("Register Store", type="primary"):
                db.create_shop(OWNER["id"], sn, sa, sc, styp, "08:00", "21:00", sample=True)
                flash("success", "Store registered!")
                st.rerun()
    else:
        page_map = {
            "📊 Dashboard": page_dashboard,
            "🎙️ Voice Assistant": page_voice_shop,
            "🧾 Sales": page_sales,
            "💸 Expenses": page_expenses,
            "📦 Inventory": page_inventory,
            "📒 Udhaar": page_udhaar,
            "👥 Customers": page_customers,
            "📈 Reports": page_reports,
            "🔳 QR Code": page_qrcode,
            "⚙️ Settings": page_settings,
        }
        if page in page_map:
            page_map[page]()
        else:
            page_dashboard()
else:
    # Customer Mode
    if not SHOP:
        header("📍 Select a Store", "Choose a store to start shopping")
        search_q = st.text_input("🔍 Search Store", key="pick_shop_q")
        results = db.search_shops(search_q)
        for s in results:
            st.markdown(f"**🏪 {s['name']}** · {s['address']}")
            st.button("Enter Store →", key=f"pick_s_{s['id']}", on_click=lambda sid=s["id"]: st.session_state.update(cust_shop_id=sid))
    else:
        if page == "🛍️ Shopping Assistant":
            page_customer_assistant()
        elif page == "🔎 Browse Products":
            page_browse()
        else:
            page_customer_assistant()
