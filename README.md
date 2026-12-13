# LeaveFlow | Employee Leave Management System

A professional full-stack Employee Leave Management System developed using Python Flask, SQLite, SQLAlchemy, JWT authentication, Bootstrap, jQuery AJAX, and Pytest.

## Project Overview

LeaveFlow is a role-based web application that enables employees to manage leave requests and administrators to review and process them.

The system follows a two-application architecture:

1. Flask REST API (Port 5000)
2. Flask Web Client (Port 5001)

## Features

### Employee
- Secure login
- Employee dashboard
- Apply for leave
- View leave history
- Edit pending requests
- Cancel pending requests
- View request statistics
- Search and filter requests

### Administrator
- Secure administrator login
- View employee leave requests
- Approve or reject requests
- Add administrator comments
- Search and filter requests
- Pagination
- Export leave reports to CSV
- View dashboard statistics

### Technical Features
- RESTful API architecture
- JWT authentication
- Password hashing
- Role-based access control
- Server-side sessions
- CSRF protection
- AJAX integration
- SQLite database
- SQLAlchemy ORM
- Flask-Caching
- Application logging
- Input validation
- Automated Pytest testing

## Technology Stack

Backend:
- Python 3.8
- Flask 3.0.3
- Flask-SQLAlchemy
- SQLite
- Flask-JWT-Extended

Frontend:
- HTML5
- CSS3
- Bootstrap 5
- JavaScript
- jQuery AJAX

Testing:
- Pytest
- pytest-flask
- pytest-cov

Version Control:
- Git
- GitHub

## Project Structure

EmployeeLeaveManagementSystem/
├── api_app/
│   ├── app/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── models.py
│   │   └── config.py
│   ├── tests/
│   ├── init_db.py
│   └── run.py
├── client_app/
│   ├── app/
│   │   ├── templates/
│   │   └── static/
│   ├── tests/
│   └── run.py
├── screenshots/
├── requirements.txt
├── pytest.ini
├── .env.example
└── README.md

## Installation

Clone the repository:

git clone YOUR_REPOSITORY_URL

cd EmployeeLeaveManagementSystem

Create a virtual environment:

python3 -m venv venv

Activate it:

source venv/bin/activate

Install dependencies:

python -m pip install -r requirements.txt

## Environment Configuration

Create a .env file containing:

SECRET_KEY=<random-secret>
JWT_SECRET_KEY=<random-secret>
CLIENT_SECRET_KEY=<random-secret>
FLASK_DEBUG=0

Generate strong secrets using Python's secrets module.

Never commit .env to GitHub.

## Database Initialization

Run:

python -m api_app.init_db

The script creates the database tables and prompts for demo account passwords.

Demo account emails:

Administrator: admin@example.com

Employee: employee@example.com

Passwords are chosen during initialization and are not stored in this repository.

## Running the Application

Terminal 1:

source venv/bin/activate
python -m api_app.run

API:

http://127.0.0.1:5000

Terminal 2:

source venv/bin/activate
python -m client_app.run

Website:

http://127.0.0.1:5001

## Main API Endpoints

POST /api/auth/login
GET /api/auth/me
GET /api/health

POST /api/leaves
GET /api/leaves
GET /api/leaves/<id>
PUT /api/leaves/<id>
DELETE /api/leaves/<id>

PATCH /api/leaves/<id>/decision
GET /api/leaves/statistics

GET /api/reports/leaves
GET /api/reports/export

Protected API endpoints require JWT authentication.

## Automated Testing

Run:

python -m pytest -v

The project contains 25 automated tests covering:

- Authentication
- CRUD operations
- Validation
- Role-based security
- Client routes
- Caching and invalidation

All 25 tests passed during development.

## Coverage

Generate a coverage report:

python -m pytest --cov=api_app/app --cov=client_app/app --cov-report=term-missing

## Security

- Hashed passwords
- JWT-protected API endpoints
- Role-based permissions
- Server-side session storage
- CSRF protection
- Input validation
- Environment-based secrets
- Restricted administrative operations

This application is intended for local demonstration and coursework, not production deployment.

## Additional Features

- Advanced search
- Pagination
- CSV export
- Dashboard statistics
- Responsive interface
- Toast notifications
- Activity logging

## Author

Harshit Ranjan

## Project

Employee Leave Management System

Graded Flask Assignment
