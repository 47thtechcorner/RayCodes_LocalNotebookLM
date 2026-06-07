import sys
import time
import subprocess
import requests

API_BASE = "http://localhost:5055/api"
HEALTH_URL = "http://localhost:5055/health"

DEFAULT_VIDEOS = [
    "https://www.youtube.com/watch?v=D-760MlGwaI",  # Open Notebook Podcast Sample
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ"   # Rick Astley - Never Gonna Give You Up (Dummy Test)
]

def check_services():
    """Verify if Open Notebook API is online."""
    try:
        r = requests.get(HEALTH_URL, timeout=3)
        if r.status_code == 200 and r.json().get("status") == "healthy":
            print("[OK] Open Notebook API is running and healthy.")
            return True
    except requests.RequestException:
        pass
    print("[ERROR] Open Notebook API is not running at http://localhost:5055.")
    print("        Please ensure your Docker services are running: docker compose up -d")
    return False

def get_fastest_model():
    """Run `ollama list` and select the best local model (gemma4:e2b or gemma4:12b)."""
    try:
        res = subprocess.run(["ollama", "list"], capture_output=True, text=True, check=True)
        lines = res.stdout.strip().split("\n")[1:]  # skip header
        available = [line.split()[0] for line in lines if line]
        
        # Preference order for Gemma 4 models
        preferences = ["gemma4:e2b", "gemma4:12b"]
        for p in preferences:
            if p in available:
                print(f"[OK] Detected preferred local model: {p}")
                return p
        if available:
            for model in available:
                if "gemma4" in model:
                    print(f"[OK] Detected alternative Gemma 4 model: {model}")
                    return model
    except Exception as e:
        print(f"[!] Warning: Failed to retrieve Ollama models ({e}).")
    print("[!] Defaulting to gemma4:e2b (Ensure it is downloaded or configured).")
    return "gemma4:e2b"

def get_or_register_model(model_name):
    """Ensure the model is registered in Open Notebook and return its model ID."""
    print(f"[*] Ensuring model '{model_name}' is registered in Open Notebook...")
    r = requests.get(f"{API_BASE}/models")
    r.raise_for_status()
    for m in r.json():
        if m["name"] == model_name and m["provider"] == "ollama":
            print(f"[OK] Model is already registered with ID: {m['id']}")
            return m["id"]
            
    # Register new model configuration
    r = requests.post(f"{API_BASE}/models", json={
        "name": model_name,
        "provider": "ollama",
        "type": "language"
    })
    r.raise_for_status()
    model_id = r.json()["id"]
    print(f"[OK] Registered new model '{model_name}' with ID: {model_id}")
    return model_id

def orchestrate_research(videos, model_name):
    """Run the end-to-end research ingestion and comparative chat pipeline."""
    # 1. Register Model
    model_id = get_or_register_model(model_name)
    
    # 2. Create Notebook
    print("[*] Creating a new Notebook workspace...")
    r = requests.post(f"{API_BASE}/notebooks", json={
        "name": f"YouTube Comparative Research ({time.strftime('%H:%M:%S')})",
        "description": "Workspace automatically managed by the YouTube Meta-Research Engine CLI."
    })
    r.raise_for_status()
    notebook_id = r.json()["id"]
    print(f"[OK] Notebook created successfully with ID: {notebook_id}")
    
    # 3. Add Sources
    source_ids = []
    for url in videos:
        print(f"[*] Submitting YouTube video: {url}...")
        r = requests.post(f"{API_BASE}/sources/json", json={
            "type": "link",
            "url": url,
            "notebooks": [notebook_id],
            "embed": True,
            "async_processing": True
        })
        r.raise_for_status()
        source_ids.append(r.json()["id"])
        
    # 4. Wait for processing / embedding
    print("[*] Waiting for video transcripts to be downloaded, processed, and embedded...")
    for source_id in source_ids:
        while True:
            status_r = requests.get(f"{API_BASE}/sources/{source_id}/status")
            status_r.raise_for_status()
            data = status_r.json()
            status = data.get("status")
            if status == "completed":
                print(f"[OK] Source {source_id} processed successfully.")
                break
            elif status == "failed":
                print(f"[ERROR] Source {source_id} failed to process: {data.get('message')}")
                sys.exit(1)
            time.sleep(3)
            
    # 5. Build Context
    print("[*] Building knowledge context from sources...")
    r = requests.post(f"{API_BASE}/chat/context", json={
        "notebook_id": notebook_id,
        "context_config": {
            "sources": {sid: "full content" for sid in source_ids},
            "notes": {}
        }
    })
    r.raise_for_status()
    context_data = r.json()["context"]
    
    # 6. Create Chat Session
    print("[*] Creating comparative analysis chat session...")
    r = requests.post(f"{API_BASE}/chat/sessions", json={
        "notebook_id": notebook_id,
        "title": "Comparative Analysis Chat"
    })
    r.raise_for_status()
    session_id = r.json()["id"]
    
    # 7. Execute Chat Query
    query = "Give me a thorough, structured, and comparative breakdown of all the video transcripts in my sources."
    print(f"[*] Sending research query: '{query}'...")
    r = requests.post(f"{API_BASE}/chat/execute", json={
        "session_id": session_id,
        "message": query,
        "context": context_data,
        "model_override": model_id
    })
    r.raise_for_status()
    
    messages = r.json()["messages"]
    ai_response = next((m["content"] for m in reversed(messages) if m["type"] == "ai"), None)
    
    if ai_response:
        filename = "comparative_analysis.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(ai_response)
        print(f"[OK] Analysis successfully generated and saved to '{filename}'!")
    else:
        print("[ERROR] Received empty AI response from Open Notebook.")

if __name__ == "__main__":
    print("="*60)
    print("          YOUTUBE META-RESEARCH ENGINE (CLI)")
    print("="*60)
    
    if not check_services():
        sys.exit(1)
        
    fastest_model = get_fastest_model()
    
    # Optional URL override from argv
    urls = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_VIDEOS
    
    orchestrate_research(urls, fastest_model)
