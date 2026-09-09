from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from bson.objectid import ObjectId
from datetime import datetime
from app.db import db
from app.utils.security import role_required
from app.utils.audit import log_audit

maintenance_bp = Blueprint('maintenance', __name__, url_prefix='/maintenance')

@maintenance_bp.route('/')
@role_required(['ADMIN', 'MANAGER'])
def index():
    records = list(db.maintenance.find().sort("start_date", -1))
    for r in records:
        eq = db.equipment.find_one({"_id": r.get('equipment_id')})
        if eq:
            r['equipment_name'] = eq.get('name')
            r['asset_id'] = eq.get('asset_id')
    return render_template('maintenance/index.html', records=records)

@maintenance_bp.route('/create/<equipment_id>', methods=['GET', 'POST'])
@role_required(['ADMIN', 'MANAGER'])
def create(equipment_id):
    eq = db.equipment.find_one({"_id": ObjectId(equipment_id)})
    if not eq:
        flash("Equipment not found.", "danger")
        return redirect(url_for('equipment.index'))
        
    if request.method == 'POST':
        record = {
            "equipment_id": ObjectId(equipment_id),
            "issue_description": request.form.get('issue_description'),
            "priority": request.form.get('priority', 'MEDIUM'),
            "assigned_technician": request.form.get('assigned_technician'),
            "status": "OPEN",
            "start_date": datetime.utcnow(),
            "notes": request.form.get('notes')
        }
        res = db.maintenance.insert_one(record)
        
        # Update equipment status
        db.equipment.update_one(
            {"_id": ObjectId(equipment_id)},
            {"$set": {"status": "UNDER_MAINTENANCE"}}
        )
        
        log_audit('MAINTENANCE_CREATED', 'maintenance', res.inserted_id)
        flash("Maintenance record created.", "success")
        return redirect(url_for('maintenance.index'))
        
    return render_template('maintenance/create.html', item=eq)

@maintenance_bp.route('/update/<record_id>', methods=['POST'])
@role_required(['ADMIN', 'MANAGER'])
def update(record_id):
    status = request.form.get('status')
    notes = request.form.get('notes')
    
    update_data = {"status": status, "notes": notes}
    if status == 'COMPLETED':
        update_data["completion_date"] = datetime.utcnow()
        
    record = db.maintenance.find_one_and_update(
        {"_id": ObjectId(record_id)},
        {"$set": update_data}
    )
    
    if status == 'COMPLETED' and record:
        # Mark equipment available again
        db.equipment.update_one(
            {"_id": record['equipment_id']},
            {"$set": {"status": "AVAILABLE", "last_maintenance_date": datetime.utcnow()}}
        )
        
    log_audit('MAINTENANCE_UPDATED', 'maintenance', record_id, metadata={"new_status": status})
    flash("Maintenance record updated.", "success")
    return redirect(url_for('maintenance.index'))
