from flask import Flask, render_template, request, redirect, session
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
import razorpay

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- DB ----------------
client = MongoClient("mongodb://localhost:27017/")
db = client["arms_db"]

# ---------------- RAZORPAY ----------------
razor = razorpay.Client(auth=("YOUR_KEY", "YOUR_SECRET"))

# ---------------- HOME ----------------
@app.route('/')
def home():
    return redirect('/login')

# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        db.users.insert_one({
            "name": request.form['name'],
            "email": request.form['email'],
            "password": generate_password_hash(request.form['password']),  # ✅ HASH
            "phone": request.form['phone'],
            "gov_id": request.form['gov_id'],
            "license": request.form['license'],
            "address": request.form['address'],
            "approved": False,
            "role": "user"
        })
        return redirect('/login')

    return render_template('register.html')

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':

        email = request.form['email'].strip()
        password = request.form['password'].strip()

        user = db.users.find_one({"email": email})

        if user:

            # ✅ FIXED PASSWORD CHECK
            if not check_password_hash(user['password'], password):
                return "Wrong Password ❌"

            # approval check
            if not user.get("approved", False):
                return render_template('pending.html')

            # session
            session['user'] = user['email']
            session['role'] = user.get('role', 'user')

            # admin redirect
            if session['role'] == 'admin':
                return redirect('/admin')

            return redirect('/products')

        else:
            return "User Not Found ❌"

    return render_template('login.html')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ---------------- PRODUCTS ----------------
@app.route('/products')
def products():
    items = list(db.products.find())
    return render_template('products.html', items=items)

# ---------------- ADD TO CART ----------------
@app.route('/add_to_cart/<id>')
def add_to_cart(id):
    if 'user' not in session:
        return redirect('/login')

    db.cart.insert_one({
        "user": session['user'],
        "product_id": ObjectId(id)
    })

    return redirect('/cart')

# ---------------- CART ----------------
@app.route('/cart')
def cart():
    if 'user' not in session:
        return redirect('/login')

    items = []
    total = 0

    for c in db.cart.find({"user": session['user']}):
        p = db.products.find_one({"_id": c['product_id']})
        if p:
            items.append(p)
            total += p.get('price', 0)

    return render_template('cart.html', items=items, total=total)

# ---------------- PLACE ORDER ----------------
@app.route('/order', methods=['POST'])
def place_order():
    if 'user' not in session:
        return redirect('/login')

    cart_items = list(db.cart.find({"user": session['user']}))

    total = 0
    for c in cart_items:
        p = db.products.find_one({"_id": ObjectId(c['product_id'])})
        if p:
            total += p['price']

    db.orders.insert_one({
        "user": session['user'],
        "address": request.form['address'],
        "phone": request.form['phone'],
        "total": total,
        "status": "Ordered",
        "timeline": [
            {"step": "Ordered", "done": True},
            {"step": "Packed", "done": False},
            {"step": "Shipped", "done": False},
            {"step": "Delivered", "done": False}
        ]
    })

    db.cart.delete_many({"user": session['user']})

    return redirect('/orders')

# ---------------- ADMIN ----------------
@app.route('/admin')
def admin():
    if session.get('role') != 'admin':
        return "Unauthorized Access ❌"

    users = list(db.users.find({"approved": False}))
    products = list(db.products.find())
    orders = list(db.orders.find())

    return render_template('admin.html', users=users, products=products, orders=orders)

# ---------------- CREATE ADMIN ----------------
@app.route('/create_admin')
def create_admin():
    db.users.insert_one({
        "name": "Admin",
        "email": "admin@gmail.com",
        "password": generate_password_hash("admin123"),  # ✅ FIXED
        "approved": True,
        "role": "admin"
    })
    return "Admin Created"

# ---------------- APPROVE USER ----------------
@app.route('/approve/<user_id>')
def approve(user_id):
    if session.get('role') != 'admin':
        return "Unauthorized"

    db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"approved": True}}
    )

    return redirect('/admin')

# ---------------- ADD PRODUCT ----------------
@app.route('/add_product', methods=['POST'])
def add_product():
    if session.get('role') != 'admin':
        return "Unauthorized"

    db.products.insert_one({
        "name": request.form['name'],
        "price": int(request.form['price']),
        "category": request.form['category'],
        "stock": request.form['stock']
    })

    return redirect('/admin')

# ---------------- UPDATE ORDER STATUS ----------------
@app.route('/update_status/<id>/<step>')
def update_status(id, step):
    if session.get('role') != 'admin':
        return "Unauthorized"

    order = db.orders.find_one({"_id": ObjectId(id)})

    for s in order['timeline']:
        if s['step'] == step:
            s['done'] = True

    db.orders.update_one(
        {"_id": ObjectId(id)},
        {"$set": {
            "timeline": order['timeline'],
            "status": step
        }}
    )

    db.notifications.insert_one({
        "user": order['user'],
        "message": f"Your order is now {step}"
    })

    return redirect('/admin')

# ---------------- NOTIFICATIONS ----------------
@app.route('/notifications')
def notifications():
    if 'user' not in session:
        return redirect('/login')

    notes = list(db.notifications.find({"user": session['user']}))
    return render_template('notifications.html', notes=notes)

# ---------------- REMOVE FROM CART ----------------
@app.route('/remove/<id>')
def remove(id):
    db.cart.delete_one({
        "user": session['user'],
        "product_id": ObjectId(id)
    })
    return redirect('/cart')

# ---------------- CHECK STATUS ----------------
@app.route('/check_status')
def check_status():
    if 'user' not in session:
        return {"status": "not_logged"}

    user = db.users.find_one({"email": session['user']})

    if user and user.get("approved"):
        return {"status": "approved"}
    else:
        return {"status": "pending"}
@app.route('/add_sample_products')
def add_sample_products():
    db.products.insert_many([
        {
            "name": "Safety Helmet",
            "price": 1500,
            "category": "General",
            "stock": "Available"
        },
        {
            "name": "CCTV Camera",
            "price": 3000,
            "category": "General",
            "stock": "Available"
        },
        {
            "name": "Bulletproof Jacket",
            "price": 8000,
            "category": "General",
            "stock": "Available"
        }
    ])
    return "Products Added"

@app.route('/laws')
def laws():
    return render_template('laws.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/checkout', methods=['POST'])
def checkout():
    name = request.form['name']
    phone = request.form['phone']
    address = request.form['address']

    cart = session.get('cart', [])

    total = sum(item['price'] for item in cart)

    order = {
        "name": name,
        "phone": phone,
        "address": address,
        "items": cart,
        "total": total
    }

    db.orders.insert_one(order)

    session['cart'] = []

    return "✅ Order Placed Successfully!"
# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=False, use_reloader=False, host='127.0.0.1', port=5000)