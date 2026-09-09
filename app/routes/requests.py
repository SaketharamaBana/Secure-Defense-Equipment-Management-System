from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from bson.objectid import ObjectId
from datetime import datetime
from app.db import db
from app.utils.security import login_required, role_required
from app.utils.audit import log_audit

requests_bp = Blueprint('requests', __name__, url_prefix='/requests')

@requests_bp.route('/')
@login_required
def index():
    status_filter = request.args.get('status', '').strip().upper()
    requester_filter = request.args.get('requester', '').strip()
    query = {}
    if session.get('role') in ['ADMIN', 'MANAGER']:
        # Show all requests
        if status_filter:
            query['status'] = status_filter
        if requester_filter:
            query['user_email'] = {'$regex': requester_filter, '$options': 'i'}
        reqs = list(db.allocations.find(query).sort("request_date", -1))
    else:
        # Show only user's requests
        query['user_email'] = session.get('user')
        if status_filter:
            query['status'] = status_filter
        reqs = list(db.allocations.find(query).sort("request_date", -1))
        
    # Populate equipment details
    for r in reqs:
        eq = db.equipment.find_one({"_id": r.get('equipment_id')})
        if eq:
            r['equipment_name'] = eq.get('name')
            r['asset_id'] = eq.get('asset_id')
            
    return render_template('requests/index.html', requests=reqs)

@requests_bp.route('/create/<equipment_id>', methods=['GET', 'POST'])
@role_required(['ADMIN', 'MANAGER', 'AUTHORIZED_USER'])
def create(equipment_id):
    eq = db.equipment.find_one({"_id": ObjectId(equipment_id)})
    if not eq or eq.get('status') != 'AVAILABLE':
        flash("Equipment not available for request.", "danger")
        return redirect(url_for('equipment.index'))
        
    if request.method == 'POST':
        allocation = {
            "equipment_id": ObjectId(equipment_id),
            "user_email": session.get('user'),
            "request_date": datetime.utcnow(),
            "reason": request.form.get('reason'),
            "expected_return_date": request.form.get('expected_return_date'),
            "status": "PENDING_APPROVAL"
        }
        res = db.allocations.insert_one(allocation)
        log_audit('REQUEST_CREATED', 'allocations', res.inserted_id)
        flash("Equipment requested successfully. Pending approval.", "success")
        return redirect(url_for('requests.index'))
        
    return render_template('requests/create.html', item=eq)

@requests_bp.route('/approve/<request_id>', methods=['POST'])
@role_required(['ADMIN', 'MANAGER'])
def approve(request_id):
    req = db.allocations.find_one({"_id": ObjectId(request_id)})
    if not req or req.get('status') != 'PENDING_APPROVAL':
        flash("Invalid request.", "danger")
        return redirect(url_for('requests.index'))
        
    # Update equipment status
    db.equipment.update_one(
        {"_id": req['equipment_id']},
        {"$set": {"status": "ASSIGNED", "assigned_user": req['user_email']}}
    )
    
    # Update request status
    db.allocations.update_one(
        {"_id": ObjectId(request_id)},
        {"$set": {"status": "APPROVED", "allocation_date": datetime.utcnow(), "approved_by": session.get('user')}}
    )
    
    log_audit('REQUEST_APPROVED', 'allocations', request_id)
    flash("Request approved and equipment assigned.", "success")
    return redirect(url_for('requests.index'))

@requests_bp.route('/return/<request_id>', methods=['POST'])
@login_required
def return_equipment(request_id):
    req = db.allocations.find_one({"_id": ObjectId(request_id)})

    if not req:
        flash("Request not found.", "danger")
        return redirect(url_for('requests.index'))
    
    if session.get('role') not in ['ADMIN', 'MANAGER'] and req.get('user_email') != session.get('user'):
        flash("Unauthorized.", "danger")
        return redirect(url_for('requests.index'))
        
    condition = request.form.get('return_condition', 'GOOD')
    
    db.equipment.update_one(
        {"_id": req['equipment_id']},
        {"$set": {"status": "AVAILABLE", "condition": condition}, "$unset": {"assigned_user": ""}}
    )
    
    db.allocations.update_one(
        {"_id": ObjectId(request_id)},
        {"$set": {"status": "RETURNED", "actual_return_date": datetime.utcnow(), "return_condition": condition}}
    )
    
    log_audit('EQUIPMENT_RETURNED', 'allocations', request_id)
    flash("Equipment returned successfully.", "success")
    return redirect(url_for('requests.index'))
