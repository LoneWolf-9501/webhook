import sqlite3
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
DB_NAME = "whatsapp_logs.db"

# --- DATABASE SETUP ---
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS message_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                whatsapp_msg_id TEXT,
                recipient_id TEXT,
                status TEXT,
                error_code TEXT,
                error_details TEXT,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

init_db()

# --- HELPER: SAVE TO DB ---
def save_status_to_db(msg_id, recipient, status, err_code="N/A", err_details="N/A"):
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO message_status (whatsapp_msg_id, recipient_id, status, error_code, error_details)
                VALUES (?, ?, ?, ?, ?)
            ''', (msg_id, recipient, status, err_code, err_details))
            print(f"[DB SAVED] {status} for {recipient}")
    except Exception as e:
        print(f"[DB ERROR] {e}")

# --- WEBHOOK VERIFICATION ---
@app.route('/webhook', methods=['GET'])
def verify():
    # Replace with your actual Verify Token from Meta Dashboard
    VERIFY_TOKEN = "XOvPVPoOBznpubYbYXL9Fo3dsJ356F9k" 
    
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    print(f'mode - {mode}')
    print(f'token - {token}')
    print(f'challenge - {challenge}')

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

# --- WEBHOOK LISTENER ---
@app.route('/webhook', methods=['POST'])
def webhook():
    print("POST HIT")
    data = request.json
    try:
        if 'entry' in data:
            changes = data['entry'][0]['changes'][0]['value']
            
            # Handle Status Updates (Sent, Delivered, Failed)
            if 'statuses' in changes:
                for status_update in changes['statuses']:
                    msg_id = status_update.get('id')
                    recipient = status_update.get('recipient_id')
                    status = status_update.get('status')
                    
                    err_code = "N/A"
                    err_details = "N/A"

                    if status == 'failed':
                        errors = status_update.get('errors', [])
                        if errors:
                            err_code = str(errors[0].get('code'))
                            err_details = errors[0].get('error_data', {}).get('details', errors[0].get('title'))

                    save_status_to_db(msg_id, recipient, status, err_code, err_details)

    except Exception as e:
        print(f"Error processing webhook: {e}")

    return jsonify({"status": "received"}), 200

# --- NEW: HTML LOG VIEWER ---
@app.route('/logs', methods=['GET'])
def view_logs():
    """Fetches logs from SQLite and renders the HTML template."""
    logs = []
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            # Order by ID descending to see newest logs first
            cursor.execute('SELECT * FROM message_status ORDER BY id DESC LIMIT 50')
            logs = cursor.fetchall()
    except Exception as e:
        print(f"Error fetching logs: {e}")

    # This looks for 'logs.html' inside the 'templates' folder
    return render_template('logs.html', logs=logs)

if __name__ == '__main__':
    app.run(port=5000, debug=True)