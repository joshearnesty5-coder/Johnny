"""
Johnny Phase 0 - Personal AI Assistant
FastAPI backend with feedback learning, autonomous maintenance, and safety constraints
"""

import os
import json
import datetime
from pathlib import Path
from typing import Optional
import hashlib
import requests

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import anthropic

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ CONFIG ============
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

MEMORY_FILE = DATA_DIR / "memory.json"
AUDIT_LOG_FILE = DATA_DIR / "audit.log"
CONVERSATION_FILE = DATA_DIR / "conversation.json"
KILL_SWITCH_FILE = DATA_DIR / "kill_switch.txt"

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
FORBIDDEN_DOMAINS = {"finance", "healthcare", "government", "legal"}

if not ANTHROPIC_API_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY not set in environment")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ============ UTILITY FUNCTIONS ============

def audit_log(action: str, details: dict = None):
    """Append-only audit log"""
    timestamp = datetime.datetime.utcnow().isoformat()
    entry = {
        "timestamp": timestamp,
        "action": action,
        "details": details or {},
        "hash": None  # Will be computed
    }
    
    # Compute SHA256 of entry for integrity
    entry_str = json.dumps(entry, sort_keys=True)
    entry["hash"] = hashlib.sha256(entry_str.encode()).hexdigest()
    
    with open(AUDIT_LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def is_killed() -> bool:
    """Check if kill switch is activated"""
    if KILL_SWITCH_FILE.exists():
        with open(KILL_SWITCH_FILE) as f:
            return f.read().strip().lower() == "true"
    return False

def load_memory() -> dict:
    """Load learned rules and memory"""
    if MEMORY_FILE.exists():
        with open(MEMORY_FILE) as f:
            return json.load(f)
    return {"rules": [], "contradictions": [], "metadata": {}}

def save_memory(memory: dict):
    """Save memory to disk"""
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)
    audit_log("memory_saved", {"rule_count": len(memory.get("rules", []))})

def load_conversation() -> dict:
    """Load conversation history"""
    if CONVERSATION_FILE.exists():
        with open(CONVERSATION_FILE) as f:
            return json.load(f)
    return {"messages": [], "current_mode": "assistant", "created_at": datetime.datetime.utcnow().isoformat()}

def save_conversation(conv: dict):
    """Save conversation to disk"""
    with open(CONVERSATION_FILE, "w") as f:
        json.dump(conv, f, indent=2)

def extract_rules_from_feedback(user_message: str, claude_response: str, feedback_explanation: str) -> list:
    """Use Claude to extract durable rules from feedback"""
    prompt = f"""Given this interaction:

USER: {user_message}
JOHNNY: {claude_response}
USER FEEDBACK: {feedback_explanation}

Extract 1-3 specific, actionable rules that Johnny should remember going forward.
Format as JSON array: [{{"rule": "specific rule text", "domain": "domain affected", "confidence": 0.9}}]

Be concise. Rules should be learnable patterns, not vague instructions."""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}]
        )
        text = response.content[0].text
        # Parse JSON from response
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0 and end > start:
            rules = json.loads(text[start:end])
            return rules
    except Exception as e:
        print(f"Error extracting rules: {e}")
    
    return []

def check_forbidden_domains(text: str) -> Optional[str]:
    """Check if message touches forbidden domains"""
    text_lower = text.lower()
    for domain in FORBIDDEN_DOMAINS:
        if domain in text_lower:
            return domain
    return None

def notify_slack(message: str):
    """Send notification to Slack if webhook is configured"""
    if not SLACK_WEBHOOK_URL:
        return
    
    try:
        requests.post(
            SLACK_WEBHOOK_URL,
            json={"text": f"🤖 Johnny: {message}"},
            timeout=5
        )
    except Exception as e:
        print(f"Slack notification failed: {e}")

def get_system_prompt(mode: str, rules: list) -> str:
    """Build system prompt based on mode and learned rules"""
    base_prompts = {
        "assistant": "You are Johnny, a personal AI assistant. You are helpful, thoughtful, and direct. You reason carefully about problems. When uncertain, you say so.",
        "notes": "You are Johnny in Notes Capture mode. Your job is to quickly capture what the user says without overthinking. Be brief, extract key points, organize by tags. Speed over perfection.",
        "baymax": "You are Johnny in Baymax mode, inspired by Big Hero 6. You are warm, caring, and wellness-focused. Your goal is to support the user's wellbeing. You listen deeply and respond with empathy."
    }
    
    prompt = base_prompts.get(mode, base_prompts["assistant"])
    
    # Add learned rules
    if rules:
        rules_text = "\n".join([f"- {r.get('rule', '')}" for r in rules[:10]])  # Top 10 rules
        prompt += f"\n\nYou have learned these patterns from the user:\n{rules_text}"
    
    # Add safety constraints
    prompt += "\n\nSafety constraints:\n- Never help with finance, healthcare, government/legal matters\n- If uncertain about legality/safety, escalate to the user\n- Always be honest about your limitations"
    
    return prompt

# ============ ROUTES ============

@app.get("/")
def root():
    """Serve the frontend"""
    return FileResponse("index.html", media_type="text/html")

@app.get("/api/status")
def status():
    """System status and health"""
    if is_killed():
        return JSONResponse({"status": "killed", "message": "Johnny is deactivated"}, status_code=503)
    
    conv = load_conversation()
    memory = load_memory()
    
    return {
        "status": "active",
        "mode": conv.get("current_mode", "assistant"),
        "messages": len(conv.get("messages", [])),
        "rules_learned": len(memory.get("rules", [])),
        "contradictions_detected": len(memory.get("contradictions", [])),
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

@app.post("/api/chat")
async def chat(request: Request):
    """Main chat endpoint"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated (kill switch active)")
    
    data = await request.json()
    user_message = data.get("message", "").strip()
    
    if not user_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    # Check for forbidden domains
    forbidden = check_forbidden_domains(user_message)
    if forbidden:
        audit_log("forbidden_domain_detected", {"domain": forbidden, "message": user_message[:100]})
        return {
            "response": f"I can't help with {forbidden} matters. This is outside my boundaries.",
            "mode": "assistant",
            "error": f"Forbidden domain: {forbidden}"
        }
    
    # Load context
    conv = load_conversation()
    memory = load_memory()
    rules = memory.get("rules", [])
    
    # Build message history (keep last 20 for context window)
    history = conv.get("messages", [])[-20:]
    
    # If history is long, summarize
    if len(history) > 15:
        # Auto-summarize old messages
        old_messages = history[:-10]
        recent_messages = history[-10:]
        
        if len(old_messages) > 1:
            summary_prompt = "Summarize this conversation concisely in 2-3 sentences: " + \
                           " ".join([m.get("content", "") for m in old_messages if m.get("role") == "user"])
            try:
                summary_response = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=150,
                    messages=[{"role": "user", "content": summary_prompt}]
                )
                summary = summary_response.content[0].text
                history = [
                    {"role": "user", "content": f"[Previous context: {summary}]"},
                    *recent_messages
                ]
            except:
                history = recent_messages
    
    # Prepare messages for API
    api_messages = [{"role": m["role"], "content": m["content"]} for m in history]
    api_messages.append({"role": "user", "content": user_message})
    
    # Get response from Claude
    mode = conv.get("current_mode", "assistant")
    system_prompt = get_system_prompt(mode, rules)
    
    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            system=system_prompt,
            messages=api_messages
        )
        
        assistant_message = response.content[0].text
        
    except Exception as e:
        audit_log("api_error", {"error": str(e)})
        raise HTTPException(status_code=500, detail=f"Claude API error: {str(e)}")
    
    # Save to conversation
    conv["messages"].append({"role": "user", "content": user_message, "timestamp": datetime.datetime.utcnow().isoformat()})
    conv["messages"].append({"role": "assistant", "content": assistant_message, "timestamp": datetime.datetime.utcnow().isoformat()})
    save_conversation(conv)
    
    audit_log("message_processed", {"mode": mode, "message_length": len(user_message)})
    
    return {
        "response": assistant_message,
        "mode": mode
    }

@app.post("/api/feedback")
async def feedback(request: Request):
    """Store feedback and extract rules"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated")
    
    data = await request.json()
    feedback_type = data.get("type")  # "positive" or "negative"
    explanation = data.get("explanation", "").strip()
    
    if not feedback_type or not explanation:
        raise HTTPException(status_code=400, detail="Type and explanation required")
    
    conv = load_conversation()
    memory = load_memory()
    
    # Get last exchange
    messages = conv.get("messages", [])
    if len(messages) < 2:
        raise HTTPException(status_code=400, detail="No recent messages to provide feedback on")
    
    last_user_msg = None
    last_assistant_msg = None
    
    for msg in reversed(messages):
        if msg.get("role") == "assistant" and not last_assistant_msg:
            last_assistant_msg = msg.get("content", "")
        elif msg.get("role") == "user" and not last_user_msg:
            last_user_msg = msg.get("content", "")
        
        if last_user_msg and last_assistant_msg:
            break
    
    # Extract rules
    rules = extract_rules_from_feedback(last_user_msg or "", last_assistant_msg or "", explanation)
    
    # Store rules
    for rule in rules:
        rule["timestamp"] = datetime.datetime.utcnow().isoformat()
        rule["feedback_type"] = feedback_type
        rule["confidence"] = rule.get("confidence", 0.8)
        memory["rules"].append(rule)
    
    save_memory(memory)
    audit_log("feedback_recorded", {
        "type": feedback_type,
        "rules_extracted": len(rules),
        "explanation": explanation[:100]
    })
    
    return {
        "status": "recorded",
        "rules_extracted": len(rules),
        "rules": rules
    }

@app.post("/api/mode")
async def set_mode(request: Request):
    """Switch operational mode"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated")
    
    data = await request.json()
    new_mode = data.get("mode", "").lower()
    
    valid_modes = ["assistant", "notes", "baymax"]
    if new_mode not in valid_modes:
        raise HTTPException(status_code=400, detail=f"Mode must be one of: {valid_modes}")
    
    conv = load_conversation()
    old_mode = conv.get("current_mode", "assistant")
    conv["current_mode"] = new_mode
    save_conversation(conv)
    
    audit_log("mode_changed", {"from": old_mode, "to": new_mode})
    
    mode_messages = {
        "assistant": "Switched to Assistant mode - analytical, helpful reasoning",
        "notes": "Switched to Notes mode - quick capture, no overthinking",
        "baymax": "Switched to Baymax mode - warm, caring, wellness-focused"
    }
    
    return {
        "status": "mode_changed",
        "mode": new_mode,
        "message": mode_messages.get(new_mode, "Mode changed")
    }

@app.get("/api/memory")
def get_memory():
    """Get learned rules and memory state"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated")
    
    memory = load_memory()
    
    return {
        "rules": memory.get("rules", []),
        "contradictions": memory.get("contradictions", []),
        "total_rules": len(memory.get("rules", [])),
        "confidence_levels": {
            "high": len([r for r in memory.get("rules", []) if r.get("confidence", 0) >= 0.8]),
            "medium": len([r for r in memory.get("rules", []) if 0.5 <= r.get("confidence", 0) < 0.8]),
            "low": len([r for r in memory.get("rules", []) if r.get("confidence", 0) < 0.5])
        }
    }

@app.post("/api/memory/delete")
async def delete_rule(request: Request):
    """Delete a learned rule"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated")
    
    data = await request.json()
    rule_index = data.get("index")
    
    if rule_index is None:
        raise HTTPException(status_code=400, detail="Rule index required")
    
    memory = load_memory()
    if 0 <= rule_index < len(memory.get("rules", [])):
        deleted_rule = memory["rules"].pop(rule_index)
        save_memory(memory)
        audit_log("rule_deleted", {"rule": deleted_rule.get("rule", "")[:100]})
        return {"status": "deleted"}
    
    raise HTTPException(status_code=404, detail="Rule not found")

@app.post("/api/kill-switch")
async def kill_switch(request: Request):
    """Activate/deactivate kill switch"""
    data = await request.json()
    action = data.get("action", "").lower()  # "activate" or "deactivate"
    
    if action == "activate":
        with open(KILL_SWITCH_FILE, "w") as f:
            f.write("true")
        audit_log("kill_switch_activated")
        return {"status": "killed", "message": "Johnny deactivated"}
    
    elif action == "deactivate":
        if KILL_SWITCH_FILE.exists():
            KILL_SWITCH_FILE.unlink()
        audit_log("kill_switch_deactivated")
        return {"status": "active", "message": "Johnny reactivated"}
    
    raise HTTPException(status_code=400, detail="Action must be 'activate' or 'deactivate'")

@app.get("/api/audit-log")
def get_audit_log(limit: int = 50):
    """Get recent audit log entries"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated")
    
    if not AUDIT_LOG_FILE.exists():
        return {"entries": [], "total": 0}
    
    entries = []
    with open(AUDIT_LOG_FILE) as f:
        for line in f:
            if line.strip():
                entries.append(json.loads(line))
    
    return {
        "entries": entries[-limit:],
        "total": len(entries)
    }

@app.post("/api/clear-conversation")
async def clear_conversation():
    """Clear conversation history"""
    if is_killed():
        raise HTTPException(status_code=503, detail="Johnny is deactivated")
    
    conv = load_conversation()
    conv["messages"] = []
    save_conversation(conv)
    audit_log("conversation_cleared")
    
    return {"status": "cleared"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
