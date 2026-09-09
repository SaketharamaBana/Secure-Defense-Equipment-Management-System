from flask import Blueprint, render_template, request, redirect, url_for, flash
from bson.objectid import ObjectId
from datetime import datetime
from app.db import db
from app.utils.security import login_required, role_required
from app.utils.audit import log_audit

equipment_bp = Blueprint('equipment', __name__, url_prefix='/equipment')

@equipment_bp.route('/')
@login_required
def index():
    # Seed a few example records for first-time use so the equipment list is not empty.
    if db.equipment.count_documents({}) == 0:
        sample_equipment = [
            {
                "asset_id": "EQ-1001",
                "name": "Tactical Helmet",
                "category": "Protective Gear",
                "description": "Ballistic helmet for field operations.",
                "status": "AVAILABLE",
                "condition": "NEW",
                "location": "Warehouse A",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "asset_id": "EQ-1002",
                "name": "Radio Set",
                "category": "Communication",
                "description": "Secure radio set for team coordination.",
                "status": "AVAILABLE",
                "condition": "GOOD",
                "location": "Ops Room",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            },
            {
                "asset_id": "EQ-1003",
                "name": "Night Vision Goggles",
                "category": "Surveillance",
                "description": "Low-light monitoring equipment.",
                "status": "UNDER_MAINTENANCE",
                "condition": "FAIR",
                "location": "Workshop",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
        ]
        db.equipment.insert_many(sample_equipment)

    query = {}
    search = request.args.get('search')
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"asset_id": {"$regex": search, "$options": "i"}},
            {"category": {"$regex": search, "$options": "i"}}
        ]

    status_filter = request.args.get('status')
    if status_filter:
        query["status"] = status_filter

    items = list(db.equipment.find(query))
    return render_template('equipment/index.html', items=items)

@equipment_bp.route('/add', methods=['GET', 'POST'])
@role_required(['ADMIN', 'MANAGER'])
def add():
    if request.method == 'POST':
        new_item = {
            "asset_id": request.form.get('asset_id'),
            "name": request.form.get('name'),
            "category": request.form.get('category'),
            "description": request.form.get('description'),
            "status": "AVAILABLE",
            "condition": request.form.get('condition', 'NEW'),
            "location": request.form.get('location'),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        res = db.equipment.insert_one(new_item)
        log_audit('EQUIPMENT_ADDED', 'equipment', res.inserted_id)
        flash("Equipment added successfully.", "success")
        return redirect(url_for('equipment.index'))
        
    return render_template('equipment/add.html')

@equipment_bp.route('/<item_id>')
@login_required
def detail(item_id):
    item = db.equipment.find_one({"_id": ObjectId(item_id)})
    if not item:
        flash("Equipment not found.", "danger")
        return redirect(url_for('equipment.index'))
        
    # Get recent allocations and maintenance history
    allocations = list(db.allocations.find({"equipment_id": ObjectId(item_id)}).sort("request_date", -1).limit(5))
    maintenance = list(db.maintenance.find({"equipment_id": ObjectId(item_id)}).sort("start_date", -1).limit(5))
    
    return render_template('equipment/detail.html', item=item, allocations=allocations, maintenance=maintenance)

@equipment_bp.route('/edit/<item_id>', methods=['GET', 'POST'])
@role_required(['ADMIN', 'MANAGER'])
def edit(item_id):
    item = db.equipment.find_one({"_id": ObjectId(item_id)})
    if not item:
        flash("Equipment not found.", "danger")
        return redirect(url_for('equipment.index'))
        
    if request.method == 'POST':
        update_data = {
            "name": request.form.get('name'),
            "category": request.form.get('category'),
            "description": request.form.get('description'),
            "condition": request.form.get('condition'),
            "location": request.form.get('location'),
            "status": request.form.get('status'),
            "updated_at": datetime.utcnow()
        }
        db.equipment.update_one({"_id": ObjectId(item_id)}, {"$set": update_data})
        log_audit('EQUIPMENT_UPDATED', 'equipment', item_id, metadata={"updated_fields": list(update_data.keys())})
        flash("Equipment updated successfully.", "success")
        return redirect(url_for('equipment.detail', item_id=item_id))
        
    return render_template('equipment/edit.html', item=item)
