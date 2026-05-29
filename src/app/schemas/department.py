from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, constr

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
