from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeCreateInDepartment, EmployeeUpdate


class CRUDEmployee(CRUDBase[Employee, EmployeeCreate, EmployeeUpdate]):
    def get_by_full_name(self, db: Session, *, full_name: str) -> Employee:
        return db.query(Employee).filter(Employee.full_name == full_name).first()

    def create_for_department(
        self, db: Session, *, department_id: int, obj_in: EmployeeCreateInDepartment
    ) -> Employee:
        obj_in_data = obj_in.model_dump() if hasattr(obj_in, "model_dump") else obj_in.dict()
        db_obj = Employee(department_id=department_id, **obj_in_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj


employee = CRUDEmployee(Employee)
