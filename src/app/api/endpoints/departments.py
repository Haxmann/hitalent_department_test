from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.api import deps

router = APIRouter()


def _validate_parent(db: Session, parent_id: Optional[int]) -> None:
    if parent_id is not None and not crud.department.get(db, id=parent_id):
        raise HTTPException(status_code=404, detail="Parent department not found")


def _validate_unique_name(
    db: Session, *, name: str, parent_id: Optional[int], exclude_id: Optional[int] = None
) -> None:
    if crud.department.get_by_name_and_parent(
        db, name=name, parent_id=parent_id, exclude_id=exclude_id
    ):
        raise HTTPException(
            status_code=409,
            detail="Department with this name already exists in the same parent department.",
        )

@router.get("/", response_model=List[schemas.Department])
def read_departments(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    departments = crud.department.get_multi(db, skip=skip, limit=limit)
    return departments


@router.post("/", response_model=schemas.Department)
def create_department(
    *,
    db: Session = Depends(deps.get_db),
    department_in: schemas.DepartmentCreate,
) -> Any:
    _validate_parent(db, department_in.parent_id)
    _validate_unique_name(db, name=department_in.name, parent_id=department_in.parent_id)
    return crud.department.create(db, obj_in=department_in)


@router.post("/{id}/employees/", response_model=schemas.Employee)
def create_department_employee(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
    employee_in: schemas.EmployeeCreateInDepartment,
) -> Any:
    department = crud.department.get(db, id=id)
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    return crud.employee.create_for_department(db, department_id=id, obj_in=employee_in)


@router.get("/{id}/employees", response_model=List[schemas.Employee])
def read_department_employees(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
) -> Any:
    department = crud.department.get(db, id=id)
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    return crud.department.get_employees(db, department_id=id)


@router.get("/{id}", response_model=schemas.DepartmentTree)
def read_department(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
    depth: int = Query(1, ge=0, le=5),
    include_employees: bool = True,
) -> Any:
    department = crud.department.get(db, id=id)
    if not department:
        raise HTTPException(
            status_code=404,
            detail="The department with this id does not exist in the system.",
        )
    return crud.department.build_tree(
        db, department=department, depth=depth, include_employees=include_employees
    )


@router.patch("/{id}", response_model=schemas.Department)
def update_department(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
    department_in: schemas.DepartmentUpdate,
) -> Any:
    department = crud.department.get(db, id=id)
    if not department:
        raise HTTPException(
            status_code=404,
            detail="The department with this id does not exist in the system.",
        )

    update_data = department_in.model_dump(exclude_unset=True)
    target_parent_id = update_data.get("parent_id", department.parent_id)
    target_name = update_data.get("name", department.name)

    if target_parent_id == id:
        raise HTTPException(status_code=400, detail="Department cannot be its own parent")
    _validate_parent(db, target_parent_id)
    if target_parent_id is not None and crud.department.is_descendant(
        db, department_id=id, possible_descendant_id=target_parent_id
    ):
        raise HTTPException(status_code=409, detail="Department cannot be moved into its subtree")
    _validate_unique_name(db, name=target_name, parent_id=target_parent_id, exclude_id=id)

    return crud.department.update(db, db_obj=department, obj_in=department_in)


@router.put("/{id}", response_model=schemas.Department)
def replace_department(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
    department_in: schemas.DepartmentUpdate,
) -> Any:
    return update_department(db=db, id=id, department_in=department_in)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
    mode: str = Query("cascade", pattern="^(cascade|reassign)$"),
    reassign_to_department_id: Optional[int] = None,
) -> Response:
    department = crud.department.get(db, id=id)
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    if mode == "cascade":
        crud.department.delete_cascade(db, department=department)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    if reassign_to_department_id is None:
        raise HTTPException(
            status_code=422,
            detail="reassign_to_department_id is required when mode=reassign",
        )
    if reassign_to_department_id == id:
        raise HTTPException(status_code=400, detail="Cannot reassign to the deleted department")

    target_department = crud.department.get(db, id=reassign_to_department_id)
    if not target_department:
        raise HTTPException(status_code=404, detail="Reassign target department not found")
    crud.department.delete_reassign(
        db, department=department, reassign_to_department_id=reassign_to_department_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/employees/count", response_model=List[schemas.DepartmentEmployeeCount])
def read_department_employee_counts(
    db: Session = Depends(deps.get_db),
) -> Any:
    return crud.department.get_employee_counts(db)


