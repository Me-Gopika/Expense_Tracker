from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "supersecretkey"


# -----------------------------
# Initialize Database
# -----------------------------
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    amount REAL,
                    category TEXT)''')

    conn.commit()
    conn.close()


init_db()


# -----------------------------
# Home
# -----------------------------
@app.route("/")
def home():
    return redirect("/login")


# -----------------------------
# Register
# -----------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            flash("Registration successful! Please login.", "success")
        except:
            conn.close()
            flash("Username already exists!", "danger")
            return redirect("/register")

        conn.close()
        return redirect("/login")

    return render_template("register.html")


# -----------------------------
# Login
# -----------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session["user_id"] = user[0]
            flash("Login successful!", "success")
            return redirect("/dashboard")
        else:
            flash("Invalid username or password", "danger")

    return render_template("login.html")


# -----------------------------
# Dashboard
# -----------------------------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Add Expense
    if request.method == "POST":
        amount = request.form["amount"]
        category = request.form["category"]

        c.execute(
            "INSERT INTO expenses (user_id, amount, category) VALUES (?, ?, ?)",
            (session["user_id"], amount, category)
        )
        conn.commit()

        return redirect("/dashboard")

    # Get Expenses
    c.execute("SELECT * FROM expenses WHERE user_id=?", (session["user_id"],))
    expenses = c.fetchall()

    # Calculate Total
    total = sum([expense[2] for expense in expenses])

    # Category Data for Chart
    category_data = {}
    for expense in expenses:
        category = expense[3]
        amount = expense[2]
        category_data[category] = category_data.get(category, 0) + amount

    conn.close()

    return render_template(
        "dashboard.html",
        expenses=expenses,
        total=total,
        category_data=category_data
    )
#analytics
@app.route("/analytics")
def analytics():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM expenses WHERE user_id=?", (session["user_id"],))
    expenses = c.fetchall()

    category_data = {}
    for expense in expenses:
        category = expense[3]
        amount = expense[2]
        category_data[category] = category_data.get(category, 0) + amount

    conn.close()

    return render_template(
        "analytics.html",
        category_data=category_data
    )

#profile
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Get current user info
    c.execute("SELECT username FROM users WHERE id=?", (session["user_id"],))
    user = c.fetchone()

    conn.close()

    return render_template("profile.html", username=user[0])

    # Add expense
    if request.method == "POST":
        amount = request.form["amount"]
        category = request.form["category"]

        c.execute("INSERT INTO expenses (user_id, amount, category) VALUES (?, ?, ?)",
                  (session["user_id"], amount, category))
        conn.commit()
        flash("Expense added successfully!", "success")

    # Get all expenses
    c.execute("SELECT * FROM expenses WHERE user_id=?", (session["user_id"],))
    expenses = c.fetchall()

    # Total calculation
    total = sum([expense[2] for expense in expenses])

    # Category-wise analytics
    category_data = {}
    for expense in expenses:
        category = expense[3]
        amount = expense[2]
        category_data[category] = category_data.get(category, 0) + amount

    conn.close()

    return render_template(
        "dashboard.html",
        expenses=expenses,
        total=total,
        category_data=category_data
    )


# -----------------------------
# Edit Expense
# -----------------------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":
        amount = request.form["amount"]
        category = request.form["category"]

        c.execute("UPDATE expenses SET amount=?, category=? WHERE id=?",
                  (amount, category, id))
        conn.commit()
        conn.close()

        flash("Expense updated successfully!", "info")
        return redirect("/dashboard")

    c.execute("SELECT * FROM expenses WHERE id=?", (id,))
    expense = c.fetchone()
    conn.close()

    return render_template("edit.html", expense=expense)


# -----------------------------
# Delete Expense
# -----------------------------
@app.route("/delete/<int:id>")
def delete(id):
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM expenses WHERE id=?", (id,))
    conn.commit()
    conn.close()

    flash("Expense deleted successfully!", "warning")
    return redirect("/dashboard")


# -----------------------------
# Logout
# -----------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect("/login")


# -----------------------------
# Run App
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)