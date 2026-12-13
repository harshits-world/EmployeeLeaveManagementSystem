import getpass
import requests
from datetime import date, timedelta

BASE = "http://127.0.0.1:5000/api"


def login(email, password):
    response = requests.post(
        BASE + "/auth/login",
        json={"email": email, "password": password},
        timeout=10
    )
    response.raise_for_status()
    return response.json()["access_token"]


def call(method, path, token=None, data=None):
    headers = {}

    if token:
        headers["Authorization"] = "Bearer " + token

    response = requests.request(
        method,
        BASE + path,
        headers=headers,
        json=data,
        timeout=10
    )

    print(method, path, "->", response.status_code)
    print(response.json())

    return response


admin_password = getpass.getpass("Admin password: ")
employee_password = getpass.getpass("Employee password: ")

admin_token = login("admin@example.com", admin_password)
employee_token = login("employee@example.com", employee_password)

print("\n1. Employee creates leave")

start = date.today() + timedelta(days=7)
end = start + timedelta(days=2)

response = call(
    "POST",
    "/leaves",
    employee_token,
    {
        "leave_type": "casual",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "reason": "Family function"
    }
)

response.raise_for_status()
leave_id = response.json()["leave"]["id"]

print("\n2. Employee views requests")
call("GET", "/leaves", employee_token)

print("\n3. Employee views statistics")
call("GET", "/leaves/statistics", employee_token)

print("\n4. Employee views cached statistics")
call("GET", "/leaves/statistics", employee_token)

print("\n5. Employee attempts administrator action")
call(
    "PATCH",
    "/leaves/{}/decision".format(leave_id),
    employee_token,
    {"status": "approved"}
)

print("\n6. Administrator views requests")
call("GET", "/leaves", admin_token)

print("\n7. Administrator approves request")
call(
    "PATCH",
    "/leaves/{}/decision".format(leave_id),
    admin_token,
    {
        "status": "approved",
        "admin_comment": "Approved by management"
    }
)

print("\n8. Employee checks updated request")
call("GET", "/leaves/{}".format(leave_id), employee_token)

print("\n9. Employee attempts editing approved request")
call(
    "PUT",
    "/leaves/{}".format(leave_id),
    employee_token,
    {
        "leave_type": "sick",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "reason": "Updated reason"
    }
)

print("\n10. Employee views updated statistics")
call("GET", "/leaves/statistics", employee_token)

print("\nAPI VERIFICATION COMPLETED")
