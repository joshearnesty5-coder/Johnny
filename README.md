# Johnny Phase 0 - Personal AI Assistant

A personal, transparent AI assistant with feedback learning, autonomous maintenance, and complete safety controls.

## What Johnny Does

**Core Features (Phase 0):**
- 🧠 **Conversation** — Chat with Claude-powered reasoning engine
- 💾 **Memory** — Learns from feedback and maintains learned rules
- 🎭 **Modes** — Switch between Assistant (reasoning), Notes (capture), and Baymax (empathetic) modes
- 👍/👎 **Feedback Learning** — Correct Johnny and it extracts durable rules
- 🔍 **Memory Management** — View, edit, delete learned rules anytime
- 📋 **Audit Log** — Immutable append-only log of all actions
- 🔴 **Kill Switch** — Emergency stop: one click to deactivate
- 🚫 **Safety Constraints** — Hard-blocked forbidden domains (finance, healthcare, government/legal)

## Quick Start

### Prerequisites
- Python 3.8+
- Anthropic API key (free trial available at https://console.anthropic.com)
- Git (optional, for GitHub deployment)

### Local Development (2 minutes)

```bash
# Clone or download this repository
cd johnny-phase-0

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Run Johnny
python app.py
```

Visit `http://localhost:8000` in your browser. Start talking.

### Deploy to Replit (Free, 5 minutes)

1. **Create Replit account** — Go to https://replit.com and sign up
2. **Create new Repl** — Click "Create Repl" → Choose "Python"
3. **Upload files** — Upload these files:
   - `app.py`
   - `index.html`
   - `requirements.txt`
   - `.env.example` (rename to `.env`)
4. **Add API key** — In Replit Secrets (lock icon), add:
   - Key: `ANTHROPIC_API_KEY`
   - Value: Your API key from https://console.anthropic.com
5. **Run** — Click the Run button
6. **Access** — Click the generated URL (something like `https://johnny-xyz.replit.dev`)

**That's it.** Johnny is live.

### Deploy to GitHub + Replit (Recommended)

```bash
# Create GitHub repo named: johnny-ai

# Initialize git
git init
git add .
git commit -m "Initial commit: Johnny Phase 0"
git remote add origin https://github.com/YOUR_USERNAME/johnny-ai.git
git push -u origin main

# Import into Replit:
# 1. Go to https://replit.com
# 2. Click "Import from GitHub"
# 3. Paste: https://github.com/YOUR_USERNAME/johnny-ai
# 4. Add ANTHROPIC_API_KEY to Secrets
# 5. Hit Run

# From now on: Update code locally, push to GitHub, Replit auto-redeploys
```

## How to Use

### Chat
- Type or paste messages
- Johnny responds using Claude's reasoning
- Click 👍/👎 to give feedback

### Give Feedback
- Click 👍 (Correct) or 👎 (Incorrect)
- Explain what you want Johnny to remember
- Johnny extracts rules and learns

### Switch Modes
- **🧠 Assistant** — Analytical, reasoning-focused (default)
- **📝 Notes** — Fast capture, minimal overthinking
- **❤️ Baymax** — Warm, empathetic, wellness-focused

### View Memory
- Click **Memory** button (header)
- See all learned rules with confidence levels
- Delete rules you don't want

### View Audit Log
- Click **Audit** button (header)
- See every action Johnny took (immutable)
- Full transparency

### Kill Switch
- Click **Kill Switch** button (header)
- Johnny immediately stops responding
- All data preserved, no data loss
- Click again to reactivate

## API Endpoints

### Chat
**POST `/api/chat`**
```json
{
  "message": "Your question here"
}
```
Response: `{ "response": "...", "mode": "assistant" }`

### Feedback
**POST `/api/feedback`**
```json
{
  "type": "positive",
  "explanation": "You should remember that..."
}
```

### Mode
**POST `/api/mode`**
```json
{
  "mode": "baymax"
}
```

### Memory
**GET `/api/memory`** — Get all learned rules
**POST `/api/memory/delete`** — Delete a rule by index

### Kill Switch
**POST `/api/kill-switch`**
```json
{
  "action": "activate"
}
```

### Audit Log
**GET `/api/audit-log?limit=50`** — Get recent audit entries

### Status
**GET `/api/status`** — System health and state

## Architecture

```
FastAPI Backend (app.py)
├── Conversation management
├── Feedback-to-rules extraction (Claude)
├── Memory persistence (JSON)
├── Audit logging (append-only)
├── Kill switch control
└── Safety constraints

HTML/JS Frontend (index.html)
├── Chat interface (responsive, mobile-friendly)
├── Mode switching
├── Memory viewer
├── Audit log viewer
├── Feedback UI
└── Kill switch control

Data Storage
├── memory.json — Learned rules
├── conversation.json — Message history
├── audit.log — Immutable action log
└── kill_switch.txt — Kill switch state
```

## Safety Model

**Johnny acts autonomously on:**
- Reading and reasoning about information
- Remembering feedback and learned patterns
- Suggesting ideas and analysis

**Johnny stops and escalates for:**
- Finance/money matters (hard-blocked)
- Healthcare/medical advice (hard-blocked)
- Government/legal matters (hard-blocked)
- Actions that require your approval

**You always have:**
- Kill switch (instant stop)
- Audit trail (see everything)
- Memory control (edit/delete rules)
- Mode override (switch behavior anytime)

## Data Privacy

- **Your API key** — Never shared, stored locally only
- **Your data** — Stays on your infrastructure (local or Replit)
- **Your conversations** — Saved locally in `data/` directory
- **Audit log** — Immutable, append-only, cryptographically hashed
- **No tracking** — No telemetry, no phone-home

## Troubleshooting

**"No module named anthropic"**
```bash
pip install -r requirements.txt
```

**"ANTHROPIC_API_KEY not set"**
- Check `.env` file has your API key
- Restart the app after updating `.env`
- On Replit, add to Secrets (lock icon)

**"Connection refused" / "Can't reach localhost:8000"**
- Make sure `python app.py` is running
- Check that port 8000 is not in use
- On Replit, the URL is provided in the output

**Johnny won't respond**
- Check kill switch is not active (header status should be 🟢)
- Check you have API quota remaining
- Check `.env` has a valid API key

## What's Next (Phase 1+)

Coming phases (build as needed):
- **Autonomous Maintenance** — Johnny detects contradictions and self-corrects
- **Capability Acquisition** — Add SMS, code sandbox, image analysis
- **Domain Specialization** — Deep expertise in specific problem areas
- **Emotional Voice** — Text-to-speech with emotion and natural pacing
- **Information Integration** — Read from news/research APIs for current context

Each phase is optional and can be added when you need it.

## Contributing / Modifications

Johnny is yours to modify:
- Edit `app.py` to change behavior or add features
- Edit `index.html` to change the UI
- Add new endpoints as needed
- Fork and remix

## License

MIT License — Use, modify, share freely.

## Questions?

- Check the architecture documentation in your outputs folder
- Review the vision document for design decisions
- Audit log shows exactly what happened
- Memory viewer shows what Johnny learned

---

**You own Johnny. You control it. You understand it.**

Make it yours.
