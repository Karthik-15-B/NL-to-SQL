import os
import re
import time
import sqlite3
import json
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
from dotenv import load_dotenv

# Load .env from project root
env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(env_path)

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)

# SQLite database path
DB_PATH = os.path.join(os.path.dirname(__file__), 'transactions.db')

# Load schema from file
SCHEMA_TEXT = '[TABLES & COLUMNS]'
schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
if os.path.exists(schema_path):
    with open(schema_path, 'r') as f:
        SCHEMA_TEXT = f.read()

# Perfect prompt for NL to SQL conversion
PERFECT_PROMPT = """You are an NL-to-SQL translation engine. Convert the user's natural language request into a valid SQL query based on the database schema provided below.

Rules:
1. Output ONLY raw SQL — no backticks, no explanations, no markdown.
2. The SQL must be syntactically correct for SQLite.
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
SQL:"""


def get_db_connection():
    """Get SQLite database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    return conn


def init_db():
    """Initialize database with schema if tables don't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create transactions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            beneficiary TEXT NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL,
            time TEXT,
            method TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            price REAL,
            category TEXT,
            stock INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create customers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            total REAL,
            status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    ''')
    
    # Create order_items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            price REAL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"[OK] Database initialized at {DB_PATH}")


def call_groq_llm(prompt: str, max_tokens: int = 1024) -> str:
    """Call Groq LLM API. Uses the OpenAI-compatible endpoint."""
    api_key = os.getenv('GROK_API_KEY')  # Actually Groq key (gsk_*)
    if not api_key:
        raise ValueError('GROK_API_KEY (Groq) not configured')
    
    # Groq uses OpenAI-compatible API format
    url = 'https://api.groq.com/openai/v1/chat/completions'
    
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'model': 'llama-3.3-70b-versatile',  # Groq's fast LLM model
        'messages': [
            {'role': 'user', 'content': prompt}
        ],
        'max_tokens': max_tokens,
        'temperature': 0.1  # Low temperature for deterministic SQL output
    }
    
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    
    data = response.json()
    
    # Extract content from OpenAI-compatible response format
    if 'choices' in data and len(data['choices']) > 0:
        return data['choices'][0]['message']['content'].strip()
    
    raise ValueError(f"Unexpected Groq response format: {data}")


def call_deepgram(audio_data: bytes, content_type: str) -> str:
    """Transcribe audio using Deepgram API."""
    api_key = os.getenv('DEEPGRAM_API_KEY')
    if not api_key:
        raise ValueError('DEEPGRAM_API_KEY not configured')
    
    url = 'https://api.deepgram.com/v1/listen?punctuate=true&model=nova-2'
    
    headers = {
        'Authorization': f'Token {api_key}',
        'Content-Type': content_type
    }
    
    response = requests.post(url, headers=headers, data=audio_data, timeout=60)
    response.raise_for_status()
    
    result = response.json()
    transcript = (result.get('results', {})
                       .get('channels', [{}])[0]
                       .get('alternatives', [{}])[0]
                       .get('transcript', ''))
    return transcript


def call_murf_tts(text: str) -> dict:
    """Generate speech using Murf AI TTS API. Returns { file, path }."""
    api_key = os.getenv('MURF_API_KEY')
    if not api_key:
        raise ValueError('MURF_API_KEY not configured')
    
    # Murf AI API endpoint
    url = 'https://api.murf.ai/v1/speech/generate'
    
    headers = {
        'api-key': api_key,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    payload = {
        'text': text,
        'voiceId': 'en-US-natalie',
        'style': 'Conversational',
        'format': 'MP3',
        'sampleRate': 24000
    }
    
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    
    result = response.json()
    
    # Murf returns audio URL or base64 data
    audio_url = result.get('audioFile') or result.get('audioUrl') or result.get('url')
    
    if audio_url:
        # Download the audio file
        audio_response = requests.get(audio_url, timeout=30)
        audio_response.raise_for_status()
        audio_data = audio_response.content
    elif result.get('audioContent'):
        # Base64 encoded audio
        import base64
        audio_data = base64.b64decode(result['audioContent'])
    else:
        raise ValueError(f"No audio in Murf response: {result}")
    
    # Save to file
    timestamp = int(time.time())
    filename = f"murf_{timestamp}_{os.getpid()}.mp3"
    audio_dir = Path(__file__).parent / 'audio'
    audio_dir.mkdir(parents=True, exist_ok=True)
    filepath = audio_dir / filename
    
    with open(filepath, 'wb') as f:
        f.write(audio_data)
    
    return {'file': filename, 'path': str(filepath)}


def nl_to_sql(user_text: str) -> str:
    """Convert natural language to SQL using Groq LLM."""
    prompt = PERFECT_PROMPT.format(schema=SCHEMA_TEXT, user_query=user_text)
    
    sql = call_groq_llm(prompt)
    
    # Remove markdown code blocks if present
    if sql.startswith('```'):
        sql = re.sub(r'^```(?:sql)?\n?', '', sql)
        sql = re.sub(r'\n?```$', '', sql)
    sql = sql.strip()
    
    # Safety check: only allow SELECT queries
    forbidden = re.compile(r'\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE)\b', re.IGNORECASE)
    if forbidden.search(sql):
        raise ValueError('Generated SQL contains forbidden statements')
    
    if not re.match(r'^\s*SELECT\b', sql, re.IGNORECASE):
        raise ValueError('LLM did not produce a SELECT statement')
    
    return sql


# ============== ROUTES ==============

@app.route('/')
def serve_frontend():
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/transactions')
def serve_transactions_page():
    return send_from_directory(app.static_folder, 'transactions.html')


@app.route('/api/health')
def health():
    return jsonify({'ok': True, 'database': 'sqlite', 'llm': 'groq'})


@app.route('/api/transcribe', methods=['POST'])
def transcribe():
    """Transcribe audio using Deepgram."""
    try:
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file uploaded (field name: audio)'}), 400
        
        audio_file = request.files['audio']
        audio_data = audio_file.read()
        content_type = audio_file.content_type or 'audio/webm'
        
        transcript = call_deepgram(audio_data, content_type)
        return jsonify({'transcript': transcript})
    
    except Exception as e:
        print(f"Transcribe error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/add-transaction', methods=['POST'])
def add_transaction():
    """Add a new transaction to the database."""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('beneficiary'):
            return jsonify({'error': 'Beneficiary name is required'}), 400
        if data.get('amount') is None:
            return jsonify({'error': 'Amount is required'}), 400
        if not data.get('date'):
            return jsonify({'error': 'Date is required'}), 400
        
        beneficiary = str(data['beneficiary']).strip()
        amount = float(data['amount'])
        date = data['date']
        time_val = data.get('time') or None
        method = str(data.get('method', '')).strip() or None
        notes = str(data.get('notes', '')).strip() or None
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO transactions (beneficiary, amount, date, time, method, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (beneficiary, amount, date, time_val, method, notes))
        
        conn.commit()
        transaction_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'status': 'success',
            'message': 'Transaction added successfully',
            'transaction_id': transaction_id
        })
    
    except Exception as e:
        print(f"Add transaction error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get all transactions (most recent first)."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, beneficiary, amount, date, time, method, notes, created_at
            FROM transactions
            ORDER BY date DESC, time DESC, id DESC
            LIMIT 100
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        transactions = [dict(row) for row in rows]
        return jsonify({'transactions': transactions})
    
    except Exception as e:
        print(f"Get transactions error: {e}")
        return jsonify({'error': str(e), 'transactions': []}), 500


@app.route('/api/query', methods=['POST'])
def query():
    """Convert NL to SQL and execute query."""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({'error': 'Missing text in body'}), 400
        
        sql = nl_to_sql(text)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            conn.close()
            
            rows = [dict(row) for row in rows]
        except sqlite3.Error as db_err:
            return jsonify({'sql': sql, 'rows': [], 'db_error': str(db_err)})
        
        return jsonify({'sql': sql, 'rows': rows})
    
    except Exception as e:
        print(f"Query error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/sql', methods=['POST'])
def sql_flow():
    """Full flow: NL -> SQL -> DB -> Narration -> Murf TTS -> Audio URL"""
    try:
        data = request.get_json() or {}
        user_query = (data.get('query') or data.get('text') or '').strip()
        
        if not user_query:
            return jsonify({'error': 'Missing query text in body'}), 400

        # 1) NL -> SQL
        sql = nl_to_sql(user_query)

        # 2) Execute SQL
        rows = []
        db_error = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            conn.close()
            rows = [dict(row) for row in rows]
        except Exception as e:
            db_error = str(e)

        # 3) Generate natural language answer using Grok
        narration_prompt = f"""User asked: "{user_query}"
Database result (JSON): {json.dumps(rows)}

Based on the database results, provide a concise natural language answer to the user's question. 
If no results were found, say so politely. Keep the response brief and conversational."""
        
        try:
            answer_text = call_groq_llm(narration_prompt, max_tokens=256)
        except Exception as e:
            answer_text = f"I found {len(rows)} results but couldn't generate a summary."
            print(f"Narration error: {e}")

        # 4) Generate audio using Murf TTS
        audio_url = None
        try:
            murf_result = call_murf_tts(answer_text)
            audio_url = f"{request.scheme}://{request.host}/audio/{murf_result['file']}"
        except Exception as e:
            print(f"Murf TTS error: {e}")

        response = {
            'sql': sql,
            'rows': rows,
            'answerText': answer_text,
            'audioUrl': audio_url
        }
        
        if db_error:
            response['db_error'] = db_error

        return jsonify(response)

    except Exception as e:
        print(f"/api/sql error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/audio/<path:filename>')
def serve_audio(filename):
    audio_dir = os.path.join(os.path.dirname(__file__), 'audio')
    return send_from_directory(audio_dir, filename)


# Initialize database on startup
init_db()


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    print(f'[SERVER] Running on http://localhost:{port}')
    print(f'[DB] Database: {DB_PATH}')
    print(f'[LLM] Groq (llama-3.3-70b-versatile)')
    print(f'[STT] Transcription: Deepgram')
    print(f'[TTS] Murf AI')
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
