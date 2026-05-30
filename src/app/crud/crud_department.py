from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.department import Department
from app.models.employee import Employee
from app.schemas.department import DepartmentCreate, DepartmentUpdate


class CRUDDepartment(CRUDBase[Department, DepartmentCreate, DepartmentUpdate]):
    def get_by_name(self, db: Session, *, name: str) -> Department:
        return db.query(Department).filter(Department.name == name).first()

    def get_by_name_and_parent(
        self,
        db: Session,
        *,
        name: str,
        parent_id: Optional[int],
        exclude_id: Optional[int] = None,
    ) -> Department:
        query = db.query(Department).filter(Department.name == name)
        if parent_id is None:
            query = query.filter(Department.parent_id.is_(None))
        else:
            query = query.filter(Department.parent_id == parent_id)
        if exclude_id is not None:
            query = query.filter(Department.id != exclude_id)
        return query.first()

    def get_employees(self, db: Session, *, department_id: int) -> List[Employee]:
        return (
            db.query(Employee)
            .filter(Employee.department_id == department_id)
            .order_by(Employee.created_at, Employee.full_name)
            .all()
        )

    def get_children(self, db: Session, *, department_id: int) -> List[Department]:
        return (
            db.query(Department)
            .filter(Department.parent_id == department_id)
            .order_by(Department.created_at, Department.name)
            .all()
        )

    def get_employee_counts(self, db: Session) -> List[Dict[str, Any]]:
        results = (
            db.query(
                Department.id.label("department_id"),
                Department.name.label("department_name"),
                func.count(Employee.id).label("employee_count"),
            )
            .outerjoin(Employee, Department.id == Employee.department_id)
            .group_by(Department.id, Department.name)
            .all()
        )
        return [
            {
                "department_id": row.department_id,
                "department_name": row.department_name,
                "employee_count": row.employee_count,
            }
            for row in results
        ]

    def is_descendant(self, db: Session, *, department_id: int, possible_descendant_id: int) -> bool:
        current = self.get(db, id=possible_descendant_id)
        while current and current.parent_id is not None:
            if current.parent_id == department_id:
                return True
            current = self.get(db, id=current.parent_id)
        return False

    def get_subtree_ids(self, db: Session, *, department_id: int) -> List[int]:
        ids = [department_id]
        for child in self.get_children(db, department_id=department_id):
            ids.extend(self.get_subtree_ids(db, department_id=child.id))
        return ids

    def build_tree(
        self,
        db: Session,
        *,
        department: Department,
        depth: int,
        include_employees: bool,
    ) -> Dict[str, Any]:
        children = []
        if depth > 0:
            children = [
                self.build_tree(
                    db,
                    department=child,
                    depth=depth - 1,
                    include_employees=include_employees,
                )
                for child in self.get_children(db, department_id=department.id)
            ]
        return {
            "department": department,
            "employees": self.get_employees(db, department_id=department.id) if include_employees else [],
            "children": children,
        }

    def delete_cascade(self, db: Session, *, department: Department) -> None:
        db.delete(department)
        db.commit()

    def delete_reassign(
        self,
        db: Session,
        *,
        department: Department,
        reassign_to_department_id: int,
    ) -> None:
        (
            db.query(Employee)
            .filter(Employee.department_id == department.id)
            .update({Employee.department_id: reassign_to_department_id}, synchronize_session=False)
        )
        (
            db.query(Department)
            .filter(Department.parent_id == department.id)
            .update({Department.parent_id: department.parent_id}, synchronize_session=False)
        )
        db.delete(department)
        db.commit()


department = CRUDDepartment(Department)
