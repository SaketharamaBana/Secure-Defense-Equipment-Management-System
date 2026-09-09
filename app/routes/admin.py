from flask import Blueprint, render_template, request, redirect, url_for, flash
from bson.objectid import ObjectId
from app.db import db
from app.utils.security import login_required, role_required
from app.utils.audit import log_audit

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/')
@role_required(['ADMIN', 'MANAGER'])
def dashboard():
    total_equipment = db.equipment.count_documents({})
    available_equipment = db.equipment.count_documents({"status": "AVAILABLE"})
    pending_users = list(db.users.find({"approved": False}))
    
    stats = {
        "total": total_equipment,
        "available": available_equipment,
        "pending_users": len(pending_users)
    }
    return render_template('admin/dashboard.html', stats=stats, pending_users=pending_users)

@admin_bp.route('/approve_user/<user_id>', methods=['POST'])
@role_required(['ADMIN'])
def approve_user(user_id):
    role = request.form.get('role', 'VIEWER').upper()
    db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"approved": True, "role": role}}
    )
    log_audit('USER_APPROVED', 'users', user_id, {"assigned_role": role})
    flash("User approved successfully.", "success")
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/users')
@role_required(['ADMIN'])
def manage_users():
    users = list(db.users.find())
    return render_template('admin/users.html', users=users)

@admin_bp.route('/audit_logs')
@role_required(['ADMIN'])
def audit_logs():
    # Show last 100 logs, descending
    logs = list(db.audit_logs.find().sort("timestamp", -1).limit(100))
    return render_template('admin/audit_logs.html', logs=logs)
