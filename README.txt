═══════════════════════════════════════════════════════
  MediBot — AI Health Assistant  (FIXED VERSION)
  Keshav Mahavidyalaya · B.Sc. Electronics
═══════════════════════════════════════════════════════

WHAT PROBLEMS WERE FIXED:
──────────────────────────
  ✅ Switched from broken Gemini API → Anthropic Claude
  ✅ Fixed database.py — added bp_sys, bp_dia columns
  ✅ Fixed app.py — added delete medicine + clear chat
  ✅ Fixed requirements.txt — removed google-generativeai

HOW TO RUN (4 steps only):
────────────────────────────

STEP 1 — Install packages
  Open VS Code terminal in this folder and run:
    pip install flask anthropic

STEP 2 — Add your API key
  Open ai_engine.py in VS Code
  Find this line:
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "YOUR_API_KEY_HERE")
  Replace YOUR_API_KEY_HERE with your real key:
    → Get free key at: https://console.anthropic.com
    → Key looks like: sk-ant-api03-xxxxxxxxx
  Save file (Ctrl+S)

STEP 3 — Run MediBot
  In VS Code terminal:
    python app.py

STEP 4 — Open browser
  Go to: http://localhost:5000

FOLDER STRUCTURE:
──────────────────
  medibot/
  ├── app.py            ← Run this to start
  ├── ai_engine.py      ← Paste API key here
  ├── database.py       ← Database functions
  ├── requirements.txt  ← pip install -r this
  ├── medibot.db        ← Auto-created
  └── templates/
      └── index.html    ← Chat UI

COMMON ERRORS:
───────────────
  "No module named anthropic"
    → pip install anthropic

  "AuthenticationError"
    → Wrong API key — check console.anthropic.com

  "No module named flask"
    → pip install flask

  "Address already in use"
    → Change port: app.run(port=5001)

ESP32 SENSOR:
──────────────
  POST http://YOUR_LAPTOP_IP:5000/sensor
  Body: {"spo2": 97.5, "heart_rate": 76, "bp_sys": 120, "bp_dia": 80}

  Find your IP: open CMD → ipconfig → IPv4 Address

═══════════════════════════════════════════════════════
