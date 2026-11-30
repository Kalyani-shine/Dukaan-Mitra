"""VoiceLedger – command understanding and actions.

Takes the sentence the person said (or typed), works out what they want (the "intent"),
performs the REAL action in the database and returns an honest result message.
English is fully supported. Hindi and Telugu are supported at keyword level: common
words are translated into English keywords first, then the same rules are used.
"""
import os
import re
from datetime import timedelta

import database as db

def get_cloud_ai_status():
    """Returns (status_code, status_message) regarding external cloud AI keys."""
    gemini = os.environ.get("GEMINI_API_KEY", "").strip()
    openai = os.environ.get("OPENAI_API_KEY", "").strip()
    if gemini:
        return "configured", "Google Gemini API key configured"
    if openai:
        return "configured", "OpenAI API key configured"
    return "not_set", "Cloud AI key not set (operating with built-in offline NLP engine)"

NAME = r"[A-Za-z\u0900-\u097F\u0C00-\u0C7F]+"
PRONOUNS = {"i", "we", "you", "me", "he", "she", "they", "someone", "customer", "a", "the", "my", "it"}
UNIT_RE = (r"(?:kg|kgs|kilo|kilos|kilogram|kilograms|gram|grams|packet|packets|pack|packs|litre|litres|liter|"
           r"liters|piece|pieces|pcs|pc|dozen|bottle|bottles|units|unit|bars|bar|boxes|box|l|g)")

# Hindi / Telugu / Hinglish words -> English keywords (used before parsing)
NATIVE = {
    # numbers
    "एक": " one ", "दो": " two ", "तीन": " three ", "चार": " four ", "पांच": " five ", "पाँच": " five ",
    "छह": " six ", "सात": " seven ", "आठ": " eight ", "नौ": " nine ", "दस": " ten ", "बीस": " twenty ",
    "तीस": " thirty ", "चालीस": " forty ", "पचास": " fifty ", "सौ": " hundred ", "हज़ार": " thousand ",
    "हजार": " thousand ", "ఒకటి": " one ", "ఒక": " one ", "రెండు": " two ", "మూడు": " three ",
    "నాలుగు": " four ", "ఐదు": " five ", "ఆరు": " six ", "ఏడు": " seven ", "ఎనిమిది": " eight ",
    "తొమ్మిది": " nine ", "పది": " ten ", "ఇరవై": " twenty ", "ముప్పై": " thirty ", "యాభై": " fifty ",
    "వంద": " hundred ", "వెయ్యి": " thousand ",
    # money
    "रुपये": " rupees ", "रुपए": " rupees ", "रुपया": " rupees ", "రూపాయలు": " rupees ", "రూపాయి": " rupees ",
    # actions
    "बेचा": " sold ", "बेची": " sold ", "बेचे": " sold ", "बिक्री": " sold ", "बिका": " sold ", "becha": " sold ",
    "bechi": " sold ", "అమ్మాను": " sold ", "అమ్మినాను": " sold ", "అమ్మకం": " sold ", "అమ్మా": " sold ",
    "खर्च": " expense ", "ఖర్చు": " expense ", "kharcha": " expense ", "kharch": " expense ",
    "उधारी": " credit ", "उधार": " credit ", "అప్పు": " credit ", "udhaar": " credit ", "udhar": " credit ",
    "चुकाए": " paid ", "चुकाया": " paid ", "वापस": " paid ", "दिए": " paid ", "दिया": " paid ", "wapas": " paid ",
    "చెల్లించాడు": " paid ", "చెల్లించారు": " paid ", "చెల్లించింది": " paid ", "ఇచ్చాడు": " paid ",
    "दिखाओ": " show ", "दिखाइए": " show ", "दिखाएं": " show ", "दिखाएँ": " show ", "చూపించు": " show ",
    "చూపించండి": " show ", "dikhao": " show ", "कितना": " how much ", "कितने": " how much ",
    "ఎంత": " how much ", "ఎన్ని": " how much ", "kitna": " how much ", "kitne": " how much ",
    "आज": " today ", "ఈరోజు": " today ", "నేడు": " today ", "aaj": " today ",
    "स्टॉक": " stock ", "స్టాక్": " stock ", "जोड़ो": " add ", "जोड़ें": " add ", "जोड़": " add ",
    "జోడించు": " add ", "జోడించండి": " add ", "కలపండి": " add ", "jodo": " add ",
    "कम": " low ", "తక్కువ": " low ", "है क्या": " available ", "ఉందా": " available ",
    "चाहिए": " i need ", "కావాలి": " i need ", "chahiye": " i need ", "हटाओ": " remove ", "हटा": " remove ",
    "తీసివేయి": " remove ", "సూచి": " list ", "सूची": " list ", "జాబితా": " list ", "कीमत": " price ",
    "दाम": " price ", "ధర": " price ",
    # products
    "चावल": " rice ", "chawal": " rice ", "బియ్యం": " rice ", "चीनी": " sugar ", "cheeni": " sugar ",
    "చక్కెర": " sugar ", "పంచదార": " sugar ", "दूध": " milk ", "doodh": " milk ", "పాలు": " milk ",
    "बिस्कुट": " biscuits ", "बिस्किट": " biscuits ", "biskut": " biscuits ", "బిస్కెట్లు": " biscuits ",
    "గోధుమ పిండి": " atta ", "आटा": " atta ", "तेल": " oil ", "నూనె": " oil ", "नमक": " salt ",
    "namak": " salt ", "ఉప్పు": " salt ", "चाय": " tea ", "chai": " tea ", "టీ": " tea ", "తేయాకు": " tea ",
    "दाल": " dal ", "పప్పు": " dal ", "साबुन": " soap ", "sabun": " soap ", "సబ్బు": " soap ",
    "अंडे": " eggs ", "अंडा": " eggs ", "గుడ్లు": " eggs ", "గుడ్డు": " eggs ", "मैगी": " maggi ",
}
_NATIVE_SORTED = sorted(NATIVE.items(), key=lambda kv: -len(kv[0]))
_DIGITS = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "01234567890123456789")

_UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def inr(x):
    """Format a number in Indian rupee style: 1234567.5 -> ₹12,34,567.50"""
    x = float(x)
    neg, x = x < 0, abs(x)
    whole, frac = f"{x:.2f}".split(".")
    if len(whole) > 3:
        head, tail, parts = whole[:-3], whole[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    text = f"₹{whole}" if frac == "00" else f"₹{whole}.{frac}"
    return ("-" if neg else "") + text


def fq(q):
    return f"{float(q):g}"


def words_to_digits(text):
    toks, out, cur, i = text.split(), [], None, 0

    def flush():
        nonlocal cur
        if cur is not None:
            out.append(str(cur))
            cur = None

    while i < len(toks):
        t = toks[i]
        if t in _UNITS:
            cur = (cur or 0) + _UNITS[t]
        elif t in _TENS:
            cur = (cur or 0) + _TENS[t]
        elif t == "hundred":
            cur = cur or 0
            last = cur % 1000
            cur = cur - last + (last or 1) * 100
        elif t == "thousand":
            cur = (cur or 1) * 1000
        elif t == "and" and cur is not None and i + 1 < len(toks) and (toks[i + 1] in _UNITS or toks[i + 1] in _TENS):
            pass
        else:
            flush()
            out.append(t)
        i += 1
    flush()
    return " ".join(out)


def normalize(raw):
    t = raw.lower().translate(_DIGITS)
    for k, v in _NATIVE_SORTED:
        if k.isascii():
            t = re.sub(rf"\b{re.escape(k)}\b", v, t)
        else:
            t = t.replace(k, v)
    t = t.replace("₹", " rupees ").replace("'", "").replace("’", "")
    t = re.sub(r"\b(?:rs|inr|rupee)\b\.?", " rupees ", t)
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)
    t = re.sub(r"[?!;:\"।,]", " ", t)
    t = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)
    t = words_to_digits(re.sub(r"\s+", " ", t).strip())
    return t


def extract_amount(t, fallback=False):
    """Returns (amount or None, text with the amount removed)."""
    for pat in (r"(\d+(?:\.\d+)?)\s*rupees", r"rupees\s*(\d+(?:\.\d+)?)",
                rf"\b(?:for|worth)\s+(\d+(?:\.\d+)?)(?!\s*{UNIT_RE}\b)(?![\d.])"):
        m = re.search(pat, t)
        if m:
            return float(m.group(1)), t[:m.start()] + " " + t[m.end():]
    if fallback:
        nums = list(re.finditer(r"\d+(?:\.\d+)?", t))
        if nums:
            m = nums[-1]
            return float(m.group()), t[:m.start()] + " " + t[m.end():]
    return None, t


def extract_qty(t):
    m = re.search(rf"(\d+(?:\.\d+)?)\s*({UNIT_RE})?", t)
    if not m:
        return None
    q = float(m.group(1))
    return q * 12 if m.group(2) == "dozen" else q


def _has(t, *words):
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", t) for w in words)


def _res(ok, intent, message):
    return {"ok": ok, "intent": intent, "message": message}


def _guess_category(desc):
    hints = {"Supplies": ["suppl", "packag", "bag", "stationery", "material"], "Rent": ["rent"],
             "Utilities": ["electric", "bill", "power", "water", "wifi", "internet", "phone", "recharge"],
             "Transport": ["transport", "petrol", "diesel", "auto", "fuel", "delivery", "travel"],
             "Salary": ["salary", "wage", "worker", "helper"], "Food": ["tea", "snack", "food", "lunch", "dinner"]}
    d = desc.lower()
    for cat, keys in hints.items():
        if any(k in d for k in keys):
            return cat
    return "Other"


def _person(t, shop_id):
    """Find a customer name in the sentence: known customers first, then grammar patterns."""
    c = db.find_customer_in_text(shop_id, t)
    if c:
        return c["name"]
    for pat in (rf"(?:credit|udhaar)\s+(?:to|for)\s+({NAME}(?: {NAME})?)",
                rf"^(?:and |so |also |please )?({NAME}(?: {NAME})?)\s+(?:ne )?(?:\d+(?:\.\d+)? (?:rupees )?)?"
                rf"(?:owes|owe|took|taken|paid|borrowed|returned|repaid|gave|credit)"):
        m = re.search(pat, t)
        if m:
            name = m.group(1).strip()
            if name.split()[0] not in PRONOUNS:
                return name.title() if name.isascii() else name
    return None


EXAMPLES_SHOP = ["I sold rice for 500 rupees", "I spent 200 rupees on shop supplies",
                 "Add 20 packets of biscuits to stock", "How much did I sell today?", "Show my expenses",
                 "Ravi owes me 300 rupees", "Ravi paid 100 rupees", "How many milk packets are left?",
                 "Show products that are low in stock", "Who owes me money?"]
EXAMPLES_CUST = ["Do you have sugar?", "Add two packets of biscuits to my shopping list",
                 "I need one litre of milk", "How much will my shopping cost?", "Remove rice from my list",
                 "What is the price of tea powder?", "Show my list", "Where is the rice?", "What time does the shop open?"]

HELP_SHOP = ("I couldn't match that to an action. Try something like: “I sold rice for 500 rupees”, "
             "“I spent 200 rupees on supplies”, “Add 20 packets of biscuits to stock”, “Ravi owes me 300 rupees” "
             "or “How much did I sell today?”.")


# =========================================================================== SHOPKEEPER
def run_shopkeeper(raw, shop_id):
    t = normalize(raw)
    if not t:
        return _res(False, "empty", "I didn't catch anything. Please speak or type a command.")
    today = db.today_str()
    month_start = today[:8] + "01"
    prod = db.find_product_in_text(shop_id, t)
    amount, t_noamt = extract_amount(t)
    amount_fb, t_noamt_fb = extract_amount(t, fallback=True)
    is_query = _has(t, "show", "list", "view", "display", "how", "what", "total", "who", "which")

    # 0) key status check --------------------------------------------------
    if _has(t, "api key", "secret key", "key set", "openai key", "gemini key") or (_has(t, "key") and _has(t, "set", "status", "check")):
        status, msg = get_cloud_ai_status()
        if status == "not_set":
            return _res(True, "key_status", "Key not set: Dukaan-Mitra starts and runs fully offline with its built-in NLP engine without any secret keys. (Optional GEMINI_API_KEY can be added in .env if desired).")
        return _res(True, "key_status", f"Cloud AI key status: {msg}.")

    # 1) low stock ---------------------------------------------------------
    if _has(t, "low", "running", "shortage", "finishing") and _has(t, "stock", "products", "items", "inventory"):
        low = db.low_stock(shop_id)
        if not low:
            return _res(True, "low_stock", "Good news — all products are above their minimum stock level.")
        lines = [f"• {p['name']}: {fq(p['stock'])} {p['unit']} left (minimum {fq(p['min_stock'])})" for p in low]
        return _res(True, "low_stock", f"{len(low)} product(s) are low on stock:\n" + "\n".join(lines))

    # 2) who owes / credit summary ----------------------------------------
    if (_has(t, "who") and _has(t, "owe", "owes", "credit")) or _has(t, "outstanding") or \
            (_has(t, "credit") and _has(t, "show", "list", "summary", "all") and amount_fb is None):
        owing = [c for c in db.list_customers(shop_id) if c["balance"] > 0]
        if not owing:
            return _res(True, "credit_list", "Nobody owes you money right now.")
        lines = [f"• {c['name']} owes {inr(c['balance'])}" for c in sorted(owing, key=lambda c: -c["balance"])]
        return _res(True, "credit_list", f"Total outstanding: {inr(sum(c['balance'] for c in owing))}\n" + "\n".join(lines))

    # 3) how much does X owe ----------------------------------------------
    cust = db.find_customer_in_text(shop_id, t)
    if cust and _has(t, "how much") and _has(t, "owe", "owes", "balance", "pending", "due"):
        b = cust["balance"]
        return _res(True, "credit_balance", f"{cust['name']} owes {inr(b)}." if b > 0 else f"{cust['name']} has no pending credit.")

    # 4) a sale (or a sales question) ---------------------------------------
    if _has(t, "sold", "sell", "selling", "sale", "sales"):
        qty_given = extract_qty(t_noamt)
        if not is_query and _has(t, "sold", "sell") and (amount is not None or (prod and qty_given)):
            credit = _has(t, "credit")
            cid = None
            note_extra = ""
            if credit:
                name = _person(t, shop_id) or (re.search(rf"\bto\s+({NAME})", t) or [None, None])[1]
                if not name:
                    return _res(False, "sale", "Who is this credit sale for? Say the customer's name, e.g. “I sold rice for 100 rupees on credit to Ravi”.")
                c, created = db.find_or_create_customer(shop_id, name.title() if name.isascii() else name)
                cid = c["id"]
                note_extra = f" on credit to {c['name']}" + (" (new customer added)" if created else "")
            if prod:
                if amount is None:
                    qty, amt = qty_given, qty_given * prod["price"]
                elif qty_given and not _has(t_noamt, "rupees"):
                    qty, amt = qty_given, amount
                else:
                    qty, amt = (round(amount / prod["price"], 2) if prod["price"] else 1.0), amount
                item = {"product_id": prod["id"], "name": prod["name"], "qty": qty, "price": amt / qty}
                sid = db.record_sale(shop_id, [item], cid, "credit" if credit else "cash", "Voice command")
                left = db.get_product(shop_id, prod["id"])["stock"]
                msg = (f"Recorded sale #{sid}: {fq(qty)} {prod['unit']} of {prod['name']} for {inr(amt)}{note_extra}. "
                       f"Stock left: {fq(left)} {prod['unit']}.")
                if amount is not None and not qty_given:
                    msg += f" (Quantity worked out from your price list: {inr(prod['price'])}/{prod['unit']}.)"
                if left <= prod["min_stock"]:
                    msg += f" ⚠️ {prod['name']} is now low on stock."
                return _res(True, "sale", msg)
            m = re.search(r"(?:sold|sell|sale of)\s+(?:\d+(?:\.\d+)?\s*(?:" + UNIT_RE + r")?\s+)?(?:of\s+)?(.+?)\s*$", t_noamt)
            name = re.sub(r"\b(for|worth|on|credit|to)\b.*$", "", m.group(1)).strip().title() if m else ""
            name = name or "General items"
            sid = db.record_sale(shop_id, [{"product_id": None, "name": name, "qty": 1, "price": amount}],
                                 cid, "credit" if credit else "cash", "Voice command")
            return _res(True, "sale", f"Recorded sale #{sid}: {name} for {inr(amount)}{note_extra}. "
                                      f"“{name}” isn't in your inventory, so no stock was changed.")
        start = month_start if _has(t, "month") else today
        total, n = db.sales_summary(shop_id, start, today)
        label = "This month's" if start == month_start else "Today's"
        return _res(True, "sales_today", f"{label} sales: {inr(total)} from {n} transaction(s).")

    # 5) customer paid back (repayment) --------------------------------------
    if _has(t, "paid", "returned", "repaid", "repay", "settled") and amount_fb is not None:
        name = _person(t, shop_id)
        if name:
            c, created = db.find_or_create_customer(shop_id, name)
            try:
                db.add_payment(shop_id, c["id"], amount_fb)
            except ValueError as e:
                return _res(False, "credit_payment", f"Not recorded: {e}")
            return _res(True, "credit_payment", f"Recorded payment of {inr(amount_fb)} from {c['name']}. "
                                                f"Remaining balance: {inr(db.get_customer(shop_id, c['id'])['balance'])}.")

    # 6) credit given ------------------------------------------------------
    if _has(t, "owes", "owe", "took", "taken", "credit", "borrowed") and amount_fb is not None and not is_query:
        name = _person(t, shop_id)
        if name:
            c, created = db.find_or_create_customer(shop_id, name)
            db.add_credit(shop_id, c["id"], amount_fb, "Credit (voice)")
            return _res(True, "credit_given", f"Recorded {inr(amount_fb)} credit for {c['name']}"
                                              f"{' (new customer added)' if created else ''}. "
                                              f"Total owed: {inr(db.get_customer(shop_id, c['id'])['balance'])}.")
        return _res(False, "credit_given", "Whose credit is this? Please say the customer's name, e.g. “Ravi owes me 300 rupees”.")

    # 7) expenses ------------------------------------------------------------
    if _has(t, "expense", "expenses", "spent", "spend", "spending") or \
            (_has(t, "paid") and amount_fb is not None and not _person(t, shop_id)):
        if amount_fb is not None and not is_query:
            m = re.search(r"\b(?:on|for)\s+(.+?)\s*$", t_noamt_fb)
            desc = m.group(1) if m else "Voice entry"
            cat = _guess_category(desc)
            db.add_expense(shop_id, cat, amount_fb, desc.capitalize())
            return _res(True, "expense", f"Recorded expense of {inr(amount_fb)} ({cat}: {desc}).")
        start = month_start if _has(t, "month") else today
        total = db.expense_total(shop_id, start, today)
        label = "This month's" if start == month_start else "Today's"
        cats = db.expense_by_category(shop_id, start, today)
        extra = "\n" + "\n".join(f"• {c['Category']}: {inr(c['Amount'])}" for c in cats[:4]) if cats else ""
        return _res(True, "expenses_today", f"{label} expenses: {inr(total)}.{extra}")

    # 8) add stock -------------------------------------------------------------
    if _has(t, "add", "added", "restock", "restocked", "received", "refill") and (_has(t, "stock", "inventory") or prod):
        qty = extract_qty(t_noamt)
        if not prod:
            return _res(False, "add_stock", "I couldn't find that product in your inventory. Add it first on the Inventory page, then try again.")
        if not qty:
            return _res(False, "add_stock", f"How many {prod['name']} should I add? Say e.g. “Add 20 packets of {prod['name'].lower()} to stock”.")
        new = db.adjust_stock(shop_id, prod["id"], qty)
        return _res(True, "add_stock", f"Added {fq(qty)} {prod['unit']} to {prod['name']}. New stock: {fq(new)} {prod['unit']}.")

    # 9) stock level question ---------------------------------------------------
    if prod and _has(t, "left", "remaining", "stock", "many", "much", "available", "have"):
        p = prod
        warn = " ⚠️ This is low — consider restocking." if p["stock"] <= p["min_stock"] else ""
        return _res(True, "stock_level", f"{p['name']}: {fq(p['stock'])} {p['unit']} left (minimum level {fq(p['min_stock'])}).{warn}")

    # 10) net balance -------------------------------------------------------------
    if _has(t, "profit", "net", "balance", "earned", "earning"):
        s, _n = db.sales_summary(shop_id, today, today)
        e = db.expense_total(shop_id, today, today)
        return _res(True, "net_balance", f"Today: sales {inr(s)} − expenses {inr(e)} = net {inr(s - e)}.")

    status, _ = get_cloud_ai_status()
    key_note = " (Note: Cloud AI key not set; running on built-in offline NLP engine)." if status == "not_set" else ""
    return _res(False, "unknown", HELP_SHOP + key_note)


# =========================================================================== CUSTOMER
def run_customer(raw, session_id, shop_id):
    t = normalize(raw)
    if not t:
        return _res(False, "empty", "I didn't catch anything. Please speak or type what you need.")
    prod = db.find_product_in_text(shop_id, t)

    def avail_text(p):
        if p["stock"] <= 0:
            return f"Sorry, {p['name']} is out of stock right now."
        low = " (only a few left)" if p["stock"] <= p["min_stock"] else ""
        return f"Yes, {p['name']} is available — {inr(p['price'])} per {p['unit']}, {fq(p['stock'])} {p['unit']} in stock{low}."

    shop = db.get_shop(shop_id)

    # where is a product in the shop ---------------------------------------------
    if _has(t, "where", "aisle", "shelf", "location") and prod and not _has(t, "address"):
        loc = prod.get("location") or ""
        return _res(True, "product_location", f"{prod['name']} is at: {loc}." if loc else
                    f"I don't have a shelf location for {prod['name']}. Please ask at the counter.")

    # shop information (hours, address, contact) -----------------------------------
    if not prod and _has(t, "hours", "timing", "timings", "open", "opening", "close", "closing", "address", "contact",
                         "phone", "where"):
        state = "open now" if db.is_open_now(shop) else "closed right now"
        return _res(True, "shop_info", f"{shop['name']} ({shop['shop_type']}) — {shop['address']}. "
                                       f"Open {db.hours_text(shop)} ({state}). Contact: {shop['contact']}.")

    # remove -------------------------------------------------------------------
    if _has(t, "remove", "delete", "cancel") and prod:
        before = {r["product_id"] for r in db.sl_get(shop_id, session_id)}
        if prod["id"] not in before:
            return _res(False, "list_remove", f"{prod['name']} isn't on your shopping list.")
        db.sl_remove(shop_id, session_id, prod["id"])
        return _res(True, "list_remove", f"Removed {prod['name']} from your list.")

    # shopping total ---------------------------------------------------------------
    if (_has(t, "shopping", "list", "cart", "total", "bill")) and _has(t, "cost", "total", "how much", "estimate", "price", "bill") \
            and not _has(t, "add"):
        rows = db.sl_get(shop_id, session_id)
        if not rows:
            return _res(False, "list_total", "Your shopping list is empty. Try “I need one litre of milk”.")
        return _res(True, "list_total", f"Your estimated shopping total is {inr(db.sl_total(shop_id, session_id))} "
                                        f"for {len(rows)} item(s). This is only an estimate — no order has been placed.")

    # show list -------------------------------------------------------------------------
    if _has(t, "show", "what", "read", "view", "display") and _has(t, "list", "cart", "shopping"):
        rows = db.sl_get(shop_id, session_id)
        if not rows:
            return _res(True, "list_show", "Your shopping list is empty.")
        lines = [f"• {fq(r['qty'])} {r['unit']} {r['name']} — {inr(r['line_total'])}" for r in rows]
        return _res(True, "list_show", "Your list:\n" + "\n".join(lines) + f"\nEstimated total: {inr(db.sl_total(shop_id, session_id))}")

    # change quantity ----------------------------------------------------------------------
    if _has(t, "change", "make", "set", "update") and prod and extract_qty(t):
        qty = extract_qty(t)
        db.sl_set(shop_id, session_id, prod["id"], qty)
        return _res(True, "list_update", f"Updated {prod['name']} to {fq(qty)} {prod['unit']}." if qty > 0
                    else f"Removed {prod['name']} from your list.")

    # add to list (supports "X and Y") ---------------------------------------------------------
    if _has(t, "add", "need", "want", "buy", "get", "put") and prod:
        added, notes = [], []
        for seg in re.split(r"\band\b", t):
            p = db.find_product_in_text(shop_id, seg)
            if not p:
                continue
            q = extract_qty(seg) or 1.0
            if p["stock"] <= 0:
                notes.append(f"{p['name']} is out of stock, so I didn't add it.")
                continue
            db.sl_add(shop_id, session_id, p["id"], q)
            added.append(f"{fq(q)} {p['unit']} {p['name']}")
            if q > p["stock"]:
                notes.append(f"Only {fq(p['stock'])} {p['unit']} of {p['name']} in stock.")
        if not added:
            return _res(False, "list_add", " ".join(notes) or "I couldn't find that item in this shop.")
        parts = ["Added to your list: " + ", ".join(added) + "."] + notes
        parts.append(f"Estimated total now {inr(db.sl_total(shop_id, session_id))}.")
        return _res(True, "list_add", " ".join(parts))

    # availability / price / info ---------------------------------------------------------------------
    if prod:
        if _has(t, "price", "cost", "how much", "rate"):
            return _res(True, "price", f"{prod['name']} costs {inr(prod['price'])} per {prod['unit']}.")
        if _has(t, "have", "available", "stock", "left", "many"):
            return _res(True, "availability", avail_text(prod))
        return _res(True, "product_info", f"{prod['name']}: {inr(prod['price'])} per {prod['unit']}. " +
                    ("In stock." if prod["stock"] > 0 else "Currently out of stock."))

    # key check in customer mode -------------------------------------------------
    if _has(t, "api key", "secret key", "key set", "openai key", "gemini key") or (_has(t, "key") and _has(t, "set", "status", "check")):
        status, msg = get_cloud_ai_status()
        if status == "not_set":
            return _res(True, "key_status", "Key not set: Dukaan-Mitra starts and runs fully offline with its built-in NLP engine without any secret keys.")
        return _res(True, "key_status", f"Cloud AI key status: {msg}.")

    if _has(t, "have", "price", "cost", "available", "need", "want", "add", "buy"):
        return _res(False, "not_found", "Sorry, I couldn't find that item in this shop's inventory. Check the Browse Products tab.")

    status, _ = get_cloud_ai_status()
    key_note = " (Note: Cloud AI key not set; running on built-in offline NLP engine)." if status == "not_set" else ""
    return _res(False, "unknown", "I didn't understand. Try: “Do you have sugar?”, “Add two packets of biscuits to my list”, "
                                  "“How much will my shopping cost?” or “Remove rice from my list”." + key_note)
