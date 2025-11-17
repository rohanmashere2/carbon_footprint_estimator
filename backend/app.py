import os, json, sqlite3, traceback, logging
from flask import (
    Flask, request, jsonify, render_template,
    redirect, url_for, session, send_file, flash, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
import joblib, pandas as pd

from api_helpers import (
    breakdown_heuristic, generate_suggestions,
    compute_lifestyle_score, benchmark,
    offset_calculator, detailed_breakdown_percentages
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "app.db")
MODEL_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "models", "carbon_model.pkl"))

# Reports folder (project root)
REPORT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "reports"))
os.makedirs(REPORT_DIR, exist_ok=True)

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "..", "templates"),
    static_folder=os.path.join(BASE_DIR, "..", "static")
)
app.secret_key = "supersecret"
CORS(app)

# Load ML Model
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError("Model missing at: " + MODEL_PATH)
model = joblib.load(MODEL_PATH)


# ============= DATABASE ==============
def db_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ============= HOME ==============
@app.route("/")
def home():
    return redirect(url_for("login_page"))


# ============= REGISTER (HTML PAGE) ==============
@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        display = request.form.get("display_name")
        email = request.form.get("email")

        conn = db_conn(); c = conn.cursor()
        try:
            c.execute("""
                INSERT INTO users (username,password_hash,display_name,email)
                VALUES (?,?,?,?)
            """, (username, generate_password_hash(password), display, email))
            conn.commit()
            flash("Account created!", "success")
            return redirect("/login")

        except Exception as e:
            flash(str(e), "danger")

        finally:
            conn.close()

    return render_template("register.html")


# ============= LOGIN (HTML PAGE) ==============
@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = db_conn(); c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["name"] = user["display_name"]
            return redirect("/dashboard")
        else:
            flash("Invalid username or password", "danger")

    return render_template("login.html")


# ============= LOGOUT ==============
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ============= DASHBOARD (HTML PAGE) ==============
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    result = None

    if request.method == "POST":
        form = dict(request.form)
        form["Cooking_With"] = request.form.getlist("Cooking_With")
        form["Recycling"] = request.form.getlist("Recycling")

        # ML Prediction
        from api_helpers import preprocess_input
        df = preprocess_input(form)
        pred = float(model.predict(df)[0])

        breakdown = breakdown_heuristic(form)
        suggestions = generate_suggestions(form, breakdown)
        score = compute_lifestyle_score(form, breakdown)

        result = {
            "total_ml": pred,
            "breakdown": breakdown,
            "suggestions": suggestions,
            "score": score
        }

        # Save to DB
        conn = db_conn(); c = conn.cursor()
        c.execute("INSERT INTO history (user_id,payload,result_json) VALUES (?,?,?)",
                  (session["user_id"], json.dumps(form), json.dumps(result)))
        conn.commit(); conn.close()

    return render_template("dashboard.html", user=session["name"], result=result)


# ============= PROFILE (HTML PAGE) ==============
@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect("/login")

    conn = db_conn(); c = conn.cursor()
    c.execute("SELECT * FROM history WHERE user_id=? ORDER BY timestamp DESC",
              (session["user_id"],))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()

    for r in rows:
        try:
            r["result_json"] = json.loads(r["result_json"])
        except:
            pass

    return render_template("profile.html", history=rows, user=session["name"])


# ============= JSON API: REGISTER ==============
@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json()
    username = data["username"]
    password = data["password"]
    display = data.get("display_name", username)
    email = data.get("email", "")

    conn = db_conn(); c = conn.cursor()
    c.execute("SELECT id FROM users WHERE username=?", (username,))
    if c.fetchone():
        return jsonify({"success": False, "message": "Username already exists"}), 409

    c.execute("""
        INSERT INTO users (username,password_hash,display_name,email)
        VALUES (?,?,?,?)
    """, (username, generate_password_hash(password), display, email))

    conn.commit(); conn.close()
    return jsonify({"success": True})


# ============= JSON API: LOGIN ==============
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()
    username = data["username"]
    password = data["password"]

    conn = db_conn(); c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        return jsonify({
            "success": True,
            "user_id": user["id"],
            "name": user["display_name"]
        })
    return jsonify({"success": False, "message": "Invalid username or password"}), 401


# ============= JSON API: HISTORY ==============
@app.route("/history/<int:user_id>", methods=["GET"])
def api_history(user_id):
    conn = db_conn(); c = conn.cursor()
    c.execute("SELECT timestamp, result_json FROM history WHERE user_id=? ORDER BY timestamp DESC", (user_id,))
    rows = c.fetchall()
    conn.close()

    output = []
    for r in rows:
        output.append({
            "timestamp": r["timestamp"],
            "result_json": json.loads(r["result_json"])
        })

    return jsonify(output)


# ============= JSON API: PREDICT ==============
@app.route("/api/predict", methods=["POST"])
def api_predict():
    from api_helpers import preprocess_input

    payload = request.get_json()
    df = preprocess_input(payload)
    pred = float(model.predict(df)[0])

    breakdown = breakdown_heuristic(payload)
    suggestions = generate_suggestions(payload, breakdown)
    score = compute_lifestyle_score(payload, breakdown)

    if "user_id" in payload:
        conn = db_conn(); c = conn.cursor()
        c.execute("INSERT INTO history (user_id,payload,result_json) VALUES (?,?,?)",
                  (payload["user_id"], json.dumps(payload),
                   json.dumps({"total_ml": pred, "breakdown": breakdown, "suggestions": suggestions, "score": score})))
        conn.commit(); conn.close()

    return jsonify({
        "total_ml": pred,
        "breakdown": breakdown,
        "suggestions": suggestions,
        "score": score
    })


# ============= WHAT-IF ==============
@app.route("/api/what_if", methods=["POST"])
def api_what_if():
    data = request.get_json()
    base = data["base"]
    scenarios = data["scenarios"]

    from api_helpers import preprocess_input

    base_df = preprocess_input(base)
    before = float(model.predict(base_df)[0])

    results = []
    for sc in scenarios:
        changed = {**base, **sc}
        df = preprocess_input(changed)
        after = float(model.predict(df)[0])
        results.append({
            "scenario": sc,
            "before": before,
            "after": after,
            "reduction": before - after
        })

    return jsonify({"base": before, "scenarios": results})


# ============= BENCHMARK ==============
@app.route("/benchmark", methods=["POST"])
def api_bench():
    data = request.get_json()
    total = data["total_ml"]
    return jsonify(benchmark(total))


# ============= OFFSET ==============
@app.route("/offset", methods=["POST"])
def api_offset_calc():
    data = request.get_json()
    total = data["total_ml"]
    return jsonify(offset_calculator(total))


# ============= RUN APP ==============
if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        from db_init import init_db
        init_db()

    app.run(host="0.0.0.0", port=5000, debug=True)
