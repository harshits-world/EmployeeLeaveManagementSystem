import os
from getpass import getpass

from api_app.app import create_app
from api_app.app.models import db, Employee

app = create_app()

with app.app_context():
    db.create_all()

    print("Database tables created successfully.")

    if Employee.query.count() == 0:
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD")
        employee_password = os.environ.get("SEED_EMPLOYEE_PASSWORD")

        if not admin_password:
            admin_password = getpass("Create admin password: ")

        if not employee_password:
            employee_password = getpass("Create employee password: ")

        if len(admin_password) < 8 or len(employee_password) < 8:
            raise SystemExit("Passwords must contain at least 8 characters.")

        admin = Employee(
            name="System Administrator",
            email="admin@example.com",
            role="admin"
        )
        admin.set_password(admin_password)

        employee = Employee(
            name="Demo Employee",
            email="employee@example.com",
            role="employee"
        )
        employee.set_password(employee_password)

        db.session.add_all([admin, employee])
        db.session.commit()

        print("Demo accounts created successfully.")
    else:
        print("Existing employees found. Skipping demo account creation.")
