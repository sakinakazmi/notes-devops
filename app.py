import os
import socket
import time

import psycopg2
from flask import Flask, request, redirect, render_template_string, jsonify

app = Flask(__name__)

DB = dict(
    host=os.getenv("DB_HOST", "db"),
    dbname=os.getenv("DB_NAME", "notesdb"),
    user=os.getenv("DB_USER", "notes"),
    password=os.getenv("DB_PASSWORD", "notes_pass"),
    connect_timeout=3,
)


def read_response_delay():
    """Seconds the home page waits before responding (the RESPONSE_DELAY file)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "RESPONSE_DELAY")
    try:
        with open(path) as f:
            return max(0.0, float(f.read().strip()))
    except (OSError, ValueError):
        return 0.0


RESPONSE_DELAY = read_response_delay()

PAGE = """
<!doctype html>
<title>Notes App</title>
<style>
  body{font-family:Arial,sans-serif;max-width:640px;margin:40px auto;padding:0 16px}
  input[type=text]{width:70%;padding:8px} button{padding:8px 14px}
  li{margin:6px 0}
</style>
<h1>Notes App</h1>
<p>Student: <b>Sakina Abbas</b> | FA23-BDS-055 | Environment: <b>{{ env }}</b></p>
<p><small>Served by pod <b>{{ pod }}</b> on node <b>{{ node }}</b> | Response delay: {{ delay }} s</small></p>
<form method="post" action="/add">
  <input type="text" name="content" placeholder="Write a note" required>
  <button type="submit">Add</button>
</form>
<h3>Saved notes ({{ notes|length }})</h3>
<ul>{% for n in notes %}<li class="note"><span class="note-text">{{ n[1] }}</span> <small>({{ n[2] }})</small>
  <form method="post" action="/delete/{{ n[0] }}" style="display:inline"><button type="submit" class="delete">Delete</button></form></li>{% endfor %}</ul>
"""


def get_conn(retries=1):
    for attempt in range(1, retries + 1):
        try:
            return psycopg2.connect(**DB)
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            time.sleep(2)


def init_db():
    conn = get_conn(retries=30)
    with conn, conn.cursor() as cur:
        # Several pods can start together; the lock lets one create the table at a time.
        cur.execute("SELECT pg_advisory_xact_lock(1)")
        cur.execute(
            "CREATE TABLE IF NOT EXISTS notes ("
            "id SERIAL PRIMARY KEY, content TEXT NOT NULL, "
            "created_at TIMESTAMP DEFAULT NOW())"
        )
    conn.close()


@app.errorhandler(psycopg2.OperationalError)
def database_down(error):
    return "The database is not reachable right now.", 503


@app.route("/")
def index():
    time.sleep(RESPONSE_DELAY)
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("SELECT id, content, to_char(created_at,'YYYY-MM-DD HH24:MI') "
                    "FROM notes ORDER BY id DESC")
        notes = cur.fetchall()
    conn.close()
    return render_template_string(
        PAGE,
        notes=notes,
        env=os.getenv("APP_ENV", "Part I"),
        pod=socket.gethostname(),
        node=os.getenv("NODE_NAME", "local"),
        delay=RESPONSE_DELAY,
    )


@app.route("/add", methods=["POST"])
def add():
    content = request.form.get("content", "").strip()
    if content:
        conn = get_conn()
        with conn, conn.cursor() as cur:
            cur.execute("INSERT INTO notes (content) VALUES (%s)", (content,))
        conn.close()
    return redirect("/")


@app.route("/delete/<int:note_id>", methods=["POST"])
def delete(note_id):
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    conn.close()
    return redirect("/")


@app.route("/live")
def live():
    return "ok"


@app.route("/health")
def health():
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM notes")
        count = cur.fetchone()[0]
    conn.close()
    return jsonify({"status": "ok", "database": "connected", "notes": count})


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
