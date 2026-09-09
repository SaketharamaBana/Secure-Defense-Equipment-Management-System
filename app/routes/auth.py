from flask import Blueprint, render_template, request, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from app.db import db
from app.utils.audit import log_audit

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        user = db.users.find_one({"email": email})

        if user:
            if not check_password_hash(user['password'], password):
                flash("Invalid email or password", "danger")
                return render_template('login.html')

            user_role = user.get('role', 'VIEWER').upper()
            is_approved = user.get('approved', True)

            if is_approved is False and user_role not in {'ADMIN', 'MANAGER'}:
                flash("Your account is pending approval.", "warning")
                return render_template('login.html')

            session['user'] = user['email']
            session['role'] = user_role
            session['name'] = user.get('name', 'User')

            log_audit('LOGIN', 'users', user['_id'])

            if session['role'] == 'ADMIN':
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('auth.dashboard'))

        else:
            flash("User not found", "danger")

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        
        # Check if user already exists
        if db.users.find_one({"email": email}):
            flash("Email already registered.", "danger")
            return redirect(url_for('auth.register'))

        password = request.form.get('password')
        hashed_pw = generate_password_hash(password)

        new_user = {
            "name": request.form.get('name', '').strip(),
            "email": email,
            "password": hashed_pw,
            "phone": request.form.get('phone', '').strip(),
            "department": request.form.get('department', '').strip(),
            "approved": False,
            "role": "VIEWER" # Default role
        }
        
        result = db.users.insert_one(new_user)
        # We don't have session yet, but we can manually log or wait.
        
        flash("Registration successful! Please wait for admin approval.", "success")
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/logout')
def logout():
    if 'user' in session:
        log_audit('LOGOUT', 'users')
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for('auth.login'))


@auth_bp.route('/dashboard')
def dashboard():
    """General dashboard for non-admin users"""
    if 'user' not in session:
        return redirect(url_for('auth.login'))
    
    if session.get('role') == 'ADMIN':
        return redirect(url_for('admin.dashboard'))
        
    equipment_statuses = ['AVAILABLE', 'ASSIGNED', 'UNDER_MAINTENANCE']
    stats = {
        'total_equipment': db.equipment.count_documents({}),
        'pending_requests': db.allocations.count_documents({'status': 'PENDING_APPROVAL'}),
        'my_requests': db.allocations.count_documents({'user_email': session.get('user')}),
        'maintenance_open': db.maintenance.count_documents({'status': {'$ne': 'COMPLETED'}}),
    }
    return render_template(
        'dashboard.html',
        stats=stats,
        equipment_status_labels=equipment_statuses,
        equipment_status_counts=[
            db.equipment.count_documents({'status': status})
            for status in equipment_statuses
        ],
    )
