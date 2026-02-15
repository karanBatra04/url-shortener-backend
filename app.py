from flask import Flask, request, jsonify, redirect
import sqlite3
import string
import random

app = Flask(__name__)

# ================= DATABASE =================

def get_db_connection():
    conn = sqlite3.connect("urls.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_table():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            short_code TEXT PRIMARY KEY,
            long_url TEXT NOT NULL,
            clicks INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

# IMPORTANT: create table at startup
create_table()

# ================= LOGIC =================

def generate_short_code():
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(6))

# ================= ROUTES =================

@app.route("/shorten", methods=["POST"])
def shorten_url():
    data = request.get_json()
    long_url = data.get("url")

    if not long_url:
        return jsonify({"error": "URL is required"}), 400

    short_code = generate_short_code()

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO urls (short_code, long_url) VALUES (?, ?)",
        (short_code, long_url)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "short_url": f"http://127.0.0.1:8000/{short_code}"
    })

@app.route("/<short_code>")
def redirect_url(short_code):
    conn = get_db_connection()
    result = conn.execute(
        "SELECT long_url FROM urls WHERE short_code = ?",
        (short_code,)
    ).fetchone()

    if result:
        conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?",
            (short_code,)
        )
        conn.commit()
        conn.close()
        return redirect(result["long_url"])
    else:
        conn.close()
        return "Invalid short URL", 404

@app.route("/stats/<short_code>")
def stats(short_code):
    conn = get_db_connection()
    result = conn.execute(
        "SELECT long_url, clicks FROM urls WHERE short_code = ?",
        (short_code,)
    ).fetchone()
    conn.close()

    if result:
        return jsonify({
            "long_url": result["long_url"],
            "clicks": result["clicks"]
        })
    else:
        return jsonify({"error": "Invalid short code"}), 404

# ================= SERVER =================

if __name__ == "__main__":
    app.run(port=8000, debug=False)
