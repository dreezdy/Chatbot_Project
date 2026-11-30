"""Ollama HTTP integration, matching the notebook's /api/chat workflow."""
import json
import requests

SYSTEM_PROMPT = (
    "You are ErikodxAI, a helpful educational assistant. "
    "Provide clear, accurate and beginner-friendly explanations."
)

def list_models(base_url):
    response = requests.get(f"{base_url.rstrip('/')}/api/tags", timeout=10)
    response.raise_for_status()
    return [item["name"] for item in response.json().get("models", [])]

def stream_reply(base_url, model, history, temperature=0.4):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [
        {"role": item["role"], "content": item["content"]} 
        for item in history if item["role"] in ("user", "assistant")
    ]
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {
            "temperature": temperature
        }
    }
    with requests.post(f"{base_url.rstrip('/')}/api/chat", json=payload, stream=True, timeout=(15, 180)) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:
                continue
            event = json.loads(line)
            if event.get("error"):
                raise RuntimeError(event["error"])
            content = event.get("message", {}).get("content", "")
            if content:
                yield content
            if event.get("done"):
                break