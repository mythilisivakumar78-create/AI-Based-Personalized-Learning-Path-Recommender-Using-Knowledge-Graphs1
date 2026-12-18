
import os
import sqlite3
from flask import Flask, request, redirect, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "learning123")

DATABASE = "learning.db"

# Knowledge Graph
knowledge_graph = {
    "Python": [],
    "Data Structures": ["Python"],
    "Statistics": ["Python"],
    "Pandas": ["Python"],
    "Machine Learning": ["Data Structures", "Statistics", "Pandas"],
    "Deep Learning": ["Machine Learning"],
    "Knowledge Graphs": ["Python", "Data Structures"],
    "Artificial Intelligence": ["Machine Learning", "Knowledge Graphs"]
}

# Database
def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            completed TEXT DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()


# Recommendation System
def recommend(completed):
    result = []

    for topic, prerequisites in knowledge_graph.items():
        if topic not in completed:
            if all(p in completed for p in prerequisites):
                result.append(topic)

    return result


HTML = """
<!DOCTYPE html>
<html>
<head>
<title>AI Learning Recommender</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {
    font-family: Arial;
    background: #eef2ff;
    padding: 20px;
}
.container {
    max-width: 650px;
    margin: auto;
    background: white;
    padding: 25px;
    border-radius: 12px;
}
h1 { color: #4338ca; }
input, select, button {
    width: 100%;
    padding: 12px;
    margin: 10px 0;
    box-sizing: border-box;
}
button {
    background: #4338ca;
    color: white;
    border: none;
    border-radius: 6px;
}
.topic {
    background: #e0e7ff;
    padding: 12px;
    margin: 8px 0;
    border-radius: 6px;
}
a { color: #4338ca; }
</style>
</head>
<body>
<div class="container">

<h1>AI Learning Path Recommender</h1>
<p>Personalized Learning Using Knowledge Graphs</p>

{% if page == 'register' %}
<h2>Student Registration</h2>
<form method="POST">
<input name="username" placeholder="Username" required>
<input name="password" type="password" placeholder="Password" required>
<button>Register</button>
</form>
<a href="/login">Already have an account? Login</a>

{% elif page == 'login' %}
<h2>Student Login</h2>
<form method="POST">
<input name="username" placeholder="Username" required>
<input name="password" type="password" placeholder="Password" required>
<button>Login</button>
</form>
<a href="/register">Create New Account</a>

{% elif page == 'dashboard' %}
<h2>Welcome {{ username }}!</h2>

<h3>Completed Topics</h3>
{% for t in completed %}
<div class="topic">✓ {{ t }}</div>
{% else %}
<p>No topics completed yet.</p>
{% endfor %}

<h3>Recommended Learning Path</h3>
{% for t in recommendations %}
<div class="topic">⭐ {{ t }}</div>
{% else %}
<p>No new recommendations.</p>
{% endfor %}

<h3>Update Progress</h3>
<form method="POST" action="/update">
<select name="topic">
{% for t in topics %}
<option value="{{ t }}">{{ t }}</option>
{% endfor %}
</select>
<button>Complete Topic</button>
</form>

<h3>Knowledge Graph</h3>
{% for t, p in graph.items() %}
<div class="topic">
<b>{{ t }}</b><br>
Prerequisites: {{ p|join(', ') if p else 'None' }}
</div>
{% endfor %}

<a href="/logout">Logout</a>
{% endif %}

</div>
</body>
</html>
"""


@app.route("/")
def home():
    return redirect("/dashboard" if "user" in session else "/login")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if len(username) < 3 or len(password) < 6:
            return "Username must have 3 characters and password 6 characters."

        conn = sqlite3.connect(DATABASE)

        try:
            conn.execute(
                "INSERT INTO users(username,password) VALUES (?,?)",
                (username, generate_password_hash(password))
            )
            conn.commit()
            session["user"] = username
            return redirect("/dashboard")
        except sqlite3.IntegrityError:
            return "Username already exists. Please login."
        finally:
            conn.close()

    return render_template_string(HTML, page="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        user = conn.execute(
            "SELECT password FROM users WHERE username=?",
            (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user[0], password):
            session["user"] = username
            return redirect("/dashboard")

        return "Invalid username or password."

    return render_template_string(HTML, page="login")


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect(DATABASE)
    user = conn.execute(
        "SELECT completed FROM users WHERE username=?",
        (session["user"],)
    ).fetchone()
    conn.close()

    completed = user[0].split("|") if user and user[0] else []
    recommendations = recommend(completed)

    return render_template_string(
        HTML,
        page="dashboard",
        username=session["user"],
        completed=completed,
        recommendations=recommendations,
        topics=list(knowledge_graph.keys()),
        graph=knowledge_graph
    )


@app.route("/update", methods=["POST"])
def update():
    if "user" not in session:
        return redirect("/login")

    topic = request.form.get("topic")

    if topic not in knowledge_graph:
        return redirect("/dashboard")

    conn = sqlite3.connect(DATABASE)
    user = conn.execute(
        "SELECT completed FROM users WHERE username=?",
        (session["user"],)
    ).fetchone()

    completed = user[0].split("|") if user and user[0] else []

    if topic not in completed:
        completed.append(topic)

    conn.execute(
        "UPDATE users SET completed=? WHERE username=?",
        ("|".join(completed), session["user"])
    )

    conn.commit()
    conn.close()

    return redirect("/dashboard")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
