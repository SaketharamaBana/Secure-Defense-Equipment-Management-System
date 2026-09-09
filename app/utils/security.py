from functools import wraps
from flask import session, redirect, url_for, flash, request

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def role_required(roles):
    """
    roles: a list of allowed roles (e.g., ['ADMIN', 'MANAGER'])
    If the current user's role is not in the list, abort or redirect.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                flash('Please log in.', 'warning')
                return redirect(url_for('auth.login'))
            user_role = session.get('role', 'VIEWER')
            if user_role not in roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('auth.dashboard')) # Assuming a general dashboard
            return f(*args, **kwargs)
        return decorated_function
    return decorator
