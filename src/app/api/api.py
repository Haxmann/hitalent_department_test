from fastapi import APIRouter

from app.api.endpoints import departments, employees

api_router = APIRouter()
api_router.include_router(departments.router, prefix="/departments", tags=["departments"])
api_router.include_router(employees.router, prefix="/employees", tags=["employees"])

