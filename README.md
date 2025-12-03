# 🎙️ NL → SQL — Complete Voice-to-Database Pipeline (Python/Flask)

A complete, production-ready voice-to-SQL application that orchestrates a full AI pipeline:
1. **Record** audio in the browser (MediaRecorder)
2. **Transcribe** via Deepgram REST API
3. **Convert** natural language to SQL using Google Gemini (with Grok fallback)
4. **Execute** SQL on MySQL database
5. **Generate** natural-language answer from database results
6. **Synthesize** answer text into audio via Murf TTS
7. **Serve** generated audio back to the frontend for playback

Everything runs inside a **Python virtual environment (venv)** with no Node.js required. The backend is a Flask application; the frontend is a single static HTML+JS file.

---

## 📋 Table of Contents
- [Overview & Architecture](#overview--architecture)
- [Project Files](#project-files)
- [Prerequisites](#prerequisites)
- [Setup & Installation](#setup--installation)
- [Configuration (.env)](#configuration-env)
- [Running the Server](#running-the-server)
- [API Reference](#api-reference)
- [Full End-to-End Flow](#full-end-to-end-flow)
- [Example Requests & Responses](#example-requests--responses)
- [Database & Schema](#database--schema)
- [Understanding the NL→SQL Prompt](#understanding-the-nlsql-prompt)
- [Troubleshooting](#troubleshooting)
- [Security & Production Notes](#security--production-notes)

---

## Overview & Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        FRONTEND (Browser)                   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  index.html                                          │   │
│  │  • MediaRecorder (capture user audio)                │   │
│  │  • Upload to /api/transcribe                         │   │
│  │  • Display transcript                                │   │
│  │  • Send to /api/sql (orchestration endpoint)         │   │
│  │  • Display SQL, rows, natural language answer        │   │
│  │  • Play Murf-generated audio (MP3 from server)       │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↕ (HTTP/REST)
┌─────────────────────────────────────────────────────────────┐
│                      BACKEND (Flask)                        │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  backend/app.py (main Flask server)                  │   │
│  │                                                      │   │
│  │  Endpoints:                                          │   │
│  │  1. GET  /api/health          → { "ok": true }     │   │
│  │  2. POST /api/transcribe       → Deepgram           │   │
│  │  3. POST /api/query            → NL→SQL, execute    │   │
│  │  4. POST /api/sql              → Full orchestration │   │
│  │  5. GET  /audio/<filename>     → Serve audio files  │   │
│  │  6. GET  /                     → Serve index.html   │   │
│  │                                                      │   │
│  │  Key Functions:                                      │   │
│  │  • nl_to_sql()         → Gemini NL→SQL conversion   │   │
│  │  • ask_llm()           → Grok or Gemini wrapper     │   │
│  │  • murf_tts_generate() → Murf TTS audio generation  │   │
│  │  • transcribe_audio()  → Deepgram transcription     │   │
│  │                                                      │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  External APIs Called:                                      │
│  ┌─────────────────┐  ┌──────────────┐  ┌────────────┐    │
│  │   Deepgram      │  │ Google Gemini│  │    Grok    │    │
│  │ (transcription) │  │ (NL→SQL,     │  │ (fallback  │    │
│  │                 │  │  narration)  │  │  LLM)      │    │
│  └─────────────────┘  └──────────────┘  └────────────┘    │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              Murf TTS (text-to-speech)               │   │
│  │      (generates MP3 audio from answer text)          │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  Database:                                                   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  MySQL (executes generated SELECT queries)           │   │
│  │  (set via DB_HOST, DB_USER, DB_PASSWORD, DB_NAME)   │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  Generated Audio:                                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  backend/audio/ (stores MP3 files from Murf)         │   │
│  │  Served via /audio/<filename> endpoint               │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Project Files

| File/Dir | Purpose |
|----------|---------|
| `backend/app.py` | **Main Flask server**. Implements all 6 endpoints, calls Deepgram, Gemini, Grok, Murf, and MySQL. |
| `backend/schema.sql` | **Database schema**. Edit this with your actual tables & columns; the Gemini prompt uses this to constrain outputs. |
| `backend/audio/` | **Generated audio directory**. Stores MP3 files from Murf TTS; served via `/audio/<filename>`. |
| `frontend/index.html` | **Single-page frontend**. MediaRecorder UI for recording, transcript display, result table, audio player. |
| `.env` | **Environment variables** (local, ignored by Git). Contains API keys and DB credentials. |
| `.env.example` | **Template** for `.env` (kept in Git for reference). |
| `requirements.txt` | **Python dependencies**: Flask, flask-cors, requests, google-generativeai, mysql-connector-python, python-dotenv. |
| `venv/` | **Python virtual environment**. Created with `python -m venv venv`. |
| `README.md` | **This file**. Complete documentation. |

---

## Prerequisites

- **Python 3.10+** (available on PATH as `python` or `python.exe`)
- **API Keys** (obtained from services):
  - **Deepgram** (`DEEPGRAM_API_KEY`) — for speech-to-text
  - **Google Gemini** (`GEMINI_API_KEY`) — for NL→SQL and narration LLM
  - **Grok** (`GROK_API_KEY`, optional) — fallback LLM if Gemini fails
  - **Murf AI** (`MURF_API_KEY`) — for text-to-speech audio generation
- **MySQL Server** (running and accessible on `DB_HOST` from your machine)
  - Or use SQLite (requires code changes to use `sqlite3` instead of `mysql-connector-python`)
- **Windows PowerShell** (for the provided setup scripts)

---

## Setup & Installation

### Step 1: Open PowerShell and navigate to project

```powershell
cd "c:\Users\Karthik\OneDrive\Desktop\NL to SQL"
```

### Step 2: Create virtual environment (one-time)

```powershell
python -m venv venv
```

### Step 3: Activate virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

**Note:** On each session, run this command to activate the venv. You should see `(venv)` in your PowerShell prompt.

### Step 4: Install dependencies

```powershell
pip install -r requirements.txt
```

This installs:
- `flask` — web framework
- `flask-cors` — enable browser CORS
- `requests` — HTTP requests for Deepgram, Murf, Grok APIs
- `google-generativeai` — Gemini SDK
- `mysql-connector-python` — MySQL client
- `python-dotenv` — load `.env` environment variables

### Step 5: Create and configure `.env` file

Copy the template:
```powershell
Copy-Item .env.example .env
notepad .env
```

Edit `.env` and add your API keys and database credentials:

```env
# Deepgram (transcription)
DEEPGRAM_API_KEY=your_deepgram_api_key_here

# Google Gemini (NL→SQL, narration)
GEMINI_API_KEY=your_google_gemini_api_key_here

# Grok (optional fallback LLM)
GROK_API_KEY=your_grok_api_key_here

# Murf AI (text-to-speech)
MURF_API_KEY=your_murf_api_key_here

# MySQL Database
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=your_database_name

# Optional
PORT=5000
```

### Step 6: Prepare MySQL Database

1. Start your MySQL server
2. Create the database and load schema:

```sql
mysql -u root -p
mysql> CREATE DATABASE IF NOT EXISTS your_database_name;
mysql> USE your_database_name;
mysql> SOURCE c:\Users\Karthik\OneDrive\Desktop\NL to SQL\backend\schema.sql;
```

(Replace `your_database_name` with the value in your `.env` `DB_NAME`.)

Alternatively, edit `backend/schema.sql` to match your actual schema, then execute it in MySQL.

---

## Running the Server

With venv activated:

```powershell
python backend/app.py
```

You should see:

```
Server running on http://localhost:5000
 * Serving Flask app 'backend.app'
 * Debug mode: on
 * Running on all addresses (0.0.0.0)
 * Running on http://127.0.0.1:5000
 * Running on http://192.168.0.X:5000
 * Debugger is active!
```

Then open your browser to:
- **http://localhost:5000** or **http://127.0.0.1:5000**

You should see the frontend UI with a microphone icon and record button.

---

## Configuration (.env)

### Required Variables

| Variable | Example | Purpose |
|----------|---------|---------|
| `DEEPGRAM_API_KEY` | `e88555538...` | Deepgram REST API key for transcription |
| `GEMINI_API_KEY` | `AIza...` | Google Gemini API key (for NL→SQL and narration) |
| `GROK_API_KEY` | `gsk_...` | (optional) Grok API key as fallback LLM |
| `MURF_API_KEY` | `ap2_...` | Murf AI API key for text-to-speech |
| `DB_HOST` | `localhost` | MySQL server hostname or IP |
| `DB_USER` | `root` | MySQL username |
| `DB_PASSWORD` | `password123` | MySQL password |
| `DB_NAME` | `test` | MySQL database name |
| `PORT` | `5000` | (optional) Flask port (default 5000) |

---

## API Reference

### 1. GET `/api/health`

**Description:** Health check endpoint.

**Response (200 OK):**
```json
{"ok": true}
```

**Example (PowerShell):**
```powershell
Invoke-RestMethod -Uri http://localhost:5000/api/health -Method Get
```

---

### 2. POST `/api/transcribe`

**Description:** Transcribe audio file using Deepgram.

**Request:**
- Content-Type: `multipart/form-data`
- Field name: `audio`
- Value: binary audio file (WebM, MP3, WAV, etc.)

**Response (200 OK):**
```json
{
  "transcript": "Show me all products with price greater than 500"
}
```

**Response (400 Bad Request):**
```json
{"error": "No audio file uploaded (field name: audio)"}
```

**Response (500 Internal Server Error):**
```json
{"error": "Deepgram API error: ..."}
```

**Example (PowerShell with curl):**
```powershell
curl -X POST -F "audio=@C:\path\to\audio.webm" http://localhost:5000/api/transcribe
```

**Example (PowerShell with Invoke-RestMethod):**
```powershell
$audioPath = "C:\path\to\audio.webm"
$form = @{audio = Get-Item $audioPath}
Invoke-RestMethod -Uri http://localhost:5000/api/transcribe -Method Post -Form $form
```

---

### 3. POST `/api/query`

**Description:** Convert natural language to SQL and execute query on database. Returns SQL and rows (or DB error).

**Request:**
```json
{
  "text": "Show me all customers created in the last 30 days"
}
```

**Response (200 OK) — Success:**
```json
{
  "sql": "SELECT * FROM customers WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY) LIMIT 100;",
  "rows": [
    {"customer_id": 1, "name": "Alice", "created_at": "2024-11-15"},
    {"customer_id": 2, "name": "Bob", "created_at": "2024-11-20"}
  ]
}
```

**Response (200 OK) — DB Error (SQL generated but execution failed):**
```json
{
  "sql": "SELECT * FROM nonexistent_table;",
  "rows": [],
  "db_error": "Table 'your_db.nonexistent_table' doesn't exist"
}
```

**Response (400 Bad Request) — Missing text:**
```json
{"error": "Missing text in body"}
```

**Response (400 Bad Request) — API key not configured:**
```json
{"error": "Gemini API key not configured. Please add GEMINI_API_KEY to .env file"}
```

**Response (500 Internal Server Error) — SQL generation failed:**
```json
{"error": "LLM produced unsafe or non-SELECT SQL"}
```

**Example (PowerShell):**
```powershell
$body = @{text = "Show me all products with price > 100"} | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:5000/api/query -Method Post -Body $body -ContentType "application/json"
```

---

### 4. POST `/api/sql` (Full Orchestration Endpoint)

**⭐ This is the main endpoint for the complete flow:**
- NL → SQL (Gemini)
- SQL → Database Results
- Results → Natural Language Answer (Gemini)
- Answer → Audio via Murf TTS
- Returns: SQL, rows, answer text, and audio playback URL

**Request:**
```json
{
  "query": "What is the average order total for customers from New York?"
}
```

or

```json
{
  "text": "What is the average order total for customers from New York?"
}
```

**Response (200 OK) — Full Success:**
```json
{
  "sql": "SELECT AVG(total) FROM orders WHERE customer_id IN (SELECT customer_id FROM customers WHERE city = 'New York');",
  "rows": [{"AVG(total)": 1250.50}],
  "answerText": "The average order total for customers from New York is $1250.50.",
  "audioUrl": "http://localhost:5000/audio/murf_1701619200_12345.mp3"
}
```

**Response (200 OK) — DB Error (but SQL, answer, and audio still provided):**
```json
{
  "sql": "SELECT * FROM orders WHERE id = 99999;",
  "rows": [],
  "answerText": "No orders were found matching your query.",
  "audioUrl": "http://localhost:5000/audio/murf_1701619200_12346.mp3",
  "db_error": "Connection failed"
}
```

**Response (400 Bad Request) — Missing query text:**
```json
{"error": "Missing query text in body (field \"query\" or \"text\")"}
```

**Response (400 Bad Request) — Unsafe SQL generated:**
```json
{
  "error": "LLM produced unsafe or non-SELECT SQL",
  "sql": "DELETE FROM orders WHERE id = 1;"
}
```

**Response (500 Internal Server Error):**
```json
{"error": "Internal error description"}
```

**Example (PowerShell):**
```powershell
$body = @{query = "Show me the top 5 best-selling products"} | ConvertTo-Json
$response = Invoke-RestMethod -Uri http://localhost:5000/api/sql -Method Post -Body $body -ContentType "application/json"

# Display results
Write-Host "SQL Generated:" $response.sql
Write-Host "Rows Count:" $response.rows.Count
Write-Host "Answer:" $response.answerText
Write-Host "Audio URL:" $response.audioUrl
```

---

### 5. GET `/audio/<filename>`

**Description:** Serve a generated MP3 audio file from the backend/audio directory.

**Response (200 OK):** Binary MP3 audio data

**Response (404 Not Found):** File not found

**Example (PowerShell):**
```powershell
# Download audio file to your desktop
Invoke-WebRequest -Uri http://localhost:5000/audio/murf_1701619200_12345.mp3 -OutFile "C:\Users\YourUser\Desktop\answer.mp3"
```

---

### 6. GET `/`

**Description:** Serve the frontend UI (index.html).

**Response (200 OK):** HTML page with recorder, transcript, results table, and audio player

---

## Full End-to-End Flow

### Typical User Journey

**Scenario:** User wants to know "What are the top 5 products by revenue?"

#### Step 1: Browser Recording
- User navigates to **http://localhost:5000**
- Frontend loads `frontend/index.html` with record button
- User clicks **Record**, speaks: "What are the top 5 products by revenue?"
- User clicks **Stop** (or frontend auto-detects voice silence)

#### Step 2: Transcription
- Frontend uploads audio WAV/WebM to **POST /api/transcribe**
- Backend calls Deepgram REST API with the audio bytes
- Deepgram returns transcript: `"What are the top 5 products by revenue?"`
- Frontend displays transcript in UI

#### Step 3: NL→SQL Conversion & DB Query
- Frontend sends transcript to **POST /api/sql** with `{"query": "What are the top 5 products by revenue?"}`
- Backend builds "perfect prompt" with `backend/schema.sql` content
- Backend calls **Google Gemini** model with the prompt:
  ```
  You are an NL-to-SQL translation engine.
  Rules: Output ONLY raw SQL. No DROP/DELETE/UPDATE. SELECT only.
  Database Schema: [contents of backend/schema.sql]
  User Query: "What are the top 5 products by revenue?"
  SQL:
  ```
- Gemini responds: `SELECT product_id, SUM(quantity * price) as revenue FROM orders GROUP BY product_id ORDER BY revenue DESC LIMIT 5;`

#### Step 4: Query Safety & Execution
- Backend validates SQL:
  - Strips markdown fences (if any)
  - Checks for forbidden keywords (DROP, DELETE, UPDATE, etc.) — **REJECTS if found**
  - Ensures query starts with `SELECT` — **REJECTS if not**
- Backend connects to MySQL and executes the validated SQL
- Database returns rows: `[{product_id: 1, revenue: 50000}, {product_id: 2, revenue: 45000}, ...]`

#### Step 5: Narration (NL Answer)
- Backend calls Gemini again with the DB results and original user query:
  ```
  User asked: "What are the top 5 products by revenue?"
  Database result (JSON): [{product_id: 1, revenue: 50000}, ...]
  Return a concise natural language sentence answering the user's question. Output:
  ```
- Gemini responds: `"The top 5 products by revenue are Product 1 with $50,000, Product 2 with $45,000, Product 3 with $40,000, Product 4 with $35,000, and Product 5 with $30,000."`

#### Step 6: Text-to-Speech (Murf TTS)
- Backend calls **Murf AI TTS API** with the narration text:
  ```
  POST https://api.murf.ai/v1/speech/generate
  {
    "text": "The top 5 products by revenue are ...",
    "voiceId": "en-US-natalie"
  }
  ```
- Murf returns audio MP3 bytes
- Backend saves MP3 to `backend/audio/murf_<timestamp>_<pid>.mp3`

#### Step 7: Response & Audio Playback
- Backend returns to frontend:
  ```json
  {
    "sql": "SELECT product_id, SUM(...) FROM orders ... LIMIT 5;",
    "rows": [{product_id: 1, revenue: 50000}, ...],
    "answerText": "The top 5 products by revenue are ...",
    "audioUrl": "http://localhost:5000/audio/murf_1701619200_12345.mp3"
  }
  ```
- Frontend displays:
  - Generated SQL in a code block
  - Results in an HTML table
  - Natural language answer text
  - **Audio player** with the Murf MP3 URL
- User clicks **Play** and hears the synthesized voice reading the answer

---

## Example Requests & Responses

### Example 1: Simple Transcription

**Request (PowerShell):**
```powershell
$audioFile = "C:\Users\YourUser\Desktop\sample.webm"
$form = @{audio = Get-Item $audioFile}
$response = Invoke-RestMethod -Uri http://localhost:5000/api/transcribe -Method Post -Form $form
$response | ConvertTo-Json
```

**Response:**
```json
{
  "transcript": "Show me all customers from California"
}
```

---

### Example 2: Query with Database Results

**Request (PowerShell):**
```powershell
$body = @{text = "Show me all customers from California"} | ConvertTo-Json
$response = Invoke-RestMethod -Uri http://localhost:5000/api/query -Method Post `
  -Body $body -ContentType "application/json"
$response | ConvertTo-Json
```

**Response:**
```json
{
  "sql": "SELECT * FROM customers WHERE state = 'California' LIMIT 100;",
  "rows": [
    {"customer_id": 101, "name": "John Smith", "state": "California", "city": "Los Angeles"},
    {"customer_id": 102, "name": "Jane Doe", "state": "California", "city": "San Francisco"}
  ]
}
```

---

### Example 3: Full Orchestration (SQL + Narration + Audio)

**Request (PowerShell):**
```powershell
$body = @{query = "How many orders were placed in the last 7 days?"} | ConvertTo-Json
$response = Invoke-RestMethod -Uri http://localhost:5000/api/sql -Method Post `
  -Body $body -ContentType "application/json"
$response | ConvertTo-Json -Depth 3
```

**Response:**
```json
{
  "sql": "SELECT COUNT(*) as order_count FROM orders WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY);",
  "rows": [
    {"order_count": 42}
  ],
  "answerText": "There were 42 orders placed in the last 7 days.",
  "audioUrl": "http://localhost:5000/audio/murf_1701619256_8765.mp3"
}
```

Now the frontend can:
1. Display the SQL (for debugging/transparency)
2. Show the result (42 orders)
3. Display the narration: "There were 42 orders placed in the last 7 days."
4. Play the audio file at the audioUrl (user hears the answer spoken)

---

## Database & Schema

### Setting Up Your Schema

**Why it matters:** The Gemini model uses `backend/schema.sql` to constrain its outputs. If your schema is missing tables/columns, Gemini may **hallucinate** non-existent column names, causing SQL execution failures.

**Steps:**

1. **Edit `backend/schema.sql`** to match your actual database:

   ```sql
   -- Example: your actual schema
   CREATE TABLE IF NOT EXISTS customers (
       customer_id INT PRIMARY KEY AUTO_INCREMENT,
       name VARCHAR(255) NOT NULL,
       email VARCHAR(255),
       city VARCHAR(100),
       state VARCHAR(50),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );

   CREATE TABLE IF NOT EXISTS orders (
       order_id INT PRIMARY KEY AUTO_INCREMENT,
       customer_id INT NOT NULL,
       total DECIMAL(10, 2),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
   );

   CREATE TABLE IF NOT EXISTS products (
       product_id INT PRIMARY KEY AUTO_INCREMENT,
       name VARCHAR(255) NOT NULL,
       price DECIMAL(10, 2),
       category VARCHAR(100)
   );
   ```

2. **Create the database in MySQL:**

   ```powershell
   # Start MySQL in PowerShell
   mysql -u root -p
   ```

   ```sql
   mysql> CREATE DATABASE IF NOT EXISTS your_database_name;
   mysql> USE your_database_name;
   mysql> SOURCE c:\Users\Karthik\OneDrive\Desktop\NL to SQL\backend\schema.sql;
   mysql> SHOW TABLES;  -- verify
   ```

3. **Update `.env` with correct credentials:**

   ```env
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=your_database_name
   ```

**Testing your schema:**
- Start the server: `python backend/app.py`
- Call `/api/query` with a test query: `{"text": "Show me all customers"}`
- If you see results, the schema is correct
- If you see `db_error: "Table '...' doesn't exist"`, update `backend/schema.sql`

---

## Understanding the NL→SQL Prompt

The "perfect prompt" is the core of the NL→SQL system. Here's how it works:

### The Prompt Template

```
You are an NL-to-SQL translation engine for a MERN application. 
Convert the user's natural language request into a valid SQL query based on the database schema provided below.

Rules:
1. Output ONLY raw SQL — no backticks, no explanations.
2. The SQL must be syntactically correct for MySQL.
3. Do NOT hallucinate table or column names. Use only the schema provided.
4. If the user query is incomplete, make the best logical assumption.
5. NEVER modify or create new schema.
6. If filter values are missing, add sensible defaults (e.g., LIMIT 20).
7. Always protect against destructive queries: NO DROP, NO DELETE, NO UPDATE, SELECT ONLY.
8. Do not return comments or natural language.

Database Schema:
{schema}

Now convert the following natural language into SQL:
User Query: "{user_query}"
SQL:
```

### Key Features

| Feature | Purpose |
|---------|---------|
| **"Output ONLY raw SQL"** | Prevents Gemini from adding explanations or markdown |
| **"Do NOT hallucinate table/column names"** | Trains Gemini to use only provided schema |
| **"SELECT ONLY"** | Safety constraint to prevent destructive queries |
| **"Add sensible defaults"** | Prevents "infinite result" errors by adding LIMIT |
| **Schema is provided verbatim** | Gemini sees exact table/column names |

### Post-Processing Safety Checks

After Gemini generates SQL, the backend performs these checks:

1. **Strip markdown:** Remove ` ```sql ` fences if present
2. **Regex forbidden keywords:** Check for DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE (case-insensitive)
3. **Enforce SELECT:** Use regex to verify SQL starts with `SELECT`

**If any check fails → 400 error with message**

### Example Flow

**User says:** "Show me products cheaper than $50 in the electronics category"

**Prompt sent to Gemini:**
```
Database Schema:
CREATE TABLE products (
    product_id INT PRIMARY KEY,
    name VARCHAR(255),
    price DECIMAL(10,2),
    category VARCHAR(100)
);

Now convert the following natural language into SQL:
User Query: "Show me products cheaper than $50 in the electronics category"
SQL:
```

**Gemini outputs:**
```
SELECT * FROM products WHERE price < 50 AND category = 'electronics' LIMIT 100;
```

**Backend validates:**
- ✅ No markdown fences
- ✅ No forbidden keywords
- ✅ Starts with SELECT
- ✅ Ready to execute

**Backend executes on MySQL → returns results**

---

## Troubleshooting

### Issue: Server won't start / "Address already in use"

**Cause:** Another process is listening on port 5000

**Solution:**
```powershell
# Find the process using port 5000
netstat -ano | findstr :5000

# If PID 12345 is shown, kill it:
taskkill /PID 12345 /F

# Or change port in .env:
# PORT=5001
# Then restart: python backend/app.py
```

### Issue: `/api/health` returns "Unable to connect to the remote server"

**Cause:** Server is not running or not listening on the correct interface

**Solution:**
1. Ensure server is running and shows "Running on http://127.0.0.1:5000"
2. Try connecting from same machine: `Invoke-RestMethod -Uri http://127.0.0.1:5000/api/health -Method Get`
3. Check Windows Firewall isn't blocking port 5000
4. If using VPN, try `http://localhost:5000` instead of IP

### Issue: `/api/transcribe` returns 500 error

**Cause:** Deepgram API key invalid, network error, or audio format not supported

**Solution:**
1. Verify `DEEPGRAM_API_KEY` is set in `.env` and valid
2. Check terminal logs for Deepgram error message
3. Ensure audio file is in supported format (WebM, MP3, WAV)
4. Test Deepgram API directly:
   ```powershell
   $headers = @{'Authorization' = 'Token YOUR_DEEPGRAM_KEY'; 'Content-Type' = 'audio/webm'}
   Invoke-RestMethod -Uri 'https://api.deepgram.com/v1/listen?punctuate=true' `
     -Method Post -Headers $headers -InFile "C:\path\to\audio.webm"
   ```

### Issue: `/api/query` or `/api/sql` returns "Gemini API key not configured"

**Cause:** `GEMINI_API_KEY` not set or not loaded

**Solution:**
1. Verify `.env` contains `GEMINI_API_KEY=YOUR_KEY`
2. Restart the Flask server: `Ctrl+C` then `python backend/app.py`
3. After editing `.env`, the Flask dev server should auto-reload, but if not, restart manually

### Issue: SQL generated but execution fails with "Table 'X' doesn't exist"

**Cause:** Schema mismatch — Gemini used a table name that's not in your database

**Solution:**
1. Check your actual database tables: `SHOW TABLES;` in MySQL
2. Update `backend/schema.sql` to match
3. Restart Flask (so it reloads schema.sql)
4. Try the query again

### Issue: `/api/sql` returns generated SQL + rows but no audio (audioUrl is null)

**Cause:** Murf TTS call failed or `MURF_API_KEY` not set

**Solution:**
1. Verify `MURF_API_KEY` is set in `.env`
2. Check terminal logs for Murf error (e.g., "401 Unauthorized")
3. Verify Murf API key is valid and has sufficient credit/quota
4. Check that `backend/audio/` directory exists and is writable
5. For debugging, try calling Murf directly from PowerShell:
   ```powershell
   $headers = @{'Authorization' = 'Bearer YOUR_MURF_KEY'; 'Content-Type' = 'application/json'; 'Accept' = 'audio/mpeg'}
   $body = @{text = "Hello world"; voiceId = "en-US-natalie"} | ConvertTo-Json
   Invoke-RestMethod -Uri 'https://api.murf.ai/v1/speech/generate' `
     -Method Post -Headers $headers -Body $body -OutFile "test.mp3"
   ```

### Issue: Grok fallback not being used

**Cause:** `GROK_API_KEY` not set, or Gemini call succeeded (Grok is only tried if Gemini fails)

**Solution:**
1. Set `GROK_API_KEY` in `.env` to enable Grok as fallback
2. Grok will only be attempted if Gemini fails (e.g., rate limit, invalid key)
3. To force Grok testing, temporarily remove/invalidate `GEMINI_API_KEY` (not recommended for production)

### Issue: Microphone not working in browser

**Cause:** Browser permission denied, browser doesn't support MediaRecorder, or microphone not found

**Solution:**
1. Grant microphone permission when browser asks
2. Use Chrome, Edge, or Firefox (MediaRecorder support)
3. Check system Settings → Privacy & Security → Microphone (allow the browser)
4. Test with another browser or system to isolate hardware vs. software issue

### Issue: Audio playback not working in browser

**Cause:** Browser codec not supported, audio URL incorrect, or CORS issue

**Solution:**
1. Check browser console (F12 → Console tab) for errors
2. Verify audioUrl is a valid HTTP URL (e.g., `http://localhost:5000/audio/murf_...mp3`)
3. Test playback directly: open audioUrl in a new browser tab
4. Ensure Flask CORS is enabled (it is — `CORS(app)` in app.py)

---

## Security & Production Notes

### Critical Security Practices

1. **Never commit `.env` to Git**
   - `.env` contains API keys and database passwords
   - Use `.env.example` as a template (without secrets) and add to Git
   - Add `.env` to `.gitignore` (already done in this repo)

2. **API Key Rotation**
   - Rotate API keys regularly in production
   - If a key is exposed, regenerate it immediately in the service console
   - Use service-specific key management (e.g., AWS Secrets Manager for production)

3. **SQL Injection Protection**
   - The "perfect prompt" + regex checks provide defense-in-depth but are **not foolproof**
   - **In production, use parameterized queries** (though the current implementation uses NL→SQL, so parameterization happens in user language, not query construction)
   - Always validate generated SQL before execution
   - Run database with minimal required privileges (e.g., read-only user for query endpoint)

4. **Database Credentials**
   - Never use the root user for the application
   - Create a dedicated read-only MySQL user:
     ```sql
     CREATE USER 'app_readonly'@'localhost' IDENTIFIED BY 'strong_password';
     GRANT SELECT ON your_database.* TO 'app_readonly'@'localhost';
     FLUSH PRIVILEGES;
     ```
   - Use this limited user in `.env`

5. **HTTPS in Production**
   - The development server uses HTTP (insecure)
   - Deploy behind a reverse proxy (Nginx, Apache) with HTTPS/TLS
   - API keys and database credentials must be encrypted in transit

6. **CORS Configuration**
   - Currently, `CORS(app)` allows all origins (permissive for development)
   - In production, restrict to known frontend domain:
     ```python
     from flask_cors import CORS
     CORS(app, origins=["https://yourdomain.com"])
     ```

7. **Rate Limiting**
   - Consider adding rate limiting to prevent abuse:
     ```python
     from flask_limiter import Limiter
     limiter = Limiter(app, key_func=lambda: request.remote_addr)
     
     @app.route('/api/sql')
     @limiter.limit("10 per minute")
     def sql_flow():
         ...
     ```

8. **Logging & Monitoring**
   - Log all API calls (for audit trail)
   - Monitor for suspicious patterns (e.g., repeated failed Gemini calls)
   - Store logs securely (not in version control)

---

### Deployment (Production Checklist)

- [ ] All API keys stored securely (environment variables or secret management service)
- [ ] `.env` file is **not** in Git
- [ ] Database uses a read-only application user (not root)
- [ ] Flask debug mode disabled: `debug=False`
- [ ] Use production WSGI server (Gunicorn, uWSGI, etc.):
  ```bash
  # Install: pip install gunicorn
  # Run: gunicorn -w 4 -b 0.0.0.0:5000 backend.app:app
  ```
- [ ] HTTPS/TLS configured via reverse proxy (Nginx, Apache, or cloud load balancer)
- [ ] CORS restricted to known frontend domain
- [ ] Rate limiting enabled
- [ ] Logging configured and monitored
- [ ] Database backups enabled
- [ ] Error handling and 404/500 pages customized

---

## Quick Reference: Copy/Paste Commands

### Initial Setup
```powershell
cd "c:\Users\Karthik\OneDrive\Desktop\NL to SQL"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

### Start Server
```powershell
.\venv\Scripts\Activate.ps1
python backend/app.py
```

### Test Health
```powershell
Invoke-RestMethod -Uri http://localhost:5000/api/health -Method Get
```

### Test Transcribe
```powershell
$form = @{audio = Get-Item "C:\path\to\audio.webm"}
Invoke-RestMethod -Uri http://localhost:5000/api/transcribe -Method Post -Form $form
```

### Test Query (NL→SQL)
```powershell
$body = @{text = "Show me all customers"} | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:5000/api/query -Method Post -Body $body -ContentType "application/json"
```

### Test Full Flow (SQL + Narration + Audio)
```powershell
$body = @{query = "How many orders were placed today?"} | ConvertTo-Json
$response = Invoke-RestMethod -Uri http://localhost:5000/api/sql -Method Post -Body $body -ContentType "application/json"
$response | ConvertTo-Json -Depth 3
```

### Install Additional Packages (if needed)
```powershell
.\venv\Scripts\Activate.ps1
pip install package_name
```

### Deactivate Virtual Environment
```powershell
deactivate
```

---

## Project Statistics

| Metric | Value |
|--------|-------|
| **Backend Language** | Python 3.10+ |
| **Backend Framework** | Flask |
| **Frontend Type** | Static HTML + JavaScript (no build tools) |
| **Total Files** | 7 (app.py, schema.sql, index.html, .env, requirements.txt, README.md, .gitignore) |
| **Python Packages** | 6 (flask, flask-cors, requests, google-generativeai, mysql-connector-python, python-dotenv) |
| **External APIs** | 4 (Deepgram, Google Gemini, Grok, Murf AI) |
| **Database Supported** | MySQL (easily adaptable to SQLite or PostgreSQL) |
| **Lines of Backend Code** | ~340 (app.py) |
| **Lines of Frontend Code** | ~270 (index.html) |

---

## Feature Checklist

- [x] **Recording**: Browser MediaRecorder captures user voice
- [x] **Transcription**: Deepgram REST API converts audio to text
- [x] **NL→SQL**: Google Gemini with schema-aware "perfect prompt"
- [x] **SQL Safety**: Regex + keyword filtering (SELECT-only, no DROP/DELETE)
- [x] **Database Execution**: MySQL connector runs generated SQL
- [x] **Fallback LLM**: Grok as optional backup if Gemini fails
- [x] **Narration**: Gemini converts DB results back to natural language
- [x] **Text-to-Speech**: Murf AI TTS generates MP3 audio
- [x] **Audio Serving**: Flask `/audio/<filename>` endpoint serves MP3 files
- [x] **Frontend UI**: Single-page app with transcript, SQL, results table, audio player
- [x] **CORS Support**: Frontend and backend can run on different ports/domains
- [x] **Virtual Environment**: Full project runs inside Python venv (no global packages)
- [x] **Environment Config**: `.env` file for API keys and database credentials
- [x] **Error Handling**: Graceful failures with informative error messages
- [x] **Documentation**: Comprehensive README with examples

---

## What's Next?

Potential enhancements:

1. **Real-time Transcription**: Use Deepgram WebSocket API for live partial transcripts
2. **Voice Selection**: Allow user to choose Murf voice (en-US-thomas, en-US-amber, etc.)
3. **Query History**: Store and display previous NL→SQL queries and results
4. **Authentication**: Add user login/API token for production deployments
5. **Advanced Prompting**: A/B test different "perfect prompts" to improve SQL quality
6. **Export Results**: Add CSV/JSON export for database results
7. **Mobile App**: Wrap frontend in React Native or Flutter
8. **WebSocket Live Updates**: Real-time SQL execution progress and Murf TTS streaming
9. **Multi-language Support**: Extend Deepgram and Murf to other languages
10. **Custom Database**: Support PostgreSQL, MongoDB, or other databases

---

## Contact & Support

If you encounter issues:
1. Check the **[Troubleshooting](#troubleshooting)** section
2. Review terminal/Flask logs for error messages
3. Verify API keys are set and valid
4. Ensure MySQL is running and database exists
5. Test each endpoint in isolation (health → transcribe → query → sql)

---

**Last Updated:** December 2024  
**Project Location:** `c:\Users\Karthik\OneDrive\Desktop\NL to SQL`  
**Virtual Environment:** `venv/`
