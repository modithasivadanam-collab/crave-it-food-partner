import os
import sqlite3
from datetime import datetime
from flask import Flask, g, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-production")
DATABASE = os.environ.get("DATABASE_PATH", "crave_it.db")

FOODS = [
    ("Paneer Tikka Bowl", "North Indian", "Vegetarian", 249, 420, 22, 38, 18, "paneer,protein,spicy"),
    ("Veggie Millet Bowl", "Healthy", "Vegan", 199, 310, 10, 48, 8, "millet,vegan,fiber"),
    ("Chicken Rice Bowl", "South Indian", "Non-Vegetarian", 279, 520, 32, 58, 14, "chicken,protein"),
    ("Masala Dosa", "South Indian", "Vegetarian", 120, 360, 8, 52, 12, "dosa,breakfast"),
    ("Chickpea Salad", "Healthy", "Vegan", 179, 280, 13, 34, 7, "vegan,protein,fiber"),
    ("Grilled Chicken Salad", "Healthy", "Non-Vegetarian", 299, 350, 35, 18, 12, "chicken,protein,low-carb"),
    ("Paneer Wrap", "Fast Food", "Vegetarian", 189, 460, 19, 48, 20, "paneer,wrap"),
    ("Fruit Yogurt Cup", "Dessert", "Vegetarian", 99, 190, 8, 30, 4, "dessert,fruit"),
    ("Idli Sambar", "South Indian", "Vegan", 90, 250, 8, 46, 3, "breakfast,vegan"),
    ("Egg Sandwich", "Breakfast", "Non-Vegetarian", 149, 330, 18, 32, 13, "egg,protein,breakfast"),
]

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS foods (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, category TEXT,
        food_type TEXT, price REAL, calories INTEGER, protein INTEGER,
        carbs INTEGER, fat INTEGER, tags TEXT
    );
    CREATE TABLE IF NOT EXISTS profiles (
        user_key TEXT PRIMARY KEY, diet TEXT DEFAULT 'Any',
        allergies TEXT DEFAULT '', calorie_goal INTEGER DEFAULT 2000,
        cuisine TEXT DEFAULT 'Any'
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_key TEXT, items TEXT,
        total REAL, status TEXT, payment_status TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER,
        user_key TEXT, rating INTEGER, comment TEXT
    );
    """)
    count = db.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    if count == 0:
        db.executemany("""INSERT INTO foods
        (name,category,food_type,price,calories,protein,carbs,fat,tags)
        VALUES (?,?,?,?,?,?,?,?,?)""", FOODS)
    db.commit()
    db.close()

init_db()

def user_key():
    if "user_key" not in session:
        session["user_key"] = "guest"
    return session["user_key"]

def profile():
    db = get_db()
    row = db.execute("SELECT * FROM profiles WHERE user_key=?", (user_key(),)).fetchone()
    if not row:
        db.execute("INSERT INTO profiles(user_key) VALUES(?)", (user_key(),))
        db.commit()
        row = db.execute("SELECT * FROM profiles WHERE user_key=?", (user_key(),)).fetchone()
    return row

def recommend(food_rows, pref):
    """Transparent rule-based starter recommender; replace with trained ML model later."""
    diet = pref["diet"]
    allergies = [a.strip().lower() for a in pref["allergies"].split(",") if a.strip()]
    cuisine = pref["cuisine"]
    goal = int(pref["calorie_goal"])
    ranked = []
    for food in food_rows:
        if diet == "Vegetarian" and food["food_type"] == "Non-Vegetarian":
            continue
        if diet == "Vegan" and food["food_type"] != "Vegan":
            continue
        tags = (food["tags"] or "").lower()
        if any(a in food["name"].lower() or a in tags for a in allergies):
            continue
        score = 0
        if cuisine != "Any" and cuisine.lower() in food["category"].lower():
            score += 3
        if food["calories"] <= goal:
            score += 1
        if "protein" in tags:
            score += 1
        ranked.append((score, food))
    ranked.sort(key=lambda x: (-x[0], x[1]["price"]))
    return [item[1] for item in ranked]

@app.route("/")
def home():
    db = get_db()
    pref = profile()
    q = request.args.get("q", "").strip()
    foods = db.execute("SELECT * FROM foods WHERE name LIKE ? OR category LIKE ? ORDER BY name",
                       (f"%{q}%", f"%{q}%")).fetchall() if q else db.execute("SELECT * FROM foods ORDER BY id").fetchall()
    suggestions = recommend(db.execute("SELECT * FROM foods").fetchall(), pref)[:4]
    cart = session.get("cart", {})
    return render_template("index.html", foods=foods, suggestions=suggestions, pref=pref, cart_count=sum(cart.values()), q=q)

@app.route("/profile", methods=["GET", "POST"])
def food_profile():
    db = get_db()
    if request.method == "POST":
        diet = request.form.get("diet", "Any")
        cuisine = request.form.get("cuisine", "Any")
        allergies = request.form.get("allergies", "").strip()
        try:
            calorie_goal = max(500, min(5000, int(request.form.get("calorie_goal", 2000))))
        except ValueError:
            calorie_goal = 2000
        db.execute("""INSERT INTO profiles(user_key,diet,allergies,calorie_goal,cuisine)
            VALUES(?,?,?,?,?) ON CONFLICT(user_key) DO UPDATE SET
            diet=excluded.diet, allergies=excluded.allergies,
            calorie_goal=excluded.calorie_goal, cuisine=excluded.cuisine""",
            (user_key(), diet, allergies, calorie_goal, cuisine))
        db.commit()
        flash("Your food profile has been saved.")
        return redirect(url_for("home"))
    return render_template("profile.html", pref=profile())

@app.route("/add/<int:food_id>", methods=["POST"])
def add_to_cart(food_id):
    db = get_db()
    if not db.execute("SELECT id FROM foods WHERE id=?", (food_id,)).fetchone():
        flash("Food item not found.")
        return redirect(url_for("home"))
    cart = session.get("cart", {})
    key = str(food_id)
    cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart
    flash("Added to cart.")
    return redirect(request.referrer or url_for("home"))

@app.route("/cart")
def cart():
    db = get_db()
    cart_data = []
    total = 0
    for food_id, qty in session.get("cart", {}).items():
        food = db.execute("SELECT * FROM foods WHERE id=?", (food_id,)).fetchone()
        if food:
            subtotal = food["price"] * qty
            total += subtotal
            cart_data.append({"food": food, "qty": qty, "subtotal": subtotal})
    return render_template("cart.html", items=cart_data, total=total)

@app.route("/remove/<int:food_id>", methods=["POST"])
def remove_from_cart(food_id):
    cart = session.get("cart", {})
    cart.pop(str(food_id), None)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["POST"])
def checkout():
    db = get_db()
    cart = session.get("cart", {})
    if not cart:
        flash("Your cart is empty.")
        return redirect(url_for("cart"))
    names, total = [], 0
    for food_id, qty in cart.items():
        food = db.execute("SELECT * FROM foods WHERE id=?", (food_id,)).fetchone()
        if food:
            names.append(f'{food["name"]} x {qty}')
            total += food["price"] * qty
    cur = db.execute("""INSERT INTO orders(user_key,items,total,status,payment_status,created_at)
        VALUES(?,?,?,?,?,?)""",
        (user_key(), "; ".join(names), total, "Order Placed", "Demo payment - not charged", datetime.now().strftime("%d-%m-%Y %H:%M")))
    db.commit()
    order_id = cur.lastrowid
    session["cart"] = {}
    flash("Demo order placed successfully. No real payment was taken.")
    return redirect(url_for("track_order", order_id=order_id))

@app.route("/track/<int:order_id>")
def track_order(order_id):
    order = get_db().execute("SELECT * FROM orders WHERE id=? AND user_key=?", (order_id, user_key())).fetchone()
    if not order:
        flash("Order not found.")
        return redirect(url_for("home"))
    return render_template("track.html", order=order)

@app.route("/feedback/<int:order_id>", methods=["POST"])
def feedback(order_id):
    db = get_db()
    order = db.execute("SELECT id FROM orders WHERE id=? AND user_key=?", (order_id, user_key())).fetchone()
    if not order:
        flash("Order not found.")
        return redirect(url_for("home"))
    rating = max(1, min(5, int(request.form.get("rating", 5))))
    comment = request.form.get("comment", "").strip()
    db.execute("INSERT INTO feedback(order_id,user_key,rating,comment) VALUES(?,?,?,?)",
               (order_id, user_key(), rating, comment))
    db.commit()
    flash("Thank you for your feedback!")
    return redirect(url_for("track_order", order_id=order_id))

@app.route("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
