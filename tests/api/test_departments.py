from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import crud
from app.schemas.department import DepartmentCreate
from app.schemas.employee import EmployeeCreate


def create_department(db: Session, name: str, parent_id: int | None = None):
    return crud.department.create(db, obj_in=DepartmentCreate(name=name, parent_id=parent_id))


def create_employee(db: Session, department_id: int, full_name: str = "John Doe"):
    return crud.employee.create(
        db,
        obj_in=EmployeeCreate(
            department_id=department_id,
            full_name=full_name,
            position="Developer",
        ),
    )


def test_create_department(client: TestClient, db: Session) -> None:
    response = client.post("/api/v1/departments/", json={"name": "  Engineering  "})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Engineering"
    assert data["parent_id"] is None


def test_create_department_validates_parent_and_name(client: TestClient) -> None:
    assert client.post("/api/v1/departments/", json={"name": "   "}).status_code == 422
    assert client.post("/api/v1/departments/", json={"name": "a" * 201}).status_code == 422
    assert client.post("/api/v1/departments/", json={"name": "Backend", "parent_id": 999999}).status_code == 404


def test_department_name_unique_within_parent(client: TestClient, db: Session) -> None:
    parent_a = create_department(db, "Parent A")
    parent_b = create_department(db, "Parent B")

    assert client.post("/api/v1/departments/", json={"name": "Backend", "parent_id": parent_a.id}).status_code == 200
    assert client.post("/api/v1/departments/", json={"name": "Backend", "parent_id": parent_a.id}).status_code == 409
    assert client.post("/api/v1/departments/", json={"name": "Backend", "parent_id": parent_b.id}).status_code == 200

    assert client.post("/api/v1/departments/", json={"name": "Root"}).status_code == 200
    assert client.post("/api/v1/departments/", json={"name": "Root"}).status_code == 409


def test_read_department_tree(client: TestClient, db: Session) -> None:
    root = create_department(db, "Root")
    child = create_department(db, "Child", parent_id=root.id)
    grandchild = create_department(db, "Grandchild", parent_id=child.id)
    create_employee(db, root.id, "Alice Root")
    create_employee(db, child.id, "Bob Child")

    response = client.get(f"/api/v1/departments/{root.id}?depth=2&include_employees=true")
    assert response.status_code == 200
    data = response.json()
    assert data["department"]["id"] == root.id
    assert [employee["full_name"] for employee in data["employees"]] == ["Alice Root"]
    assert data["children"][0]["department"]["id"] == child.id
    assert data["children"][0]["employees"][0]["full_name"] == "Bob Child"
    assert data["children"][0]["children"][0]["department"]["id"] == grandchild.id


def test_read_department_tree_without_employees_and_depth_limit(client: TestClient, db: Session) -> None:
    root = create_department(db, "Root")
    child = create_department(db, "Child", parent_id=root.id)
    create_employee(db, root.id)

    response = client.get(f"/api/v1/departments/{root.id}?depth=0&include_employees=false")
    assert response.status_code == 200
    data = response.json()
    assert data["employees"] == []
    assert data["children"] == []

    assert client.get(f"/api/v1/departments/{child.id}?depth=6").status_code == 422


def test_patch_department(client: TestClient, db: Session) -> None:
    root = create_department(db, "Root")
    child = create_department(db, "Child", parent_id=root.id)

    response = client.patch(
        f"/api/v1/departments/{child.id}",
        json={"name": "Platform", "parent_id": None},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Platform"
    assert data["parent_id"] is None


def test_patch_department_rejects_invalid_parenting(client: TestClient, db: Session) -> None:
    root = create_department(db, "Root")
    child = create_department(db, "Child", parent_id=root.id)
    grandchild = create_department(db, "Grandchild", parent_id=child.id)

    assert client.patch(f"/api/v1/departments/{root.id}", json={"parent_id": root.id}).status_code == 400
    assert client.patch(f"/api/v1/departments/{root.id}", json={"parent_id": grandchild.id}).status_code == 409
    assert client.patch(f"/api/v1/departments/{root.id}", json={"parent_id": 999999}).status_code == 404


def test_patch_department_rejects_duplicate_in_target_parent(client: TestClient, db: Session) -> None:
    target = create_department(db, "Target")
    source = create_department(db, "Source")
    create_department(db, "Team", parent_id=target.id)
    moving = create_department(db, "Team", parent_id=source.id)

    response = client.patch(f"/api/v1/departments/{moving.id}", json={"parent_id": target.id})
    assert response.status_code == 409


def test_delete_department_cascade(client: TestClient, db: Session) -> None:
    root = create_department(db, "Root")
    child = create_department(db, "Child", parent_id=root.id)
    employee = create_employee(db, child.id)
    root_id = root.id
    child_id = child.id
    employee_id = employee.id

    response = client.delete(f"/api/v1/departments/{root_id}?mode=cascade")
    assert response.status_code == 204
    assert crud.department.get(db, id=root_id) is None
    assert crud.department.get(db, id=child_id) is None
    assert crud.employee.get(db, id=employee_id) is None


def test_delete_department_reassign(client: TestClient, db: Session) -> None:
    target = create_department(db, "Target")
    root = create_department(db, "Root")
    child = create_department(db, "Child", parent_id=root.id)
    root_employee = create_employee(db, root.id, "Root Employee")
    child_employee = create_employee(db, child.id, "Child Employee")
    target_id = target.id
    root_id = root.id
    child_id = child.id
    root_employee_id = root_employee.id
    child_employee_id = child_employee.id

    assert client.delete(f"/api/v1/departments/{root_id}?mode=reassign").status_code == 422
    response = client.delete(
        f"/api/v1/departments/{root_id}?mode=reassign&reassign_to_department_id={target_id}"
    )
    assert response.status_code == 204
    db.expire_all()
    reassigned = crud.employee.get(db, id=root_employee_id)
    child_employee_after_delete = crud.employee.get(db, id=child_employee_id)
    child_after_delete = crud.department.get(db, id=child_id)
    assert reassigned.department_id == target_id
    assert child_employee_after_delete.department_id == child_id
    assert child_after_delete.parent_id is None
    assert crud.department.get(db, id=root_id) is None
