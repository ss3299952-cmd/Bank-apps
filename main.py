import base64
import datetime
import html
import io
import json
import math
import os
import random
import string
import struct
import wave

import streamlit as st

DB_FILE = "data.json"
CURRENCY = ""  # set to "₹", "$" etc. to show it before every amount


# ----------------------------------------------------------------------
# Backend logic (unchanged)
# ----------------------------------------------------------------------
class Bank:
    database = DB_FILE

    @classmethod
    def load(cls):
        """Read all accounts from the JSON file (empty list if missing/corrupt)."""
        if not os.path.exists(cls.database):
            return []
        try:
            with open(cls.database, "r") as fs:
                return json.load(fs)
        except (json.JSONDecodeError, OSError):
            return []

    @classmethod
    def save(cls, data):
        with open(cls.database, "w") as fs:
            json.dump(data, fs, indent=4)

    @staticmethod
    def generate_account_no(existing):
        """3 digits + 2 letters + 2 special chars, shuffled. Guaranteed unique."""
        while True:
            digits = random.choices(string.digits, k=3)
            alpha = random.choices(string.ascii_letters, k=2)
            special = random.choices("@#$%^&*()", k=2)
            acc = digits + alpha + special
            random.shuffle(acc)
            acc = "".join(acc)
            if all(u["account no."] != acc for u in existing):
                return acc

    @classmethod
    def find_user(cls, data, account_no, pin):
        """Return the matching account dict or None."""
        for u in data:
            if u["account no."] == account_no.strip() and str(u["Pin"]) == str(pin).strip():
                return u
        return None

    # ---------------- operations ----------------
    @classmethod
    def create_account(cls, name, age, contact, email, pin):
        if not name.strip():
            return False, "Name is required."
        if age < 18:
            return False, "You must be at least 18 years old."
        if not (contact.isdigit() and len(contact) == 10):
            return False, "Contact number must be exactly 10 digits."
        if "@" not in email or "." not in email:
            return False, "Enter a valid email address."
        if not (pin.isdigit() and len(pin) == 4):
            return False, "PIN must be exactly 4 digits."

        data = cls.load()
        info = {
            "name": name.strip(),
            "age": int(age),
            "contact": contact,
            "email": email.strip(),
            "Pin": pin,
            "account no.": cls.generate_account_no(data),
            "Balance": 0,
            "type": "Savings",
            "history": [],
        }
        data.append(info)
        cls.save(data)
        return True, info

    @staticmethod
    def _check_common(contact, email, pin):
        if not (contact.isdigit() and len(contact) == 10):
            return "Contact number must be exactly 10 digits."
        if "@" not in email or "." not in email:
            return "Enter a valid email address."
        if not (pin.isdigit() and len(pin) == 4):
            return "PIN must be exactly 4 digits."
        return None

    @classmethod
    def _open(cls, info):
        data = cls.load()
        info["account no."] = cls.generate_account_no(data)
        info["Balance"] = 0
        info["history"] = []
        data.append(info)
        cls.save(data)
        return True, info

    @classmethod
    def create_minor(cls, name, age, guardian, guardian_age, contact, email, pin):
        if not name.strip() or not guardian.strip():
            return False, "Minor's name and guardian's name are required."
        if not 0 < age < 18:
            return False, "A minor account is for ages 1 to 17."
        if guardian_age < 18:
            return False, "The guardian must be at least 18 years old."
        err = cls._check_common(contact, email, pin)
        if err:
            return False, err
        return cls._open({
            "type": "Minor", "name": name.strip(), "age": int(age),
            "guardian": guardian.strip(), "guardian_age": int(guardian_age),
            "contact": contact, "email": email.strip(), "Pin": pin,
        })

    @classmethod
    def create_joint(cls, name, age, name2, age2, contact, email, pin):
        if not name.strip() or not name2.strip():
            return False, "Both holders' names are required."
        if age < 18 or age2 < 18:
            return False, "Both holders must be at least 18 years old."
        err = cls._check_common(contact, email, pin)
        if err:
            return False, err
        return cls._open({
            "type": "Joint", "name": name.strip(), "age": int(age),
            "name2": name2.strip(), "age2": int(age2),
            "contact": contact, "email": email.strip(), "Pin": pin,
        })

    @staticmethod
    def _log(user, kind, amount):
        user.setdefault("history", []).append({
            "time": datetime.datetime.now().strftime("%d %b %Y, %H:%M"),
            "type": kind, "amount": amount, "balance": user["Balance"],
        })

    @classmethod
    def deposit(cls, account_no, pin, amount):
        data = cls.load()
        user = cls.find_user(data, account_no, pin)
        if not user:
            return False, "No such user found."
        if amount <= 0 or amount > 10000:
            return False, "Amount must be between 1 and 10,000."
        user["Balance"] += amount
        cls._log(user, "Deposit", amount)
        cls.save(data)
        return True, f"Deposited {amount}. New balance: {user['Balance']}"

    @classmethod
    def withdraw(cls, account_no, pin, amount):
        data = cls.load()
        user = cls.find_user(data, account_no, pin)
        if not user:
            return False, "No such user found."
        if amount <= 0:
            return False, "Amount must be greater than 0."
        if user["Balance"] < amount:
            return False, "Insufficient funds."
        user["Balance"] -= amount
        cls._log(user, "Withdrawal", amount)
        cls.save(data)
        return True, f"Withdrew {amount}. New balance: {user['Balance']}"

    @classmethod
    def details(cls, account_no, pin):
        return cls.find_user(cls.load(), account_no, pin)

    @classmethod
    def update_details(cls, account_no, pin, name, new_pin, age, email, contact):
        data = cls.load()
        user = cls.find_user(data, account_no, pin)
        if not user:
            return False, "No such user found."

        # Blank fields are left unchanged
        if name.strip():
            user["name"] = name.strip()
        if new_pin.strip():
            if not (new_pin.isdigit() and len(new_pin) == 4):
                return False, "New PIN must be exactly 4 digits."
            user["Pin"] = new_pin.strip()
        if age.strip():
            if not age.isdigit() or int(age) < 18:
                return False, "Age must be a number, 18 or above."
            user["age"] = int(age)
        if email.strip():
            if "@" not in email or "." not in email:
                return False, "Enter a valid email address."
            user["email"] = email.strip()
        if contact.strip():
            if not (contact.isdigit() and len(contact) == 10):
                return False, "Contact number must be exactly 10 digits."
            user["contact"] = contact.strip()

        cls.save(data)
        return True, "Details updated successfully."

    @classmethod
    def delete_account(cls, account_no, pin):
        data = cls.load()
        user = cls.find_user(data, account_no, pin)
        if not user:
            return False, "No such user found."
        data.remove(user)
        cls.save(data)
        return True, "Account deleted successfully."


# ----------------------------------------------------------------------
# Look & feel
# ----------------------------------------------------------------------
st.set_page_config(page_title="Bank App", page_icon="🏦", layout="centered")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --bg: #F3F5F9; --card: #FFFFFF; --ink: #0F1B33; --text: #1E293B; --muted: #475569;
  --line: #E2E8F0; --brand: #2563EB; --brand-dark: #1D4ED8; --navy: #0B1F3A;
  --ok: #059669; --danger: #DC2626;
}

.stApp {
  color: var(--text); color-scheme: light; background-color: #E4ECFF; background-attachment: fixed;
  background-image:
    radial-gradient(900px 520px at 6% -6%, rgba(99,102,241,.24), transparent 60%),
    radial-gradient(820px 520px at 100% 0%, rgba(14,165,233,.22), transparent 55%),
    linear-gradient(180deg, #E9F0FF 0%, #DAE5FB 100%);
}
.stApp, .stApp p, .stApp label, .stApp input, .stApp button, .stApp li, .stApp td, .stApp th {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp header[data-testid="stHeader"] { background: transparent; }
.stApp footer { visibility: hidden; }
.stApp .block-container { max-width: 780px; padding-top: 2rem; }

/* header banner */
.stApp .hero {
  background: linear-gradient(120deg, var(--navy) 0%, #1E40AF 100%); border-radius: 16px;
  padding: 22px 26px; margin-bottom: 24px; display: flex; align-items: center; gap: 18px;
  box-shadow: 0 6px 20px rgba(15,27,51,.18);
}
.stApp .hero .big { font-size: 2.2rem; line-height: 1; background: rgba(255,255,255,.12); border-radius: 14px; padding: 10px 12px; }
.stApp .hero h1 { font-weight: 700; font-size: 1.7rem; line-height: 1.2; margin: 0; padding: 0; color: #fff; letter-spacing: -.01em; }
.stApp .hero p { margin: 4px 0 0; color: #E2E8F0; font-size: .95rem; }

/* page header */
.stApp .page-head { display: flex; align-items: center; gap: 14px; margin: 4px 0 18px; }
.stApp .page-head .emo { font-size: 1.6rem; line-height: 1; border-radius: 12px; padding: 12px; }
.stApp .page-head h2 { font-weight: 700; font-size: 1.4rem; margin: 0; padding: 0; color: var(--ink); }
.stApp .page-head p { margin: 0; color: #334155; font-size: .92rem; }

/* forms + inputs (explicit light colours so typed text is always readable) */
.stApp [data-testid="stForm"] {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 22px;
  box-shadow: 0 1px 3px rgba(15,27,51,.06);
}
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stCheckbox"] p,
.stApp [data-testid="stCaptionContainer"] { color: var(--text); font-weight: 600; font-size: .9rem; }
.stApp div[data-baseweb="input"], .stApp div[data-baseweb="base-input"], .stApp div[data-baseweb="textarea"] {
  background: #fff !important; border-radius: 10px;
}
.stApp div[data-baseweb="input"] { border: 1px solid #CBD5E1 !important; }
.stApp div[data-baseweb="input"]:focus-within { border-color: var(--brand) !important; box-shadow: 0 0 0 3px rgba(37,99,235,.15); }
.stApp input, .stApp textarea {
  background: #fff !important; color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; caret-color: var(--brand);
}
.stApp input::placeholder { color: #64748B !important; -webkit-text-fill-color: #64748B !important; }
.stApp [data-testid="stNumberInputContainer"] button, .stApp [data-testid="stTextInputRootElement"] button {
  background: #F1F5F9 !important; color: var(--ink) !important;
}
.stApp [data-testid="stNumberInputContainer"] button svg, .stApp [data-testid="stTextInputRootElement"] button svg { fill: currentColor; color: var(--ink); }
.stApp [data-testid="InputInstructions"] { color: var(--muted) !important; }

/* buttons */
.stApp [data-testid="stFormSubmitButton"] button {
  background: var(--brand); color: #fff; border: 0; border-radius: 10px; padding: .6rem 1.4rem;
  box-shadow: 0 1px 2px rgba(15,27,51,.2); transition: background .15s;
}
.stApp [data-testid="stFormSubmitButton"] button:hover { background: var(--brand-dark); color: #fff; }
.stApp [data-testid="stFormSubmitButton"] button p { color: #fff; font-weight: 600; }
.stApp button[kind="primaryFormSubmit"], .stApp button[data-testid="stBaseButton-primaryFormSubmit"] { background: var(--danger); }
.stApp button[kind="primaryFormSubmit"]:hover, .stApp button[data-testid="stBaseButton-primaryFormSubmit"]:hover { background: #B91C1C; }

/* alerts, tabs, tables */
.stApp [data-testid="stAlert"] { border-radius: 12px; border: 1px solid var(--line); }
.stApp [data-testid="stAlert"] p { color: var(--ink); }
.stApp [data-baseweb="tab-list"] { gap: 6px; }
.stApp [data-baseweb="tab"] p { color: var(--muted); font-weight: 600; }
.stApp [data-baseweb="tab"][aria-selected="true"] p { color: var(--brand); }
.stApp [data-baseweb="tab-highlight"] { background-color: var(--brand); }
.stApp table, .stApp table td, .stApp table th { color: var(--ink) !important; border-color: var(--line) !important; }

/* sidebar */
.stApp [data-testid="stSidebar"] { background: var(--navy); }
.stApp [data-testid="stSidebar"] * { color: #E2E8F0; }
.stApp [data-testid="stSidebar"] .side-brand { font-weight: 800; font-size: 1.3rem; color: #fff; margin-bottom: 14px; letter-spacing: -.01em; }
.stApp [data-testid="stSidebar"] [role="radiogroup"] { gap: 4px; }
.stApp [data-testid="stSidebar"] [data-baseweb="radio"] { background: transparent; border-radius: 10px; padding: 9px 12px; margin: 0; width: 100%; }
.stApp [data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child { display: none; }
.stApp [data-testid="stSidebar"] [data-baseweb="radio"]:hover { background: rgba(255,255,255,.08); }
.stApp [data-testid="stSidebar"] [data-baseweb="radio"]:has(input:checked) { background: var(--brand); }
.stApp [data-testid="stSidebar"] [data-baseweb="radio"]:has(input:checked) * { color: #fff; font-weight: 600; }
.stApp [data-testid="stSidebar"] .side-tip { background: rgba(255,255,255,.07); border-radius: 10px; padding: 12px 14px; margin-top: 20px; font-size: .88rem; color: #CBD5E1; }

/* bank card, balance, info rows */
.stApp .bank-card {
  background: linear-gradient(135deg, #0B1F3A 0%, #1D4ED8 100%); color: #fff; border-radius: 18px;
  padding: 22px 26px; box-shadow: 0 10px 24px rgba(29,78,216,.25); margin: 4px 0 20px;
}
.stApp .bank-card .chip { font-size: 1.8rem; line-height: 1; }
.stApp .bank-card .num { font-weight: 700; font-size: 1.55rem; letter-spacing: .1em; margin: 14px 0 10px; word-break: break-all; }
.stApp .bank-card .row { display: flex; justify-content: space-between; align-items: flex-end; }
.stApp .bank-card .lbl { font-size: .78rem; opacity: .8; }
.stApp .balance {
  background: var(--card); border: 1px solid var(--line); border-left: 4px solid var(--ok); border-radius: 14px;
  padding: 16px 22px; margin-bottom: 18px; color: var(--muted); font-weight: 600;
}
.stApp .balance .amt { font-weight: 800; font-size: 2.3rem; color: var(--ink); line-height: 1.15; letter-spacing: -.02em; }
.stApp .info {
  display: flex; align-items: center; gap: 14px; background: var(--card); color: var(--ink);
  border: 1px solid var(--line); border-radius: 12px; padding: 10px 16px; margin-bottom: 8px;
}
.stApp .info .emo { font-size: 1.3rem; }
.stApp .info .k { font-size: .8rem; color: var(--muted); }
.stApp .info .v { font-weight: 600; word-break: break-all; }
.stApp .sec { font-weight: 700; font-size: 1.1rem; color: var(--ink); margin: 22px 0 8px; }
.stApp .foot { text-align: center; margin-top: 32px; color: var(--muted); font-size: .85rem; }


/* readability overrides: solid colours everywhere, independent of the browser's dark/light mode */
.stApp [data-testid="stHeader"], .stApp [data-testid="stHeader"] * { color: var(--ink) !important; }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] * { color: #334155 !important; opacity: 1 !important; }
.stApp [data-testid="stCheckbox"] label, .stApp [data-testid="stCheckbox"] label * { color: var(--ink) !important; }
.stApp [data-testid="stAlert"] { --alert-bg: #EAF2FF; --alert-line: #BFD3F7; }
.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) { --alert-bg: #E3F8EC; --alert-line: #8FD6AE; }
.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) { --alert-bg: #FFF4D6; --alert-line: #EBC96B; }
.stApp [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) { --alert-bg: #FDE8E8; --alert-line: #F0A3A3; }
.stApp [data-testid="stAlert"], .stApp [data-testid="stAlert"] > div, .stApp [data-testid="stAlertContainer"] { background: var(--alert-bg) !important; }
.stApp [data-testid="stAlert"] { border: 1px solid var(--alert-line) !important; border-radius: 12px; }
.stApp [data-testid="stAlert"], .stApp [data-testid="stAlert"] * { color: var(--ink) !important; opacity: 1 !important; }
.stApp [data-testid="stCode"], .stApp [data-testid="stCode"] pre, .stApp [data-testid="stCode"] code { background: #0F1B33 !important; border-radius: 10px; }
.stApp [data-testid="stCode"] * { color: #E6EDF7 !important; }
.stApp [data-testid="stToast"] { background: #0F1B33 !important; }
.stApp [data-testid="stToast"] * { color: #fff !important; }
.stApp [data-baseweb="tab-border"] { background-color: #B8C7E3 !important; }
.stApp table td { background: #fff !important; }
.stApp table th { background: #EEF3FF !important; }
.stApp .bank-card .lbl { opacity: 1; color: #DCE6FF; font-weight: 600; }

/* sound player stays invisible but still plays (delete this rule to show the player) */
.stApp [data-testid="stAudio"] { position: absolute; width: 1px; height: 1px; opacity: 0; overflow: hidden; pointer-events: none; }
"""
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ----------------------------------------------------------------------
# UI helpers
# ----------------------------------------------------------------------
def esc(x):
    return html.escape(str(x))


def money(x):
    return f"{CURRENCY}{x:,}"


def render(markup):
    """Collapse whitespace so Streamlit's markdown never treats the HTML as a code block."""
    st.markdown(" ".join(markup.split()), unsafe_allow_html=True)


def hero():
    render(
        """<div class="hero"><div class="big">🏦</div>
        <div><h1>Bank Management System</h1>
        <p>Open accounts, move money and track every transaction in one place.</p></div></div>"""
    )


def page_head(emoji, title, subtitle, color):
    render(
        f"""<div class="page-head"><div class="emo" style="background:{color}">{emoji}</div>
        <div><h2>{title}</h2><p>{subtitle}</p></div></div>"""
    )


TYPES = {"Savings": "🧑", "Minor": "🧒", "Joint": "👫"}


def holder_names(user):
    return f'{user["name"]} & {user["name2"]}' if user.get("type") == "Joint" else user["name"]


def bank_card(name, acc, kind="Savings"):
    return (
        f'<div class="bank-card"><div class="row"><div class="chip">💳</div>'
        f'<div class="lbl">{TYPES.get(kind, "🧑")} {esc(kind)} account</div></div>'
        f'<div class="num">{esc(acc)}</div>'
        f'<div class="row"><div><div class="lbl">Card holder</div><b>{esc(name)}</b></div>'
        f'<div style="font-size:2rem">🏦</div></div></div>'
    )


def info_row(emoji, label, value):
    return (
        f'<div class="info"><div class="emo">{emoji}</div>'
        f'<div><div class="k">{esc(label)}</div><div class="v">{esc(value)}</div></div></div>'
    )


def credentials(key):
    """Account number + PIN inputs reused on most pages."""
    c1, c2 = st.columns(2)
    acc = c1.text_input("🔢 Account No.", key=f"acc_{key}", placeholder="e.g. 4a#9b@2")
    pin = c2.text_input("🔑 4-digit PIN", type="password", max_chars=4, key=f"pin_{key}", placeholder="••••")
    return acc, pin


def show_result(ok, msg, icon):
    if ok:
        st.success(msg, icon=icon)
    else:
        st.error(msg, icon="🚫")


# ----------------------------------------------------------------------
# Sound effects (generated in code, so no audio files are needed)
# ----------------------------------------------------------------------
RATE = 22050


def _tone(buf, start, dur, f0, f1=None, vol=0.5, decay=8.0):
    """Add a sine tone (optionally sweeping f0 -> f1) with an exponential fade-out."""
    f1 = f0 if f1 is None else f1
    n, first, phase = int(dur * RATE), int(start * RATE), 0.0
    for i in range(n):
        phase += 2 * math.pi * (f0 + (f1 - f0) * i / n) / RATE
        if first + i < len(buf):
            buf[first + i] += vol * math.exp(-decay * i / RATE) * math.sin(phase)


def _noise(buf, start, dur, vol=0.4, decay=45.0):
    """Add a short, softened noise burst (the mechanical 'cha' click)."""
    first, y = int(start * RATE), 0.0
    for i in range(int(dur * RATE)):
        y += 0.3 * (random.uniform(-1, 1) - y)
        if first + i < len(buf):
            buf[first + i] += vol * math.exp(-decay * i / RATE) * y


@st.cache_data(show_spinner=False)
def _sound_samples(kind):
    buf = [0.0] * int(RATE * 0.9)
    if kind == "deposit":  # pop! + two bright coin dings
        _tone(buf, 0.00, 0.12, 250, 950, vol=0.7, decay=28)
        for start, f in ((0.10, 1568), (0.20, 2093)):
            _tone(buf, start, 0.5, f, vol=0.35, decay=7)
            _tone(buf, start, 0.5, f * 1.5, vol=0.18, decay=9)
    else:  # cash register: cha-CHING + falling coins
        _noise(buf, 0.00, 0.07, vol=0.8)
        _noise(buf, 0.07, 0.07, vol=0.6)
        for f, vol in ((2637, 0.35), (3951, 0.2), (5274, 0.1)):
            _tone(buf, 0.15, 0.7, f, vol=vol, decay=5)
        for start, f in ((0.50, 3136), (0.57, 2794), (0.64, 2349)):
            _tone(buf, start, 0.25, f, vol=0.2, decay=14)
    return buf


def _wav_bytes(samples):
    """16-bit mono WAV. A tiny random dither makes every play unique so the browser replays it."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(
            b"".join(
                struct.pack("<h", int(max(-1.0, min(1.0, s + random.uniform(-0.002, 0.002))) * 32767))
                for s in samples
            )
        )
    return buf.getvalue()


def play_sound(kind):
    """Play 'deposit' (pop) or 'withdraw' (cash-out) once, unless sound is switched off."""
    if not st.session_state.get("sound_on", True):
        return
    wav = _wav_bytes(_sound_samples(kind))
    try:
        st.audio(wav, format="audio/wav", autoplay=True)
    except TypeError:  # older Streamlit without autoplay support
        b64 = base64.b64encode(wav).decode()
        st.markdown(f'<audio autoplay src="data:audio/wav;base64,{b64}"></audio>', unsafe_allow_html=True)


# ----------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------
def contact_fields(p):
    contact = st.text_input("📱 Contact No. (10 digits)", max_chars=10, key=f"{p}_contact")
    email = st.text_input("📧 Email ID", key=f"{p}_email")
    pin = st.text_input("🔐 Set 4-digit PIN", type="password", max_chars=4, key=f"{p}_pin")
    return contact, email, pin


def show_new_account(ok, result):
    if not ok:
        st.error(result, icon="🚫")
        return
    st.success("Account created successfully.", icon="🎉")
    render(bank_card(holder_names(result), result["account no."], result["type"]))
    st.warning("Save your account number — you need it to log in.", icon="📌")
    st.caption("📋 Tap the copy icon to grab your account number")
    st.code(result["account no."], language=None)


def page_create():
    page_head("🆕", "Open an account", "Pick the account that fits you. It takes under a minute.", "#DBEAFE")
    solo, minor, joint = st.tabs(["🧑 Savings", "🧒 Minor", "👫 Joint"])

    with solo:
        with st.form("create_form"):
            name = st.text_input("🧑 Name", placeholder="Your full name", key="s_name")
            age = st.number_input("🎂 Age", min_value=0, max_value=120, value=18, step=1, key="s_age")
            contact, email, pin = contact_fields("s")
            submitted = st.form_submit_button("🚀 Create account")
        if submitted:
            show_new_account(*Bank.create_account(name, int(age), contact, email, pin))

    with minor:
        st.info("For children under 18. A parent or guardian (18+) looks after it.", icon="🧒")
        with st.form("minor_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("🧒 Minor's name", key="m_name")
            age = c2.number_input("🎂 Minor's age", min_value=0, max_value=17, value=10, step=1, key="m_age")
            guardian = c1.text_input("🧑 Guardian's name", key="m_guardian")
            g_age = c2.number_input("🎂 Guardian's age", min_value=0, max_value=120, value=30, step=1, key="m_gage")
            contact, email, pin = contact_fields("m")
            submitted = st.form_submit_button("🚀 Open minor account")
        if submitted:
            show_new_account(*Bank.create_minor(name, int(age), guardian, int(g_age), contact, email, pin))

    with joint:
        st.info("Share one account with a partner, family member or friend. Both must be 18+.", icon="👫")
        with st.form("joint_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("🧑 First holder's name", key="j_name")
            age = c2.number_input("🎂 First holder's age", min_value=0, max_value=120, value=25, step=1, key="j_age")
            name2 = c1.text_input("🧑 Second holder's name", key="j_name2")
            age2 = c2.number_input("🎂 Second holder's age", min_value=0, max_value=120, value=25, step=1, key="j_age2")
            contact, email, pin = contact_fields("j")
            submitted = st.form_submit_button("🚀 Open joint account")
        if submitted:
            show_new_account(*Bank.create_joint(name, int(age), name2, int(age2), contact, email, pin))


def page_deposit():
    page_head("💰", "Deposit money", "Add up to 10,000 in a single deposit.", "#D1FAE5")
    with st.form("deposit_form"):
        acc, pin = credentials("dep")
        amount = st.number_input("💵 Amount (max 10,000)", min_value=0, step=100)
        submitted = st.form_submit_button("💰 Deposit")
    if submitted:
        ok, msg = Bank.deposit(acc, pin, int(amount))
        show_result(ok, msg, "✅")
        if ok:
            st.toast("Deposit successful.", icon="💰")
            play_sound("deposit")


def page_withdraw():
    page_head("💸", "Withdraw money", "Take out what you need, up to your balance.", "#FEF3C7")
    with st.form("withdraw_form"):
        acc, pin = credentials("wd")
        amount = st.number_input("💵 Amount", min_value=0, step=100)
        submitted = st.form_submit_button("💸 Withdraw")
    if submitted:
        ok, msg = Bank.withdraw(acc, pin, int(amount))
        show_result(ok, msg, "✅")
        if ok:
            st.toast("Withdrawal successful.", icon="💸")
            play_sound("withdraw")


def page_details():
    page_head("🔍", "Account details", "Enter your account number and PIN to see everything.", "#E0F2FE")
    with st.form("show_form"):
        acc, pin = credentials("show")
        submitted = st.form_submit_button("🔍 Show details")
    if submitted:
        user = Bank.details(acc, pin)
        if not user:
            st.error("No such user found.", icon="🚫")
            return
        kind = user.get("type", "Savings")
        render(
            f'<div class="balance"><div>💰 Current balance</div>'
            f'<div class="amt">{esc(money(user["Balance"]))}</div></div>'
        )
        render(bank_card(holder_names(user), user["account no."], kind))
        rows = [("🏷️", "Account type", f"{TYPES.get(kind, '🧑')} {kind}")]
        if kind == "Minor":
            rows += [
                ("🎂", "Minor's age", user["age"]),
                ("🧑", "Guardian", f'{user["guardian"]} ({user["guardian_age"]})'),
            ]
        elif kind == "Joint":
            rows.append(("🎂", "Ages", f'{user["age"]} & {user["age2"]}'))
        else:
            rows.append(("🎂", "Age", user["age"]))
        rows += [("📱", "Contact", user["contact"]), ("📧", "Email", user["email"])]
        render("".join(info_row(*r) for r in rows))

        render('<div class="sec">🧾 Recent transactions</div>')
        history = user.get("history", [])
        if history:
            st.table([
                {
                    "When": h["time"],
                    "Type": ("💰 " if h["type"] == "Deposit" else "💸 ") + h["type"],
                    "Amount": money(h["amount"]),
                    "Balance": money(h["balance"]),
                }
                for h in reversed(history[-10:])
            ])
        else:
            st.caption("No transactions yet. Make a deposit! 💰")


def page_update():
    page_head("✏️", "Update details", "Change your info. Blank fields stay as they are.", "#EDE9FE")
    st.info("Account number and balance can't be changed.", icon="ℹ️")
    with st.form("update_form"):
        acc, pin = credentials("upd")
        name = st.text_input("🧑 New name")
        new_pin = st.text_input("🔐 New PIN", type="password", max_chars=4)
        age = st.text_input("🎂 New age")
        email = st.text_input("📧 New email")
        contact = st.text_input("📱 New contact no.", max_chars=10)
        submitted = st.form_submit_button("✨ Save changes")
    if submitted:
        ok, msg = Bank.update_details(acc, pin, name, new_pin, age, email, contact)
        show_result(ok, msg, "✅")


def page_delete():
    page_head("🗑️", "Delete account", "This is permanent. Your account and balance will be removed.", "#FEE2E2")
    with st.form("delete_form"):
        acc, pin = credentials("del")
        confirm = st.checkbox("😢 I really want to delete my account")
        submitted = st.form_submit_button("🗑️ Delete account", type="primary")
    if submitted:
        if not confirm:
            st.warning("Tick the confirmation box first.", icon="☝️")
        else:
            ok, msg = Bank.delete_account(acc, pin)
            show_result(ok, msg, "✅")


PAGES = {
    "🆕 Create Account": page_create,
    "💰 Deposit Money": page_deposit,
    "💸 Withdraw Money": page_withdraw,
    "🔍 Show Details": page_details,
    "✏️ Update Details": page_update,
    "🗑️ Delete Account": page_delete,
}

with st.sidebar:
    render('<div class="side-brand">🏦 Bank App</div>')
    choice = st.radio("Menu", list(PAGES), label_visibility="collapsed")
    st.toggle("🔊 Sound effects", value=True, key="sound_on")
    render('<div class="side-tip">🔒 <b>Keep your PIN private</b><br>Never share it with anyone.</div>')

hero()
PAGES[choice]()
render('<div class="foot">Bank Management System · Built with Streamlit</div>')
