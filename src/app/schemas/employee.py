from pydantic import BaseModel, ConfigDict, constr
from typing import Optional
from datetime import datetime, date

TrimmedString = constr(strip_whitespace=True, min_length=1, max_length=200)

class EmployeeBase(BaseModel):
    department_id: int
    full_name: TrimmedString
    position: TrimmedString
    hired_at: Optional[date] = None

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeCreateInDepartment(BaseModel):
    full_name: TrimmedString
    position: TrimmedString
    hired_at: Optional[date] = None

class EmployeeUpdate(BaseModel):
    department_id: Optional[int] = None
    full_name: Optional[TrimmedString] = None
    position: Optional[TrimmedString] = None
    hired_at: Optional[date] = None

class EmployeeInDBBase(EmployeeBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class Employee(EmployeeInDBBase):
    pass

class EmployeeInDB(EmployeeInDBBase):
    pass
