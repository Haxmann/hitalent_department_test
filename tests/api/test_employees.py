from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import crud
from app.schemas.department import DepartmentCreate
from app.schemas.employee import EmployeeCreate


def create_department(db: Session):
    return crud.department.create(db, obj_in=DepartmentCreate(name="Test Department"))


def test_create_employee_in_department(client: TestClient, db: Session) -> None:
    department = create_department(db)
    response = client.post(
        f"/api/v1/departments/{department.id}/employees/",
        json={"full_name": "  John Doe  ", "position": "  Developer  ", "hired_at": "2023-01-01"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["department_id"] == department.id
    assert data["full_name"] == "John Doe"
    assert data["position"] == "Developer"


def test_create_employee_in_missing_department(client: TestClient) -> None:
    response = client.post(
        "/api/v1/departments/999999/employees/",
        json={"full_name": "John Doe", "position": "Developer"},
    )
    assert response.status_code == 404


def test_create_employee_validates_strings(client: TestClient, db: Session) -> None:
    department = create_department(db)
    assert client.post(
        f"/api/v1/departments/{department.id}/employees/",
        json={"full_name": "", "position": "Developer"},
    ).status_code == 422
    assert client.post(
        f"/api/v1/departments/{department.id}/employees/",
        json={"full_name": "John Doe", "position": "   "},
    ).status_code == 422
    assert client.post(
        f"/api/v1/departments/{department.id}/employees/",
        json={"full_name": "a" * 201, "position": "Developer"},
    ).status_code == 422


def test_create_employee_legacy_endpoint_checks_department(client: TestClient, db: Session) -> None:
    department = create_department(db)
    response = client.post(
        "/api/v1/employees/",
        json={"department_id": department.id, "full_name": "Jane Doe", "position": "QA"},
    )
    assert response.status_code == 200
    assert response.json()["department_id"] == department.id

    response = client.post(
        "/api/v1/employees/",
        json={"department_id": 999999, "full_name": "Jane Doe", "position": "QA"},
    )
    assert response.status_code == 404


def test_read_employee(client: TestClient, db: Session) -> None:
    department = create_department(db)
    emp_in = EmployeeCreate(department_id=department.id, full_name="Jane Doe", position="QA")
    emp = crud.employee.create(db, obj_in=emp_in)
    response = client.get(f"/api/v1/employees/{emp.id}")
    assert response.status_code == 200
    assert response.json()["full_name"] == emp.full_name


def test_read_employees(client: TestClient, db: Session) -> None:
    response = client.get("/api/v1/employees/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_delete_employee(client: TestClient, db: Session) -> None:
    department = create_department(db)
    emp_in = EmployeeCreate(department_id=department.id, full_name="Jane Doe", position="QA")
    emp = crud.employee.create(db, obj_in=emp_in)
    response = client.delete(f"/api/v1/employees/{emp.id}")
    assert response.status_code == 200
    assert response.json()["id"] == emp.id
