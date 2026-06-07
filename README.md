<div align="center">
  <a href="https://youtu.be/4z-F5A9TNJA">
    <img src="https://img.youtube.com/vi/4z-F5A9TNJA/0.jpg" alt="Gemma 4 12B with Local NotebookLM! (Youtube Agent Setup)">
  </a>
  <h3>📺 <a href="https://youtu.be/4z-F5A9TNJA">Watch the full tutorial on YouTube</a></h3>
</div>

# Gemma 4 12B with Local NotebookLM! (Youtube Agent Setup)

An automated, local-first research CLI engine built with Python, **Open Notebook**, and **Ollama**. Programmatically spin up context-aware research notebooks, ingest YouTube video URLs, automatically transcribe/embed them via a local database, and query a local model for structured comparative breakdowns - completely private and 100% offline.

---

## Tech Stack
*   **Python 3.9+**: Script execution and REST orchestration.
*   **Open Notebook**: High-performance, self-hosted RAG platform running on FastAPI, Next.js, and SurrealDB.
*   **Ollama**: Powering local LLM execution and context generation.
*   **Gemma 4 12B (via Ollama)**: Small, fast, state-of-the-art model for local reasoning and text synthesis.

---

## Architecture Overview (`meta_engine.py`)
The orchestration script contains under 150 lines of robust integration code:
1.  **API Health Probing**: Verifies the Open Notebook server is online before running.
2.  **Ollama Model Scanning**: Queries the system using `ollama list` to verify if the optimal reasoning model is ready, falling back intelligently if not.
3.  **Model Configuration Sync**: Connects to the REST API to check if the model is registered in Open Notebook's registry. If not, it creates a new Model record programmatically.
4.  **Notebook Creation**: Provisions a fresh, timestamped research Notebook workspace.
5.  **Source Processing**: Submits the target YouTube links to the ingestion pipeline. Processing, transcription, and vector embedding are performed asynchronously by Open Notebook.
6.  **Polling and Extraction**: Continuously tracks source processing status until all documents are successfully compiled.
7.  **Context Construction**: Aggregates the fully embedded source documents into a unified chat context.
8.  **Comparative Analysis Chat**: Launches a structured chat query to the session, overrides the engine to use our local Ollama model, and outputs the markdown response to `comparative_analysis.md`.

---

## Getting Started (Step-by-Step)

### Prerequisites
*   [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running.
*   [Ollama](https://ollama.com/) installed and running locally.
*   Python 3.9 or higher.

### Step 1: Set Up local Ollama & Model
1. Open your terminal and pull the high-performance local model (either `gemma4:e2b` or `gemma4:12b` is supported):
   ```bash
   ollama pull gemma4:e2b
   # or
   ollama pull gemma4:12b
   ```
2. Verify Ollama is running and has the model listed:
   ```bash
   ollama list
   ```

### Step 2: Spin Up Open Notebook Services
1. Create a `docker-compose.yml` file in the same directory:
   ```yaml
   services:
     surrealdb:
       image: surrealdb/surrealdb:v2
       command: start --log info --user root --pass root rocksdb:/mydata/mydatabase.db
       user: root
       ports:
         - "8000:8000"
       volumes:
         - ./surreal_data:/mydata
       restart: always

     open_notebook:
       image: lfnovo/open_notebook:v1-latest
       ports:
         - "8502:8502"
         - "5055:5055"
       environment:
         - OPEN_NOTEBOOK_ENCRYPTION_KEY=my-super-secret-key-123
         - SURREAL_URL=ws://surrealdb:8000/rpc
         - SURREAL_USER=root
         - SURREAL_PASSWORD=root
         - SURREAL_NAMESPACE=open_notebook
         - SURREAL_DATABASE=open_notebook
       volumes:
         - ./notebook_data:/app/data
       depends_on:
         - surrealdb
       restart: always
   ```
2. Launch the services in the background:
   ```bash
   docker compose up -d
   ```
3. Wait 15 seconds, and verify you can access the frontend in your browser at `http://localhost:8502` and the API docs at `http://localhost:5055/docs`.

### Step 3: Link Ollama in Open Notebook Settings (Crucial)
Because Open Notebook runs inside a Docker container, `localhost` refers to the container itself. You must point the API credentials to the host machine:
1. Open `http://localhost:8502` in your browser.
2. Navigate to **Settings** (gear icon) → **Credentials** / **API Keys**.
3. Click **Add Credential** and select **Ollama**.
4. Set the Base URL to:
   *   **Windows / macOS**: `http://host.docker.internal:11434`
   *   **Linux**: `http://172.17.0.1:11434`
5. Click **Save**, test connection, and register/discover models.

### Step 4: Python Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Running the Engine
Execute the engine using default comparative URLs:
```bash
python meta_engine.py
```

Or pass your own custom YouTube URLs directly as arguments:
```bash
python meta_engine.py "https://www.youtube.com/watch?v=VIDEO_ID_1" "https://www.youtube.com/watch?v=VIDEO_ID_2"
```

Once execution completes, your final analysis will be generated and saved to `comparative_analysis.md`.

---

## Verification and Testing

### Offline Graceful Failure
To test how the script behaves when the services are not yet online, run:
```bash
python meta_engine.py
```
**Expected Output:**
```text
============================================================
          YOUTUBE META-RESEARCH ENGINE (CLI)
============================================================
[✗] Error: Open Notebook API is not running at http://localhost:5055.
    Please ensure your Docker services are running: docker compose up -d
```

### Successful Run
When services are up and credentials are set:
```bash
python meta_engine.py
```
**Expected Output:**
```text
============================================================
          YOUTUBE META-RESEARCH ENGINE (CLI)
============================================================
[✓] Open Notebook API is running and healthy.
[✓] Detected preferred local model: gemma4:e2b
[*] Ensuring model 'gemma4:e2b' is registered in Open Notebook...
[✓] Model is already registered with ID: model:gemma4_e2b
[*] Creating a new Notebook workspace...
[✓] Notebook created successfully with ID: notebook:z8q2y7f1
[*] Submitting YouTube video: https://www.youtube.com/watch?v=D-760MlGwaI...
[*] Submitting YouTube video: https://www.youtube.com/watch?v=dQw4w9WgXcQ...
[*] Waiting for video transcripts to be downloaded, processed, and embedded...
Source source:v1a2b3c4 status: running (Downloading video content)
Source source:v1a2b3c4 status: completed (Source processing completed successfully)
[✓] Source source:v1a2b3c4 processed successfully.
Source source:v5x6y7z8 status: completed (Source processing completed successfully)
[✓] Source source:v5x6y7z8 processed successfully.
[*] Building knowledge context from sources...
[*] Creating comparative analysis chat session...
[*] Sending research query: 'Give me a thorough, structured, and comparative breakdown of all the video transcripts in my sources.'...
[✓] Analysis successfully generated and saved to 'comparative_analysis.md'!
```

---

## 💡 Key Use Cases
1.  **Product Comparison Audits**: Ingest multiple video reviews of competing hardware/software products to extract pros, cons, and performance stats without watching hours of footage.
2.  **Educational Lectures Synthesis**: Combine seminar recordings on the same subject to identify complementary points, differences in methodology, and shared concepts.
3.  **Podcast Theme Analysis**: Map episodes of different tech podcasts addressing the same industry shift (e.g. LLM reasoning models) to contrast opinions and predictions.
4.  **Competitive Intelligence**: Benchmark corporate keynotes or product demonstrations from rival companies to generate direct feature comparisons.
5.  **Tutorial Code Verification**: Compare video guides explaining how to implement specific tech stacks (e.g. FastAPI auth) to determine the safest and most efficient approach.

---

## 🚀 Future Feature Roadmap
1.  **Direct Audio/Podcast Generation**: Automate the Open Notebook podcasting endpoint to generate a synthesized discussion summary comparing the input videos.
2.  **Custom Prompt Templates**: Allow users to pass a custom prompt file (e.g. `query_template.txt`) to structure the comparative breakdown.
3.  **Automatic PDF Report Output**: Compile the analysis markdown into an executive PDF document with citations and metadata.
4.  **MCP Server Integration**: Expose this script as an MCP tool so IDE assistants or other agents can execute research tasks autonomously.
5.  **Multi-Language UI Sync**: Automatically translate generated comparative reports into preferred target languages.

---

## Keywords

`Gemma 4 12B` `Local NotebookLM` `YouTube Research Agent` `Ollama` `Open Notebook` `Self-Hosted RAG` `Private AI Note Taking` `Offline YouTube Transcription` `Local LLM Orchestration` `SurrealDB RAG Platform`
