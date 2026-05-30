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
