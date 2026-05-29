from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, constr

from app.schemas.employee import Employee

DepartmentName = constr(strip_whitespace=True, min_length=1, max_length=200)

class DepartmentBase(BaseModel):
    name: DepartmentName
    parent_id: Optional[int] = None

class DepartmentCreate(DepartmentBase):
    pass

class DepartmentUpdate(BaseModel):
    name: Optional[DepartmentName] = None
    parent_id: Optional[int] = None

class DepartmentInDBBase(DepartmentBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class Department(DepartmentInDBBase):
    pass

class DepartmentInDB(DepartmentInDBBase):
    pass

class DepartmentEmployeeCount(BaseModel):
    department_id: int
    department_name: str
    employee_count: int

class DepartmentTree(BaseModel):
    department: Department
    employees: List[Employee] = Field(default_factory=list)
    children: List["DepartmentTree"] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)

DepartmentTree.model_rebuild()
