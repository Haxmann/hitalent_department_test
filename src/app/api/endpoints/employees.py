from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.api import deps

router = APIRouter()


@router.get("/", response_model=List[schemas.Employee])
def read_employees(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    employees = crud.employee.get_multi(db, skip=skip, limit=limit)
    return employees


@router.post("/", response_model=schemas.Employee)
def create_employee(
    *,
    db: Session = Depends(deps.get_db),
    employee_in: schemas.EmployeeCreate,
) -> Any:
    if not crud.department.get(db, id=employee_in.department_id):
        raise HTTPException(status_code=404, detail="Department not found")
    return crud.employee.create(db, obj_in=employee_in)


@router.get("/{id}", response_model=schemas.Employee)
def read_employee(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
) -> Any:
    employee = crud.employee.get(db, id=id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@router.delete("/{id}", response_model=schemas.Employee)
def delete_employee(
    *,
    db: Session = Depends(deps.get_db),
    id: int,
) -> Any:
    employee = crud.employee.get(db, id=id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    employee = crud.employee.remove(db, id=id)
    return employee
