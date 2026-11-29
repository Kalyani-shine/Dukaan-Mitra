"""VoiceLedger – Your Shop, Your Voice, Your Business.
Run with:  streamlit run app.py
"""
import hashlib
import html
import io
import os
import uuid
from datetime import time as dtime
from datetime import date, timedelta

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

st.set_page_config(page_title="VoiceLedger", page_icon="🎙️", layout="wide", initial_sidebar_state="expanded")

inr, fq = ai.inr, ai.fq
SHOP_PAGES = ["🏠 Dashboard", "🏬 My Shops", "🎙️ Voice Assistant", "🧾 Sales", "💸 Expenses", "📦 Inventory",
              "👥 Customers & Udhaar", "📊 Reports"]
CUST_PAGES = ["🛍️ Shopping Assistant", "🔎 Browse Products"]
SHOP_ID = None  # the shop currently being managed / browsed (set by the router at the bottom)
SHOP = None
OWNER = None


@st.cache_resource
def boot():
    db.init_db()
    return True


boot()

# =========================================================================== styling
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea { font-family: 'Poppins', sans-serif; }
[data-testid="stToolbar"], [data-testid="stDecoration"], footer { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
.stApp { background: #F5F6FB; }
.block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1240px; }
h1, h2, h3 { color: #1E1B4B; letter-spacing: -0.3px; }

section[data-testid="stSidebar"] { background: linear-gradient(190deg, #1E1B4B 0%, #312E81 100%); }
section[data-testid="stSidebar"] * { color: #E0E7FF; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label { padding: 10px 14px; border-radius: 12px;
  margin-bottom: 4px; width: 100%; cursor: pointer; transition: background .15s; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover { background: rgba(255,255,255,.10); }
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child { display: none; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(90deg, #14B8A6, #6366F1); box-shadow: 0 6px 16px rgba(20,184,166,.28); }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) * { color: #fff; font-weight: 600; }
section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] { background: rgba(255,255,255,.08);
  border: 1px solid rgba(255,255,255,.22); color: #fff; border-radius: 12px; }
section[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] { background: #14B8A6; border: none;
  color: #fff; border-radius: 12px; }

[data-testid="stBaseButton-primary"] { background: linear-gradient(135deg, #4F46E5, #7C3AED); border: none;
  color: #fff; border-radius: 12px; font-weight: 600; box-shadow: 0 6px 16px rgba(79,70,229,.25); }
[data-testid="stBaseButton-primary"]:hover { filter: brightness(1.08); }
[data-testid="stBaseButton-secondary"], [data-testid="stFormSubmitButton"] button { border-radius: 12px; font-weight: 500; }

.vl-brand { display:flex; align-items:center; gap:10px; margin: 4px 0 6px; }
.vl-brand .logo { width:42px; height:42px; border-radius:13px; display:flex; align-items:center; justify-content:center;
  background: linear-gradient(135deg,#14B8A6,#6366F1); font-size:22px; }
.vl-brand .name { font-size:20px; font-weight:700; color:#fff !important; line-height:1.1; }
.vl-brand .tag { font-size:11px; color:#A5B4FC !important; }

.vl-card { background:#fff; border-radius:18px; padding:18px 20px; border:1px solid #EEF0F8;
  box-shadow: 0 4px 18px rgba(30,27,75,.06); margin-bottom: 14px; }
.vl-metric { display:flex; align-items:center; gap:14px; }
.vl-metric .icon { width:48px; height:48px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:22px; }
.vl-metric .label { font-size:12.5px; color:#6B7280; font-weight:500; }
.vl-metric .value { font-size:24px; font-weight:700; color:#1E1B4B; line-height:1.15; }
.vl-metric .sub { font-size:12px; color:#9CA3AF; }

.vl-hero { background: linear-gradient(135deg,#312E81 0%,#4F46E5 52%,#14B8A6 100%); color:#fff; border-radius:24px;
  padding: 30px 34px; margin-bottom: 18px; box-shadow: 0 16px 40px rgba(79,70,229,.28); }
.vl-hero h1 { color:#fff; font-size: 34px; margin:0 0 6px; }
.vl-hero p { color:#E0E7FF; margin:0; font-size:15.5px; }
.vl-banner { background: linear-gradient(120deg,#4F46E5,#7C3AED); color:#fff; border-radius:20px; padding:20px 26px; margin-bottom:8px; }
.vl-banner h3 { color:#fff; margin:0 0 4px; } .vl-banner p { margin:0; color:#E0E7FF; font-size:14px; }

.vl-title { font-size: 28px; font-weight: 700; color:#1E1B4B; margin: 0; }
.vl-sub { color:#6B7280; margin: 0 0 16px; font-size: 14.5px; }
.vl-section { font-size:16px; font-weight:600; color:#1E1B4B; margin: 4px 0 8px; }

.mode-card { background:#fff; border-radius:22px; padding:26px; border:1px solid #EEF0F8; min-height:210px;
  box-shadow: 0 8px 26px rgba(30,27,75,.08); }
.mode-card .big { font-size:40px; } .mode-card h3 { margin:6px 0 6px; } .mode-card p { color:#6B7280; font-size:14px; }
.chip { display:inline-block; background:rgba(255,255,255,.16); color:#fff; border-radius:999px; padding:5px 14px;
  font-size:12.5px; margin: 8px 6px 0 0; border:1px solid rgba(255,255,255,.28); }

.mic-wrap { display:flex; justify-content:center; padding: 22px 0 18px; }
.mic-orb { width:104px; height:104px; border-radius:50%; background:linear-gradient(135deg,#4F46E5,#14B8A6);
  display:flex; align-items:center; justify-content:center; font-size:44px; position:relative;
  box-shadow:0 12px 30px rgba(79,70,229,.45); }
.mic-orb::before, .mic-orb::after { content:""; position:absolute; inset:0; border-radius:50%;
  border:2px solid rgba(79,70,229,.5); animation: pulse 2.4s infinite; }
.mic-orb::after { animation-delay: 1.2s; }
@keyframes pulse { 0% { transform: scale(1); opacity:.9; } 100% { transform: scale(1.9); opacity:0; } }

.result { border-left: 6px solid #14B8A6; } .result.err { border-left-color:#F59E0B; }
.result .heard { font-size:17px; font-weight:600; color:#1E1B4B; margin:4px 0 10px; }
.result .msg { font-size:15px; color:#374151; line-height:1.6; margin-top:10px; }
.badge { display:inline-block; padding:3px 12px; border-radius:999px; font-size:12px; font-weight:600; margin-right:6px; }
.badge.ok { background:#CCFBF1; color:#0F766E; } .badge.err { background:#FEF3C7; color:#B45309; }
.badge.intent { background:#EEF2FF; color:#4338CA; }
.empty { text-align:center; color:#9CA3AF; padding:26px 10px; }
.empty .e { font-size:34px; }
.shop-pill { display:inline-flex; align-items:center; gap:8px; background:#fff; border:1px solid #E0E7FF; border-radius:999px; padding:6px 16px; font-weight:600; color:#312E81; margin-bottom:10px; box-shadow:0 2px 10px rgba(30,27,75,.06); }
.shop-pill span { background:#EEF2FF; color:#4338CA; border-radius:999px; padding:2px 10px; font-size:12px; }
.low-pill { display:inline-block; background:#FEF3C7; color:#B45309; border-radius:999px; padding:3px 12px; font-size:12.5px; margin: 0 6px 6px 0; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# =========================================================================== small UI helpers
def esc(x):
    return html.escape(str(x)).replace("\n", "<br>")


def header(title, sub=""):
    st.markdown(f'<p class="vl-title">{title}</p><p class="vl-sub">{sub}</p>', unsafe_allow_html=True)


def section(title):
    st.markdown(f'<div class="vl-section">{title}</div>', unsafe_allow_html=True)


def metric(col, icon, label, value, sub="", bg="#EEF2FF"):
    col.markdown(f'<div class="vl-card vl-metric"><div class="icon" style="background:{bg}">{icon}</div>'
                 f'<div><div class="label">{label}</div><div class="value">{value}</div>'
                 f'<div class="sub">{sub}</div></div></div>', unsafe_allow_html=True)


def empty(icon, text):
    st.markdown(f'<div class="vl-card empty"><div class="e">{icon}</div>{text}</div>', unsafe_allow_html=True)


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


def set_mode(mode):
    st.session_state["mode"] = mode


def bar(df, x, y, color="#4F46E5", height=250):
    return (alt.Chart(df).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color=color)
            .encode(x=alt.X(x, sort=None, title=None), y=alt.Y(y, title=None), tooltip=[x, y])
            .properties(height=height))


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


# =========================================================================== voice panel (shared)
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
    lang_label = st.selectbox("🌐 Speaking language", list(voice.LANGS), key=f"lang_{mode}")
    st.markdown('<div class="mic-wrap"><div class="mic-orb">🎙️</div></div>', unsafe_allow_html=True)

    pending = st.session_state.pop(f"pending_{mode}", None)
    if pending:
        process_command(pending, mode)

    if hasattr(st, "audio_input"):
        audio = st.audio_input("Tap the microphone, speak, then tap stop", key=f"audio_{mode}")
        if audio is not None:
            data = audio.getvalue()
            digest = hashlib.md5(data).hexdigest()
            if st.session_state.get(f"hash_{mode}") != digest:
                st.session_state[f"hash_{mode}"] = digest
                with st.spinner("Understanding what you said…"):
                    text, err = voice.transcribe(data, voice.LANGS[lang_label])
                if err:
                    st.session_state[f"result_{mode}"] = {"ok": False, "intent": "voice_error", "heard": "(no speech recognised)",
                                                          "message": err, "spoken": True}
                else:
                    process_command(text, mode)
    else:
        st.warning("Your Streamlit version has no microphone recorder. Run: pip install -U streamlit — "
                   "you can still type commands below.")

    with st.form(f"typed_{mode}", clear_on_submit=True):
        c1, c2 = st.columns([5, 1])
        typed = c1.text_input("Or type a command", placeholder="e.g. I sold rice for 500 rupees",
                              label_visibility="collapsed")
        if c2.form_submit_button("Run ▶", use_container_width=True) and typed.strip():
            process_command(typed.strip(), mode)

    section("Try an example")
    cols = st.columns(2)
    for i, ex in enumerate(examples):
        cols[i % 2].button(f"💬 {ex}", key=f"ex_{mode}_{i}", on_click=queue_example, args=(ex, mode), use_container_width=True)

    res = st.session_state.get(f"result_{mode}")
    st.write("")
    if not res:
        empty("🎙️", "Your recognised words and the result will appear here.")
        return
    cls = "" if res["ok"] else "err"
    badge = '<span class="badge ok">✅ Done</span>' if res["ok"] else '<span class="badge err">⚠️ Needs attention</span>'
    intent = res["intent"].replace("_", " ").title()
    st.markdown(f'<div class="vl-card result {cls}"><div class="label" style="color:#6B7280;font-size:12px">I heard</div>'
                f'<div class="heard">“{esc(res["heard"])}”</div>{badge}<span class="badge intent">{esc(intent)}</span>'
                f'<div class="msg">{esc(res["message"])}</div></div>', unsafe_allow_html=True)
    voice.speak(res["message"], auto=not res["spoken"])
    res["spoken"] = True

    hist = st.session_state.get(f"history_{mode}", [])[1:]
    if hist:
        with st.expander("Earlier commands"):
            for h in hist:
                st.markdown(f"{'✅' if h['ok'] else '⚠️'} **{h['heard']}** — {h['message'].splitlines()[0]}")


# =========================================================================== landing page
def page_welcome():
    st.markdown("""
    <div class="vl-hero" style="padding:44px 40px">
      <div style="font-size:15px;opacity:.9;font-weight:500">🇮🇳 Built for Bharat's shopkeepers</div>
      <h1 style="font-size:46px;margin-top:6px">🎙️ VoiceLedger</h1>
      <p style="font-size:20px;font-weight:500">Your Shop, Your Voice, Your Business.</p>
      <p style="margin-top:10px;max-width:680px">Record sales, expenses, stock and udhaar just by speaking — in English, हिन्दी or తెలుగు.
      No forms, no paperwork. Customers can check prices and build a shopping list by voice too.</p>
      <span class="chip">🎙️ Voice-first</span><span class="chip">📒 Udhaar tracking</span>
      <span class="chip">📦 Smart stock alerts</span><span class="chip">🌐 3 languages</span><span class="chip">🆓 Free &amp; offline database</span>
    </div>""", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="mode-card"><div class="big">🏪</div><h3>I am a Shopkeeper</h3>'
                    '<p>One login for many shops: dashboard, voice assistant, sales, expenses, inventory, udhaar, reports and QR codes.</p></div>',
                    unsafe_allow_html=True)
        st.button("Open Shopkeeper Mode →", type="primary", use_container_width=True, on_click=set_mode, args=("shop",), key="w_shop")
    with c2:
        st.markdown('<div class="mode-card"><div class="big">🛒</div><h3>I am a Customer</h3>'
                    '<p>Find your shop by name or location, ask “Do you have sugar?”, and build a shopping list by voice.</p></div>',
                    unsafe_allow_html=True)
        st.button("Open Customer Mode →", type="primary", use_container_width=True, on_click=set_mode, args=("cust",), key="w_cust")
    st.write("")
    section("How it works")
    a, b, c = st.columns(3)
    for col, ic, ti, tx in [(a, "1️⃣", "Speak", "Tap the mic and say “I sold rice for 500 rupees”."),
                            (b, "2️⃣", "Understood", "VoiceLedger shows what it heard and what it will do."),
                            (c, "3️⃣", "Done & saved", "Your books, stock and udhaar update instantly.")]:
        col.markdown(f'<div class="vl-card"><div style="font-size:26px">{ic}</div><b>{ti}</b><br>'
                     f'<span style="color:#6B7280;font-size:14px">{tx}</span></div>', unsafe_allow_html=True)


# =========================================================================== shopkeeper pages
def page_dashboard():
    today = db.today_str()
    s_total, s_n = db.sales_summary(SHOP_ID, today, today)
    e_total = db.expense_total(SHOP_ID, today, today)
    prods, low = db.list_products(SHOP_ID), db.low_stock(SHOP_ID)
    header(f"🏪 {esc(SHOP['name'])}", f"Shop ID <b>{SHOP['shop_code']}</b> · {SHOP['shop_type']} · {db.hours_text(SHOP)} · {date.today().strftime('%A, %d %B %Y')}")

    st.markdown('<div class="vl-banner"><h3>🎙️ Just say it — VoiceLedger does the rest</h3>'
                '<p>“I sold rice for 500 rupees” · “Ravi owes me 300 rupees” · “How much did I sell today?”</p></div>',
                unsafe_allow_html=True)
    b1, b2, _sp = st.columns([1.2, 1.2, 2])
    b1.button("🎙️ Talk to VoiceLedger", type="primary", on_click=go, args=("🎙️ Voice Assistant",), key="dash_voice", use_container_width=True)
    b2.button("➕ Add New Shop", on_click=open_add_shop, key="dash_addshop", use_container_width=True)
    st.write("")

    r1 = st.columns(3)
    metric(r1[0], "💰", "Today's Sales", inr(s_total), "since midnight", "#DCFCE7")
    metric(r1[1], "💸", "Today's Expenses", inr(e_total), "money spent", "#FEE2E2")
    metric(r1[2], "📈", "Net Balance", inr(s_total - e_total), "sales − expenses", "#DBEAFE")
    r2 = st.columns(3)
    metric(r2[0], "🧾", "Transactions", s_n, "sales today", "#EDE9FE")
    metric(r2[1], "📦", "Total Products", len(prods), "in inventory", "#FEF3C7")
    metric(r2[2], "⚠️", "Low-stock Alerts", len(low), "need restocking", "#FFEDD5")

    c1, c2 = st.columns(2)
    with c1:
        section("📈 Sales — last 7 days")
        st.altair_chart(bar(pd.DataFrame(db.daily_sales(SHOP_ID, 7)), "Day", "Amount", "#4F46E5"), use_container_width=True)
    with c2:
        section("📉 Expenses — last 7 days")
        st.altair_chart(bar(pd.DataFrame(db.daily_expenses(SHOP_ID, 7)), "Day", "Amount", "#F43F5E"), use_container_width=True)

    section("⚡ Quick actions")
    q = st.columns(4)
    q[0].button("🧾 New sale", on_click=go, args=("🧾 Sales",), use_container_width=True, key="q1")
    q[1].button("💸 Add expense", on_click=go, args=("💸 Expenses",), use_container_width=True, key="q2")
    q[2].button("📦 Add stock", on_click=go, args=("📦 Inventory",), use_container_width=True, key="q3")
    q[3].button("📒 Udhaar", on_click=go, args=("👥 Customers & Udhaar",), use_container_width=True, key="q4")

    c1, c2 = st.columns([1, 1.4])
    with c1:
        section("⚠️ Low-stock alerts")
        if low:
            st.markdown("".join(f'<span class="low-pill">{esc(p["name"])}: {fq(p["stock"])} {p["unit"]} left</span>' for p in low),
                        unsafe_allow_html=True)
        else:
            empty("✅", "All products are well stocked.")
    with c2:
        section("🕒 Recent transactions")
        recent = db.list_sales(SHOP_ID, "2000-01-01", today)[:6]
        if recent:
            df = pd.DataFrame([{"Time": r["created_at"][5:16], "Items": r["items"], "Customer": r["customer"],
                                "Amount": inr(r["total"])} for r in recent])
            st.dataframe(df, hide_index=True, use_container_width=True)
        else:
            empty("🧾", "No sales yet. Record your first sale by voice!")


def page_voice_shop():
    st.markdown('<div class="vl-hero"><h1>🎙️ Voice Assistant</h1><p>Speak naturally. I will record sales, expenses, stock '
                'and udhaar — and tell you exactly what I did.</p></div>', unsafe_allow_html=True)
    voice_panel("shop")
    st.caption("Speech recognition uses a free online service (needs internet). Spoken replies are in English. "
               "Hindi and Telugu support covers common shop words.")


def page_sales():
    header("🧾 Sales", "Record sales, review history and see summaries")
    tab1, tab2, tab3 = st.tabs(["➕ New sale", "📜 History", "📊 Summary"])
    with tab1:
        cart = st.session_state.setdefault("cart", [])
        products = db.list_products(SHOP_ID)
        if not products:
            empty("📦", "Add products in Inventory first.")
        else:
            c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2])
            sel = c1.selectbox("Product", products, key="sale_prod",
                               format_func=lambda p: f"{p['name']} — {inr(p['price'])}/{p['unit']} ({fq(p['stock'])} in stock)")
            qty = c2.number_input("Qty", min_value=0.1, value=1.0, step=1.0, key=f"sale_qty_{sel['id']}")
            price = c3.number_input("Price (₹)", min_value=0.0, value=float(sel["price"]), key=f"sale_price_{sel['id']}")
            c4.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            if c4.button("➕ Add to bill", use_container_width=True):
                cart.append({"product_id": sel["id"], "name": sel["name"], "qty": qty, "price": price, "unit": sel["unit"]})
                if qty > sel["stock"]:
                    st.warning(f"Only {fq(sel['stock'])} {sel['unit']} of {sel['name']} in stock — stock will drop to 0.")
                st.rerun()
        section("🧺 Current bill")
        if not cart:
            empty("🧺", "Your bill is empty. Choose a product and tap “Add to bill”.")
        else:
            for i, it in enumerate(cart):
                a, b, c = st.columns([5, 2, 1])
                a.write(f"**{it['name']}** — {fq(it['qty'])} {it['unit']} × {inr(it['price'])}")
                b.write(inr(it["qty"] * it["price"]))
                if c.button("✖", key=f"rm_{i}"):
                    cart.pop(i)
                    st.rerun()
            total = sum(i["qty"] * i["price"] for i in cart)
            st.markdown(f"### Total: {inr(total)}")
            customers = db.list_customers(SHOP_ID)
            d1, d2 = st.columns(2)
            cust = d1.selectbox("Customer (optional)", [None] + customers, key="sale_cust",
                                format_func=lambda c: "Walk-in customer" if c is None else c["name"])
            pay = d2.radio("Payment", ["Cash / UPI", "Udhaar (credit)"], horizontal=True, key="sale_pay")
            note = st.text_input("Note (optional)", key="sale_note")
            b1, b2 = st.columns(2)
            if b1.button("✅ Save sale", type="primary", use_container_width=True):
                try:
                    sid = db.record_sale(SHOP_ID, cart, cust["id"] if cust else None,
                                         "credit" if pay.startswith("Udhaar") else "cash", note)
                    st.session_state["cart"] = []
                    flash("success", f"Sale #{sid} saved — {inr(total)}. Stock updated.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
            if b2.button("🗑️ Clear bill", use_container_width=True):
                st.session_state["cart"] = []
                st.rerun()
    with tab2:
        start, end = date_range("Date range", "sales_range", 30)
        f1, f2 = st.columns([3, 1])
        search = f1.text_input("🔍 Search (item, customer, note, sale number)", key="sales_search")
        pay = f2.selectbox("Payment", ["All", "cash", "credit"], key="sales_pay")
        rows = db.list_sales(SHOP_ID, start, end, None if pay == "All" else pay, search)
        if not rows:
            empty("🔎", "No sales match these filters.")
        else:
            st.caption(f"{len(rows)} sale(s) · total {inr(sum(r['total'] for r in rows))}")
            df = pd.DataFrame([{"#": r["id"], "Date & time": r["created_at"], "Items": r["items"], "Customer": r["customer"],
                                "Payment": r["payment_type"], "Total": inr(r["total"]), "Note": r["note"]} for r in rows])
            st.dataframe(df, hide_index=True, use_container_width=True)
            with st.expander("🗑️ Delete an incorrect sale"):
                pick = st.selectbox("Choose sale", rows, key="del_sale",
                                    format_func=lambda r: f"#{r['id']} · {r['created_at'][:16]} · {inr(r['total'])} · {r['items']}")
                ok = st.checkbox("Yes, delete this sale. Stock will be restored and any udhaar entry removed.", key="del_sale_ok")
                if st.button("Delete sale", disabled=not ok):
                    db.delete_sale(SHOP_ID, pick["id"])
                    flash("success", f"Sale #{pick['id']} deleted and stock restored.")
                    st.rerun()
    with tab3:
        today = db.today_str()
        t, n = db.sales_summary(SHOP_ID, today, today)
        m, mn = db.sales_summary(SHOP_ID, today[:8] + "01", today)
        c = st.columns(4)
        metric(c[0], "💰", "Today", inr(t), f"{n} sales", "#DCFCE7")
        metric(c[1], "🗓️", "This month", inr(m), f"{mn} sales", "#DBEAFE")
        metric(c[2], "🧮", "Average bill", inr(m / mn if mn else 0), "this month", "#EDE9FE")
        metric(c[3], "📒", "Udhaar given", inr(db.outstanding_total(SHOP_ID)), "outstanding", "#FEF3C7")
        section("📈 Sales — last 14 days")
        st.altair_chart(bar(pd.DataFrame(db.daily_sales(SHOP_ID, 14)), "Day", "Amount"), use_container_width=True)


def page_expenses():
    header("💸 Expenses", "Track where your money goes")
    with st.expander("➕ Add expense", expanded=True):
        with st.form("exp_form", clear_on_submit=True):
            a, b = st.columns(2)
            cat = a.selectbox("Category", db.EXPENSE_CATEGORIES)
            amt = b.number_input("Amount (₹)", min_value=0.0, step=10.0)
            desc = st.text_input("Description", placeholder="e.g. Plastic bags")
            d1, d2 = st.columns(2)
            dt, tm = d1.date_input("Date", value=date.today()), d2.time_input("Time", value=db.now().time().replace(second=0, microsecond=0))
            if st.form_submit_button("Save expense", type="primary"):
                try:
                    db.add_expense(SHOP_ID, cat, amt, desc, f"{dt} {tm.strftime('%H:%M:%S')}")
                    flash("success", f"Expense of {inr(amt)} saved.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    today = db.today_str()
    c = st.columns(3)
    metric(c[0], "📅", "Today", inr(db.expense_total(SHOP_ID, today, today)), "", "#FEE2E2")
    metric(c[1], "🗓️", "This month", inr(db.expense_total(SHOP_ID, today[:8] + "01", today)), "", "#FFEDD5")
    metric(c[2], "🧾", "Last 30 days", inr(db.expense_total(SHOP_ID, (date.today() - timedelta(days=30)).strftime("%Y-%m-%d"), today)), "", "#EDE9FE")
    start, end = date_range("Date range", "exp_range", 30)
    f1, f2 = st.columns([3, 2])
    search = f1.text_input("🔍 Search expenses", key="exp_search")
    cats = f2.multiselect("Category", db.EXPENSE_CATEGORIES, key="exp_cats")
    rows = db.list_expenses(SHOP_ID, start, end, cats, search)
    if not rows:
        empty("💸", "No expenses found for these filters.")
        return
    st.caption(f"{len(rows)} expense(s) · total {inr(sum(r['amount'] for r in rows))}")
    g1, g2 = st.columns([1.5, 1])
    df = pd.DataFrame([{"#": r["id"], "Date & time": r["created_at"], "Category": r["category"],
                        "Description": r["description"], "Amount": inr(r["amount"])} for r in rows])
    g1.dataframe(df, hide_index=True, use_container_width=True)
    bycat = pd.DataFrame(db.expense_by_category(SHOP_ID, start, end))
    if not bycat.empty:
        g2.altair_chart(bar(bycat, "Category", "Amount", "#F43F5E", 280), use_container_width=True)
    with st.expander("🗑️ Delete an expense"):
        pick = st.selectbox("Choose expense", rows, key="del_exp",
                            format_func=lambda r: f"#{r['id']} · {r['created_at'][:16]} · {r['category']} · {inr(r['amount'])}")
        ok = st.checkbox("Yes, delete this expense.", key="del_exp_ok")
        if st.button("Delete expense", disabled=not ok):
            db.delete_expense(SHOP_ID, pick["id"])
            flash("success", "Expense deleted.")
            st.rerun()


def page_inventory():
    header("📦 Inventory", "Products, prices and stock levels")
    low = db.low_stock(SHOP_ID)
    if low:
        st.warning("⚠️ Low stock: " + ", ".join(f"{p['name']} ({fq(p['stock'])} left)" for p in low))
    tab1, tab2, tab3, tab4 = st.tabs(["📋 All products", "➕ Add product", "✏️ Edit / Delete", "🔄 Update stock"])
    with tab1:
        search = st.text_input("🔍 Search products", key="inv_search")
        prods = db.list_products(SHOP_ID, search)
        if not prods:
            empty("📦", "No products found.")
        else:
            st.dataframe(pd.DataFrame([{"Product": p["name"], "Category": p["category"], "Price": inr(p["price"]),
                                        "Unit": p["unit"], "Location": p.get("location") or "—", "In stock": p["stock"], "Min level": p["min_stock"],
                                        "Status": stock_status(p)} for p in prods]),
                         hide_index=True, use_container_width=True)
    with tab2:
        with st.form("add_prod", clear_on_submit=True):
            a, b, c = st.columns(3)
            name = a.text_input("Product name")
            cat = b.selectbox("Category", db.PRODUCT_CATEGORIES)
            unit = c.selectbox("Unit", db.UNITS)
            d, e, f = st.columns(3)
            price = d.number_input("Selling price (₹)", min_value=0.0, step=1.0)
            stock = e.number_input("Stock quantity", min_value=0.0, step=1.0)
            mn = f.number_input("Minimum stock level", min_value=0.0, value=5.0, step=1.0)
            loc = st.text_input("Location in shop (aisle / shelf)", placeholder="e.g. Aisle 3 · Rack B")
            if st.form_submit_button("Add product", type="primary"):
                try:
                    db.add_product(SHOP_ID, name, cat, price, stock, mn, unit, loc)
                    flash("success", f"{name.strip()} added to inventory.")
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))
    prods = db.list_products(SHOP_ID)
    with tab3:
        if not prods:
            empty("📦", "Nothing to edit yet.")
        else:
            p = st.selectbox("Choose product", prods, format_func=lambda x: x["name"], key="edit_pick")
            k = p["id"]
            with st.form(f"edit_{k}"):
                a, b, c = st.columns(3)
                name = a.text_input("Product name", p["name"], key=f"en_{k}")
                cat = b.selectbox("Category", db.PRODUCT_CATEGORIES,
                                  index=db.PRODUCT_CATEGORIES.index(p["category"]) if p["category"] in db.PRODUCT_CATEGORIES else 0, key=f"ec_{k}")
                unit = c.selectbox("Unit", db.UNITS, index=db.UNITS.index(p["unit"]) if p["unit"] in db.UNITS else 0, key=f"eu_{k}")
                d, e, f = st.columns(3)
                price = d.number_input("Selling price (₹)", min_value=0.0, value=float(p["price"]), key=f"ep_{k}")
                stock = e.number_input("Stock quantity", min_value=0.0, value=float(p["stock"]), key=f"es_{k}")
                mn = f.number_input("Minimum stock level", min_value=0.0, value=float(p["min_stock"]), key=f"em_{k}")
                loc = st.text_input("Location in shop (aisle / shelf)", value=p.get("location") or "", key=f"el_{k}")
                if st.form_submit_button("Save changes", type="primary"):
                    try:
                        db.update_product(SHOP_ID, k, name, cat, price, stock, mn, unit, loc)
                        flash("success", f"{name.strip()} updated.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
            with st.expander("🗑️ Delete this product"):
                ok = st.checkbox(f"Yes, permanently delete {p['name']}.", key=f"delp_{k}")
                if st.button("Delete product", disabled=not ok, key=f"delpb_{k}"):
                    db.delete_product(SHOP_ID, k)
                    flash("success", f"{p['name']} deleted.")
                    st.rerun()
    with tab4:
        if prods:
            p = st.selectbox("Product", prods, key="stk_pick", format_func=lambda x: f"{x['name']} ({fq(x['stock'])} {x['unit']})")
            mode = st.radio("Action", ["Add stock (received)", "Set exact stock"], horizontal=True, key="stk_mode")
            q = st.number_input("Quantity", min_value=0.0, step=1.0, key=f"stk_q_{p['id']}")
            if st.button("Update stock", type="primary"):
                if mode.startswith("Add"):
                    new = db.adjust_stock(SHOP_ID, p["id"], q)
                else:
                    db.set_stock(SHOP_ID, p["id"], q)
                    new = q
                flash("success", f"{p['name']} stock is now {fq(new)} {p['unit']}.")
                st.rerun()


def page_customers():
    header("👥 Customers & Udhaar", "Credit given, payments received and who owes you")
    customers = db.list_customers(SHOP_ID)
    owing = [c for c in customers if c["balance"] > 0]
    c = st.columns(3)
    metric(c[0], "📒", "Total udhaar outstanding", inr(sum(x["balance"] for x in owing)), "to collect", "#FEF3C7")
    metric(c[1], "🙋", "Customers owing", len(owing), "", "#FFEDD5")
    metric(c[2], "👥", "Total customers", len(customers), "", "#EDE9FE")
    tab1, tab2 = st.tabs(["📒 Udhaar & ledger", "➕ Add customer"])
    with tab2:
        with st.form("add_cust", clear_on_submit=True):
            n = st.text_input("Customer name")
            ph = st.text_input("Phone number (optional)")
            if st.form_submit_button("Add customer", type="primary"):
                try:
                    db.add_customer(SHOP_ID, n, ph)
                    flash("success", f"{n.strip()} added.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    with tab1:
        search = st.text_input("🔍 Search customers", key="cust_search")
        shown = db.list_customers(SHOP_ID, search)
        if not shown:
            empty("👥", "No customers yet. Add one in the next tab or say “Ravi owes me 300 rupees”.")
            return
        st.dataframe(pd.DataFrame([{"Customer": x["name"], "Phone": mask_phone(x["phone"]),
                                    "Owes you": inr(x["balance"]) if x["balance"] > 0 else "—"} for x in shown]),
                     hide_index=True, use_container_width=True)
        cust = st.selectbox("Open a customer's ledger", shown, format_func=lambda x: x["name"], key="cust_pick")
        cid = cust["id"]
        cust = db.get_customer(SHOP_ID, cid)
        st.markdown(f"### {cust['name']} — owes {inr(max(cust['balance'], 0))}")
        if cust["phone"] and st.toggle("Show phone number", key=f"ph_{cid}"):
            st.write(f"📞 {cust['phone']}")
        a, b = st.columns(2)
        with a.form(f"credit_{cid}", clear_on_submit=True):
            st.markdown("**Give credit (udhaar)**")
            amt = st.number_input("Amount (₹)", min_value=0.0, step=10.0, key=f"cr_a_{cid}")
            note = st.text_input("Note", key=f"cr_n_{cid}")
            if st.form_submit_button("Record credit"):
                try:
                    db.add_credit(SHOP_ID, cid, amt, note or "Credit given")
                    flash("success", f"{inr(amt)} credit recorded for {cust['name']}.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        with b.form(f"pay_{cid}", clear_on_submit=True):
            st.markdown("**Receive payment**")
            amt = st.number_input("Amount (₹)", min_value=0.0, step=10.0, key=f"pay_a_{cid}")
            note = st.text_input("Note", key=f"pay_n_{cid}")
            if st.form_submit_button("Record payment", type="primary"):
                try:
                    db.add_payment(SHOP_ID, cid, amt, note or "Payment received")
                    flash("success", f"Payment of {inr(amt)} from {cust['name']} recorded.")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        t1, t2 = st.tabs(["💳 Credit & payment history", "🛒 Purchase history"])
        with t1:
            hist = db.credit_history(SHOP_ID, cid)
            if hist:
                st.dataframe(pd.DataFrame([{"Date": h["created_at"], "Type": "Credit given" if h["kind"] == "credit" else "Payment received",
                                            "Amount": inr(h["amount"]), "Note": h["note"]} for h in hist]),
                             hide_index=True, use_container_width=True)
            else:
                empty("💳", "No credit or payments yet.")
        with t2:
            sales = db.customer_sales(SHOP_ID, cid)
            if sales:
                st.dataframe(pd.DataFrame([{"Date": s["created_at"], "Items": s["items"], "Payment": s["payment_type"],
                                            "Total": inr(s["total"])} for s in sales]), hide_index=True, use_container_width=True)
            else:
                empty("🛒", "No purchases linked to this customer yet.")


def page_reports():
    header("📊 Reports", "Understand your business and download your data")
    today = db.today_str()
    mstart = today[:8] + "01"
    s, sn = db.sales_summary(SHOP_ID, today, today)
    e = db.expense_total(SHOP_ID, today, today)
    ms, msn = db.sales_summary(SHOP_ID, mstart, today)
    me = db.expense_total(SHOP_ID, mstart, today)
    r1 = st.columns(3)
    metric(r1[0], "💰", "Today's sales", inr(s), f"{sn} transactions", "#DCFCE7")
    metric(r1[1], "💸", "Today's expenses", inr(e), "", "#FEE2E2")
    metric(r1[2], "📈", "Today's net", inr(s - e), "", "#DBEAFE")
    r2 = st.columns(3)
    metric(r2[0], "🗓️", "Monthly sales", inr(ms), f"{msn} transactions", "#DCFCE7")
    metric(r2[1], "🗓️", "Monthly expenses", inr(me), "", "#FEE2E2")
    metric(r2[2], "📈", "Monthly net", inr(ms - me), "", "#DBEAFE")
    c1, c2 = st.columns(2)
    with c1:
        section("🏆 Most sold products (this month)")
        top = db.top_products(SHOP_ID, mstart, today)
        if top:
            st.altair_chart(bar(pd.DataFrame(top), "name", "qty", "#14B8A6"), use_container_width=True)
        else:
            empty("🏆", "No sales this month yet.")
    with c2:
        section("📈 Sales vs expenses — last 14 days")
        d1, d2 = pd.DataFrame(db.daily_sales(SHOP_ID, 14)), pd.DataFrame(db.daily_expenses(SHOP_ID, 14))
        both = pd.concat([d1.assign(Type="Sales"), d2.assign(Type="Expenses")])
        st.altair_chart(alt.Chart(both).mark_line(point=True, strokeWidth=3).encode(
            x=alt.X("Day", sort=None, title=None), y=alt.Y("Amount", title=None),
            color=alt.Color("Type", scale=alt.Scale(range=["#4F46E5", "#F43F5E"]))).properties(height=250), use_container_width=True)
    section("⬇️ Download CSV reports")
    sales = pd.DataFrame(db.list_sales(SHOP_ID, "2000-01-01", today))
    exps = pd.DataFrame(db.list_expenses(SHOP_ID, "2000-01-01", today))
    prods = pd.DataFrame(db.list_products(SHOP_ID))
    credit = pd.DataFrame(db.credit_ledger_all(SHOP_ID))
    d = st.columns(4)
    for col, label, df, fn in [(d[0], "Sales", sales, f"{SHOP['shop_code']}_sales.csv"), (d[1], "Expenses", exps, f"{SHOP['shop_code']}_expenses.csv"),
                               (d[2], "Inventory", prods, f"{SHOP['shop_code']}_inventory.csv"), (d[3], "Udhaar ledger", credit, f"{SHOP['shop_code']}_udhaar.csv")]:
        col.download_button(f"⬇️ {label}", df.to_csv(index=False).encode("utf-8"), fn, "text/csv",
                            use_container_width=True, disabled=df.empty, key=f"dl_{fn}")
    section("🧾 Transaction history")
    if sales.empty:
        empty("🧾", "No transactions yet.")
    else:
        st.dataframe(sales.rename(columns={"id": "#", "created_at": "Date & time", "customer": "Customer",
                                           "payment_type": "Payment", "total": "Total", "items": "Items", "note": "Note"}),
                     hide_index=True, use_container_width=True)
    with st.expander("⚙️ Demo data"):
        st.caption("Reset THIS shop only back to sample data (other shops are not touched).")
        ok = st.checkbox("Yes, erase this shop's data and restore sample data", key="reset_ok")
        if st.button("Reset demo data", disabled=not ok):
            db.reset_shop_data(SHOP_ID)
            flash("success", "Sample data restored.")
            st.rerun()


# =========================================================================== customer pages
def page_customer_assistant():
    st.markdown('<div class="vl-hero"><h1>🛍️ ' + esc(SHOP["name"]) + '</h1><p>Ask about prices, availability and where things are, and build your shopping '
                'list by voice. Answers come only from this shop\'s records. Nothing here places an order or takes payment.</p></div>',
                unsafe_allow_html=True)
    shop_card(SHOP, compact=True)
    voice_panel("cust")
    sid = st.session_state["sid"]
    st.write("")
    c1, c2 = st.columns([1.3, 1])
    with c1:
        section("📝 My shopping list")
        rows = db.sl_get(SHOP_ID, sid)
        if not rows:
            empty("📝", "Your list is empty. Say “I need one litre of milk”.")
        else:
            for r in rows:
                a, b, c, d = st.columns([3, 1.6, 1.4, 0.8])
                a.markdown(f"**{r['name']}**  \n<span style='color:#6B7280;font-size:12px'>{inr(r['price'])}/{r['unit']}</span>",
                           unsafe_allow_html=True)
                q = b.number_input("Qty", min_value=0.0, value=float(r["qty"]), step=1.0, key=f"lq_{r['product_id']}_{r['qty']}",
                                   label_visibility="collapsed")
                if q != r["qty"]:
                    db.sl_set(SHOP_ID, sid, r["product_id"], q)
                    st.rerun()
                c.markdown(f"**{inr(r['line_total'])}**")
                if d.button("✖", key=f"lr_{r['product_id']}"):
                    db.sl_remove(SHOP_ID, sid, r["product_id"])
                    st.rerun()
                if r["qty"] > r["stock"]:
                    st.caption(f"⚠️ Shop has only {fq(r['stock'])} {r['unit']} of {r['name']}.")
            st.markdown(f'<div class="vl-card" style="background:#EEF2FF"><b>Estimated total: {inr(db.sl_total(SHOP_ID, sid))}</b><br>'
                        f'<span style="color:#6B7280;font-size:12.5px">An estimate only — no order is placed.</span></div>',
                        unsafe_allow_html=True)
            if st.button("Clear list"):
                db.sl_clear(SHOP_ID, sid)
                st.rerun()
    with c2:
        section("🔎 Quick search")
        q = st.text_input("Search products", key="cust_q", placeholder="e.g. sugar")
        found = db.list_products(SHOP_ID, q) if q else db.list_products(SHOP_ID)[:6]
        for p in found[:8]:
            tag = "Out of stock" if p["stock"] <= 0 else ("Few left" if p["stock"] <= p["min_stock"] else "In stock")
            st.markdown(f'<div class="vl-card" style="padding:10px 14px;margin-bottom:8px"><b>{esc(p["name"])}</b> · '
                        f'{inr(p["price"])}/{p["unit"]}<br><span style="font-size:12px;color:#6B7280">{tag} · 📍 {esc(p.get("location") or "ask at counter")}</span></div>',
                        unsafe_allow_html=True)


def page_browse():
    header("🔎 Browse Products", "Everything this shop has right now")
    q = st.text_input("Search products", key="browse_q", placeholder="Search by name or category")
    prods = db.list_products(SHOP_ID, q)
    cats = ["All"] + sorted({p["category"] for p in prods})
    cat = st.radio("Category", cats, horizontal=True, key="browse_cat")
    prods = [p for p in prods if cat == "All" or p["category"] == cat]
    if not prods:
        empty("🔎", "No products found.")
        return
    cols = st.columns(3)
    for i, p in enumerate(prods):
        tag = ("🔴 Out of stock" if p["stock"] <= 0 else "🟠 Few left" if p["stock"] <= p["min_stock"] else "🟢 In stock")
        with cols[i % 3]:
            st.markdown(f'<div class="vl-card"><div style="font-size:12px;color:#6B7280">{esc(p["category"])}</div>'
                        f'<div style="font-size:17px;font-weight:600;color:#1E1B4B">{esc(p["name"])}</div>'
                        f'<div style="font-size:22px;font-weight:700;color:#4F46E5">{inr(p["price"])}'
                        f'<span style="font-size:12px;color:#6B7280"> /{p["unit"]}</span></div>'
                        f'<div style="font-size:13px;margin-top:4px">{tag}<br>📍 {esc(p.get("location") or "Ask at the counter")}</div></div>', unsafe_allow_html=True)
            if p["stock"] > 0:
                st.button("➕ Add to my list", key=f"br_{p['id']}", use_container_width=True,
                          on_click=lambda pid=p["id"], sh=SHOP_ID: db.sl_add(sh, st.session_state["sid"], pid, 1))


# =========================================================================== shop helpers (multi-shop)
def shop_card(shop, compact=False, extra_html=""):
    state = "🟢 Open now" if db.is_open_now(shop) else "🔴 Closed now"
    st.markdown(f'<div class="vl-card"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px">'
                f'<div style="font-size:{17 if compact else 19}px;font-weight:700;color:#1E1B4B">🏪 {esc(shop["name"])}</div>'
                f'<div><span class="badge intent">{esc(shop["shop_type"])}</span><span class="badge intent">{esc(shop["shop_code"])}</span></div></div>'
                f'<div style="color:#4B5563;font-size:14px;margin-top:6px">📍 {esc(shop["address"])}<br>'
                f'🕒 {db.hours_text(shop)} · {state}<br>📞 {esc(shop["contact"])}</div>{extra_html}</div>', unsafe_allow_html=True)


def shop_fields(key, shop=None):
    """Shop details inputs (call inside st.form). Returns a dict of the values."""
    a, b = st.columns(2)
    name = a.text_input("Shop name *", value=shop["name"] if shop else "", key=f"{key}_name")
    stype = b.selectbox("Shop type *", db.SHOP_TYPES, key=f"{key}_type",
                        index=db.SHOP_TYPES.index(shop["shop_type"]) if shop else 0)
    address = st.text_area("Shop address / location *", value=shop["address"] if shop else "", height=80, key=f"{key}_addr",
                           placeholder="Street, area, city")
    contact = st.text_input("Contact details * (phone or email)", value=shop["contact"] if shop else "", key=f"{key}_contact")
    c, d = st.columns(2)
    opens = c.time_input("Opens at", value=dtime.fromisoformat(shop["open_time"]) if shop else dtime(8, 0), key=f"{key}_open")
    closes = d.time_input("Closes at", value=dtime.fromisoformat(shop["close_time"]) if shop else dtime(21, 0), key=f"{key}_close")
    return dict(name=name, address=address, contact=contact, shop_type=stype,
                open_time=opens.strftime("%H:%M"), close_time=closes.strftime("%H:%M"))


def add_shop_form(first=False):
    with st.form("add_shop_form", clear_on_submit=False):
        vals = shop_fields("new")
        sample = st.checkbox("Fill this shop with sample products and data (handy for a demo)", value=first)
        if st.form_submit_button("🏬 Register shop", type="primary"):
            try:
                new_id = db.create_shop(OWNER["id"], sample=sample, **vals)
                st.session_state["active_shop"] = new_id
                shop = db.get_shop(new_id)
                flash("success", f"{shop['name']} registered! Its unique Shop ID is {shop['shop_code']}.")
                st.rerun()
            except ValueError as e:
                st.error(str(e))


def open_add_shop():
    st.session_state["nav_shop"] = "🏬 My Shops"
    st.session_state["shops_tab"] = "➕ Add New Shop"


def manage_shop(shop_id):
    st.session_state["active_shop"] = shop_id
    st.session_state["nav_shop"] = "🏠 Dashboard"


def qr_png(url):
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="png", scale=8, border=2, dark="#1E1B4B")
    return buf.getvalue()


def page_shops():
    header("🏬 My Shops", "One login, many shops — each with its own Shop ID and completely separate records")
    shops = db.owner_shops(OWNER["id"])
    tab = st.radio("Section", ["📋 My shops", "➕ Add New Shop", "✏️ Edit shop details", "🔳 QR codes"],
                   horizontal=True, key="shops_tab", label_visibility="collapsed")
    if tab == "📋 My shops":
        for s in shops:
            _, n = db.sales_summary(s["id"], "2000-01-01", "2100-01-01")
            active = " · ✅ currently selected" if s["id"] == SHOP_ID else ""
            shop_card(s, extra_html=f'<div style="color:#6B7280;font-size:12.5px;margin-top:6px">{len(db.list_products(s["id"]))} products · '
                                    f'{n} sales recorded{active}</div>')
            st.button(f"Manage {s['name']}", key=f"manage_{s['id']}", on_click=manage_shop, args=(s["id"],))
    elif tab == "➕ Add New Shop":
        st.markdown("Register another shop under your account. It gets its own **unique Shop ID**, products, stock, prices, "
                    "sales, expenses and reports.")
        add_shop_form()
    elif tab == "✏️ Edit shop details":
        s = st.selectbox("Shop to edit", shops, index=[x["id"] for x in shops].index(SHOP_ID), key=f"edit_shop_pick_{SHOP_ID}",
                         format_func=lambda x: f"{x['name']} ({x['shop_code']})")
        st.caption(f"Shop ID {s['shop_code']} — cannot be changed.")
        with st.form(f"edit_shop_{s['id']}"):
            vals = shop_fields(f"es{s['id']}", s)
            if st.form_submit_button("Save changes", type="primary"):
                try:
                    db.update_shop(OWNER["id"], s["id"], **vals)
                    flash("success", f"{vals['name']} updated.")
                    st.rerun()
                except (ValueError, PermissionError) as e:
                    st.error(str(e))
    else:
        base = st.text_input("App address used inside the QR code", key="base_url",
                             value=os.environ.get("VOICELEDGER_PUBLIC_URL", "http://localhost:8501"))
        st.caption("A phone cannot open “localhost”. For real scanning use your laptop's network address "
                   "(e.g. http://192.168.1.5:8501) or your deployed link.")
        base = base.strip().rstrip("/")
        cols = st.columns(2)
        for i, s in enumerate(shops):
            url = f"{base}/?shop={s['shop_code']}"
            with cols[i % 2]:
                st.markdown(f"**{esc(s['name'])}** · {s['shop_code']}")
                if segno is None:
                    st.warning("Install the QR library: pip install segno")
                else:
                    png = qr_png(url)
                    st.image(png, width=220)
                    st.download_button("⬇️ Download QR", png, f"{s['shop_code']}_qr.png", "image/png", key=f"qr_{s['id']}")
                st.code(url, language=None)


def page_login():
    st.markdown('<div class="vl-hero"><h1>🔐 Shopkeeper login</h1><p>One account can run many shops. '
                'Demo account: username <b>demo</b> · password <b>demo123</b></p></div>', unsafe_allow_html=True)
    t1, t2 = st.tabs(["Log in", "Create account"])
    with t1:
        with st.form("login"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Log in", type="primary"):
                owner = db.authenticate(u, p)
                if owner:
                    st.session_state["owner"] = owner
                    st.rerun()
                st.error("Wrong username or password.")
    with t2:
        with st.form("signup"):
            n = st.text_input("Your name")
            u = st.text_input("Choose a username")
            p1 = st.text_input("Password (6+ characters)", type="password")
            p2 = st.text_input("Repeat password", type="password")
            if st.form_submit_button("Create account", type="primary"):
                if p1 != p2:
                    st.error("Passwords do not match.")
                else:
                    try:
                        oid = db.create_owner(u, n, p1)
                        st.session_state["owner"] = db.authenticate(u, p1)
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))


def page_first_shop():
    st.markdown('<div class="vl-hero"><h1>🏬 Register your first shop</h1><p>Tell us about your shop. You can add more shops '
                'any time from the dashboard.</p></div>', unsafe_allow_html=True)
    add_shop_form(first=True)


def select_cust_shop(shop_id):
    st.session_state["cust_shop_id"] = shop_id
    st.session_state["nav_cust"] = "🛍️ Shopping Assistant"


def change_cust_shop():
    st.session_state["cust_shop_id"] = None


def page_pick_shop():
    st.markdown('<div class="vl-hero"><h1>📍 Find your shop</h1><p>Search by shop name or location, then choose the shop you are '
                'visiting. The assistant will use only that shop\'s products, prices and stock.</p></div>', unsafe_allow_html=True)
    q = st.text_input("🔍 Shop name, area or city (or Shop ID)", key="shop_search", placeholder="e.g. Lakshmi Kirana, Ring Road")
    results = db.search_shops(q)
    if not results:
        empty("🔎", "No shop matches your search. Try a different name or area.")
        return
    st.caption(f"{len(results)} shop(s) found")
    for s in results:
        shop_card(s)
        st.button(f"Shop at {s['name']} →", type="primary", key=f"pick_{s['id']}", on_click=select_cust_shop, args=(s["id"],))


# =========================================================================== main router
st.session_state.setdefault("mode", None)
st.session_state.setdefault("sid", uuid.uuid4().hex)

# QR code deep link:  http://host:8501/?shop=VL-XXXXXX  -> straight into that shop's customer screen
_qp = st.query_params.get("shop")
if _qp and not st.session_state.get("qr_done"):
    st.session_state["qr_done"] = True
    _s = db.get_shop_by_code(_qp)
    if _s:
        st.session_state.update(mode="cust", cust_shop_id=_s["id"])
    else:
        flash("error", f"Shop ID “{_qp}” was not found. Please search for your shop below.")
        st.session_state["mode"] = "cust"

OWNER = st.session_state.get("owner")
mode = st.session_state["mode"]
owner_shops = []

with st.sidebar:
    st.markdown('<div class="vl-brand"><div class="logo">🎙️</div><div><div class="name">VoiceLedger</div>'
                '<div class="tag">Your Shop, Your Voice, Your Business.</div></div></div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.button("🏪 Shop", key="m_shop", use_container_width=True, type="primary" if mode == "shop" else "secondary",
              on_click=set_mode, args=("shop",))
    c2.button("🛒 Customer", key="m_cust", use_container_width=True, type="primary" if mode == "cust" else "secondary",
              on_click=set_mode, args=("cust",))
    st.write("")
    page = None
    if mode == "shop" and OWNER:
        st.caption(f"👤 {OWNER['full_name']}")
        owner_shops = db.owner_shops(OWNER["id"])
        if owner_shops:
            ids = [s["id"] for s in owner_shops]
            cur = st.session_state.get("active_shop")
            cur = cur if cur in ids else ids[0]
            SHOP_ID = st.selectbox("🏬 Active shop", ids, index=ids.index(cur),
                                   format_func=lambda i: next(f"{s['name']} · {s['shop_code']}" for s in owner_shops if s["id"] == i))
            st.session_state["active_shop"] = SHOP_ID
            if not db.owner_owns_shop(OWNER["id"], SHOP_ID):  # permission check
                st.stop()
            SHOP = db.get_shop(SHOP_ID)
            page = st.radio("Navigate", SHOP_PAGES, key="nav_shop", label_visibility="collapsed")
        st.button("🚪 Log out", key="logout", use_container_width=True,
                  on_click=lambda: st.session_state.update(owner=None, active_shop=None))
    elif mode == "cust":
        SHOP = db.get_shop(st.session_state["cust_shop_id"]) if st.session_state.get("cust_shop_id") else None
        if SHOP:
            SHOP_ID = SHOP["id"]
            st.caption(f"🏪 {SHOP['name']}\n\n📍 {SHOP['address']}")
            page = st.radio("Navigate", CUST_PAGES, key="nav_cust", label_visibility="collapsed")
            st.button("🔄 Change shop", key="chg_shop", use_container_width=True, on_click=change_cust_shop)
    st.write("")
    st.button("🏠 Welcome screen", key="m_home", use_container_width=True, on_click=set_mode, args=(None,))
    st.caption("Each shop's data is stored separately in SQLite.")

# never carry bills / voice results from one shop into another
_ctx = (mode, SHOP_ID)
if st.session_state.get("_ctx") != _ctx:
    st.session_state["_ctx"] = _ctx
    for _k in ["cart", "result_shop", "result_cust", "history_shop", "history_cust", "pending_shop", "pending_cust"]:
        st.session_state.pop(_k, None)

show_flash()
if mode is None:
    page_welcome()
elif mode == "shop":
    if not OWNER:
        page_login()
    elif not owner_shops:
        page_first_shop()
    else:
        st.markdown(f'<div class="shop-pill">🏪 {esc(SHOP["name"])} <span>{SHOP["shop_code"]}</span></div>', unsafe_allow_html=True)
        {"🏠 Dashboard": page_dashboard, "🏬 My Shops": page_shops, "🎙️ Voice Assistant": page_voice_shop, "🧾 Sales": page_sales,
         "💸 Expenses": page_expenses, "📦 Inventory": page_inventory, "👥 Customers & Udhaar": page_customers,
         "📊 Reports": page_reports}[page]()
else:
    if not SHOP:
        page_pick_shop()
    else:
        {"🛍️ Shopping Assistant": page_customer_assistant, "🔎 Browse Products": page_browse}[page]()
