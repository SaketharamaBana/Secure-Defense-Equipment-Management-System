# Secure Defense Equipment Management System

## Overview

An internal Flask and MongoDB application for tracking equipment inventory, requests, allocations, returns, maintenance, users, and audit activity.

## Features

- Role-based authentication with `ADMIN`, `MANAGER`, `AUTHORIZED_USER`, and `VIEWER` roles
- Equipment inventory with search, status filtering, details, add, and edit flows
- Equipment requests, manager approval, allocation, and return workflow
- Maintenance records and status updates
- Administrative user approval and audit-log views
- Server-rendered Bootstrap 5 interface with responsive tables and empty states

## Technology Stack

- Python
- Flask
- PyMongo
- MongoDB
- Jinja2
- Bootstrap 5 and Font Awesome via CDN

## Setup

1. Create and activate a virtual environment.
2. Install dependencies from `requirements.txt`.
3. Copy `.env.example` to `.env` and set a long random `SECRET_KEY`.
4. Start MongoDB locally or provide another `MONGO_URI`.
5. Run the application:

```text
python run.py
```

The application is served at `http://127.0.0.1:5000`.

## Environment Variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session signing key; required for deployed environments |
| `MONGO_URI` | MongoDB connection URI |
| `DB_NAME` | MongoDB database name, defaulting to `arms_db` |

## Collections

The active application uses `users`, `equipment`, `allocations`, `maintenance`, and `audit_logs` collections.

## Architecture

`run.py` starts the Flask application factory in `app/__init__.py`. Feature areas are implemented as Flask blueprints under `app/routes/`, with shared templates under `app/templates/`. MongoDB access is centralized in `app/db.py`.

## Security Notes

- Passwords are stored using Werkzeug password hashes.
- Administrative authorization is enforced server-side through route decorators.
- Keep `.env` private and never commit real credentials or session keys.
- Run behind HTTPS and configure secure cookies before production deployment.

## Scope

This project is limited to inventory, asset tracking, requests, approvals, returns, maintenance, user management, and auditing.