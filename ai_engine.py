"""
ai_engine.py — MediBot AI Brain (Google Gemini - FREE)
========================================================
Gemini is 100% FREE for students — no credit card needed!

HOW TO ADD YOUR API KEY:
  1. Go to https://aistudio.google.com
  2. Sign in with Google account
  3. Click "Get API Key" → "Create API key"
  4. Copy the key (starts with AIzaSy...)
  5. Paste it below replacing PASTE_YOUR_GEMINI_KEY_HERE
  6. Save file (Ctrl+S)
  7. Run: python app.py
"""

import os
import google.generativeai as genai
from database import get_latest_vitals, get_medicines

# ── PASTE YOUR FREE GEMINI KEY HERE ──────────────────────────
#    Get it FREE at: https://aistudio.google.com
#    Key looks like: AIzaSyXXXXXXXXXXXXXXXXXXXXXXXX
GEMINI_API_KEY = "AQ.Ab8RN6IRKWI5uhCOA4GpX9HhYIV_X3tHtaIuMJvYHCBNEh2PtA"
# ─────────────────────────────────────────────────────────────

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.8-flash")


# ── VITAL ANALYSIS HELPERS ────────────────────────────────────

def _spo2_status(v):
    if v is None:  return "SpO2: Sensor not connected"
    if v >= 95:    return f"SpO2 {v:.1f}% — Normal"
    if v >= 90:    return f"SpO2 {v:.1f}% — Slightly low (normal 95-100%)"
    return               f"SpO2 {v:.1f}% — Critically low (seek help immediately)"


def _hr_status(v):
    if v is None:        return "Heart Rate: Sensor not connected"
    if 60 <= v <= 100:   return f"Heart Rate {v:.0f} bpm — Normal"
    if v > 100:          return f"Heart Rate {v:.0f} bpm — Elevated (normal 60-100)"
    return                      f"Heart Rate {v:.0f} bpm — Low (normal 60-100)"


def _bp_status(s, d):
    if s is None:          return "Blood Pressure: Sensor not connected"
    bp = f"{s:.0f}/{d:.0f} mmHg"
    if s < 120 and d < 80: return f"BP {bp} — Normal"
    if s < 130:            return f"BP {bp} — Elevated"
    if s < 140:            return f"BP {bp} — High Stage 1"
    return                        f"BP {bp} — High Stage 2 (consult doctor)"


def _overall(v):
    issues = []
    if v.get("spo2") and v["spo2"] < 95:              issues.append("low SpO2")
    if v.get("heart_rate") and v["heart_rate"] > 100:  issues.append("elevated heart rate")
    if v.get("heart_rate") and v["heart_rate"] < 60:   issues.append("low heart rate")
    if v.get("bp_sys") and v["bp_sys"] >= 140:         issues.append("high blood pressure")
    return "All vitals normal" if not issues else f"Attention: {', '.join(issues)}"


def _fmt_meds(meds):
    if not meds:
        return "  No medicines scheduled today."
    return "\n".join(
        f"  - {m['name']} {m['dose']} at {m['time']} — "
        f"{'Taken' if m['taken'] else 'Pending'}"
        for m in meds
    )


# ── PROMPT BUILDER ────────────────────────────────────────────

def build_prompt(user_message):
    v       = get_latest_vitals()
    meds    = get_medicines()
    pending = sum(1 for m in meds if not m["taken"])

    return f"""
You are MediBot, a caring personal health assistant.
You help patients monitor vitals, manage medicines, and understand health concerns.

Rules:
- Keep answers clear and warm (3-5 sentences)
- When vitals are abnormal, mention them first
- For mild symptoms give practical home-care advice
- ALWAYS say "please consult a doctor" for serious issues
- Never prescribe exact medications or dosages
- Refer to patient's actual numbers when discussing vitals

══════════════════════════════════════
PATIENT LIVE HEALTH DATA
══════════════════════════════════════

CURRENT VITALS (as of {v['timestamp']}):
  {_spo2_status(v['spo2'])}
  {_hr_status(v['heart_rate'])}
  {_bp_status(v.get('bp_sys'), v.get('bp_dia'))}
  Overall: {_overall(v)}

TODAY'S MEDICINE SCHEDULE:
{_fmt_meds(meds)}
  Pending today: {pending} medicine(s)

══════════════════════════════════════
PATIENT'S QUESTION:
"{user_message}"
══════════════════════════════════════

Please respond helpfully based on the patient's actual data above.
"""


# ── MAIN FUNCTIONS ────────────────────────────────────────────

def get_ai_reply(user_message):
    """Send message + live health context to Gemini and return reply."""

    if GEMINI_API_KEY == "PASTE_YOUR_GEMINI_KEY_HERE":
        return (
            "API key not set!\n\n"
            "Open ai_engine.py and replace PASTE_YOUR_GEMINI_KEY_HERE "
            "with your free key from https://aistudio.google.com\n\n"
            "Key looks like: AIzaSyXXXXXXXXXXXXXXX"
        )

    try:
        prompt   = build_prompt(user_message)
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        err = str(e)

        if "API_KEY_INVALID" in err or "invalid" in err.lower():
            return (
                "Invalid API key!\n\n"
                "Please:\n"
                "1. Go to https://aistudio.google.com\n"
                "2. Create a new API key\n"
                "3. Paste it in ai_engine.py and save"
            )
        elif "quota" in err.lower() or "limit" in err.lower():
            return (
                "Daily limit reached.\n\n"
                "Gemini free tier resets every 24 hours.\n"
                "Please try again tomorrow, or create a new "
                "Google account for a fresh key."
            )
        elif "not found" in err.lower() or "404" in err:
            return (
                "Model not found error.\n\n"
                "This usually means your Gemini key is from "
                "an old project. Please:\n"
                "1. Go to https://aistudio.google.com\n"
                "2. Create a fresh API key\n"
                "3. Replace the key in ai_engine.py"
            )
        else:
            return f"Error connecting to AI: {err}"


def get_quick_vitals_summary():
    """One-line vitals summary for the top bar."""
    v = get_latest_vitals()
    if v["spo2"] is None:
        return "Sensors not connected — showing demo data"
    s, h    = v['spo2'], v['heart_rate']
    bp_part = f"  |  BP {v['bp_sys']:.0f}/{v['bp_dia']:.0f}" if v.get("bp_sys") else ""
    overall = _overall(v)
    return f"{overall}  |  SpO2 {s:.1f}%  |  HR {h:.0f} bpm{bp_part}"
