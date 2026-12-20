"""
app.py — MediBot Flask Server
================================
HOW TO RUN:
  1. pip install flask anthropic
  2. Add your API key in ai_engine.py
  3. python app.py
  4. Open: http://localhost:5000
"""

from flask import Flask, request, render_template, redirect, url_for, jsonify
from database import (
    create_database, get_medicines, get_latest_vitals,
    get_chat_history, get_vitals_history,
    add_medicine, mark_medicine_taken, delete_medicine,
    save_chat_message, add_sensor_reading, clear_chat_history
)
from ai_engine import get_ai_reply, get_quick_vitals_summary

app = Flask(__name__)
create_database()   # creates tables + seeds data on first run


# ── MAIN CHAT PAGE ────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def index():
    bot_reply = user_msg = error_msg = ""

    if request.method == "POST":
        user_msg = request.form.get("message", "").strip()
        if user_msg:
            save_chat_message("user", user_msg)
            bot_reply = get_ai_reply(user_msg)
            save_chat_message("assistant", bot_reply)
        else:
            error_msg = "Please type a message first."

    medicines    = get_medicines()
    vitals       = get_latest_vitals()
    chat_history = get_chat_history(limit=50)
    pending_meds = [m for m in medicines if not m["taken"]]

    return render_template(
        "index.html",
        user_msg       = user_msg,
        bot_reply      = bot_reply,
        error_msg      = error_msg,
        medicines      = medicines,
        pending_meds   = pending_meds,
        vitals         = vitals,
        vitals_summary = get_quick_vitals_summary(),
        chat_history   = chat_history,
    )


# ── MEDICINE ROUTES ───────────────────────────────────────────
@app.route("/add_medicine", methods=["POST"])
def add_med():
    name = request.form.get("med_name", "").strip()
    dose = request.form.get("med_dose", "").strip()
    time = request.form.get("med_time", "").strip()
    if name and time:
        add_medicine(name, dose or "—", time)
    return redirect(url_for("index"))


@app.route("/mark_taken/<int:mid>", methods=["POST"])
def taken(mid):
    mark_medicine_taken(mid)
    return redirect(url_for("index"))


@app.route("/delete_medicine/<int:mid>", methods=["POST"])
def del_med(mid):
    delete_medicine(mid)
    return redirect(url_for("index"))


# ── CHAT ROUTES ───────────────────────────────────────────────
@app.route("/clear_chat", methods=["POST"])
def clear_chat():
    clear_chat_history()
    return redirect(url_for("index"))


# ── ESP32 SENSOR ENDPOINT ─────────────────────────────────────
@app.route("/sensor", methods=["POST"])
def receive_sensor():
    """
    ESP32 sends data here every 2 seconds.
    JSON body: {"spo2": 97.5, "heart_rate": 76, "bp_sys": 120, "bp_dia": 80}
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"status": "error", "msg": "No JSON body received"}), 400

    spo2 = data.get("spo2")
    hr   = data.get("heart_rate")

    if spo2 is None or hr is None:
        return jsonify({"status": "error", "msg": "Missing spo2 or heart_rate"}), 400

    if not (70 <= spo2 <= 100 and 20 <= hr <= 250):
        return jsonify({"status": "error", "msg": "Values out of safe range"}), 400

    add_sensor_reading(
        spo2, hr,
        data.get("bp_sys"),
        data.get("bp_dia")
    )
    return jsonify({"status": "ok", "saved": True}), 200


# ── JSON APIs (used by live-refresh JS) ──────────────────────
@app.route("/vitals")
def vitals_api():
    v = get_latest_vitals()
    v["summary"] = get_quick_vitals_summary()
    return jsonify(v)


@app.route("/vitals_history")
def vitals_history_api():
    return jsonify(get_vitals_history(limit=20))


@app.route("/medicines_json")
def medicines_json():
    return jsonify(get_medicines())


# ── START SERVER ──────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "═" * 50)
    print("  🩺  MediBot — AI Health Assistant")
    print("  Open:  http://localhost:5000")
    print("═" * 50 + "\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
