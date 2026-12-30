from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Department
from schemas import (
    DepartmentCreate,
    DepartmentUpdate,
    DepartmentResponse
)
from services.auth_service import require_roles


router = APIRouter(
    prefix="/api/departments",
    tags=["Department Management"]
)


# CREATE DEPARTMENT
@router.post(
    "/",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_department(
    department_data: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    existing = db.query(Department).filter(
        Department.department_code == department_data.department_code
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Department code already exists."
        )

    department = Department(**department_data.model_dump())

    db.add(department)
    db.commit()
    db.refresh(department)

    return department


# GET ALL DEPARTMENTS
@router.get("/", response_model=list[DepartmentResponse])
def get_departments(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            "super_admin",
            "college_admin",
            "hod",
            "faculty"
        )
    )
):
    return db.query(Department).order_by(
        Department.name
    ).all()


# GET DEPARTMENT BY ID
@router.get("/{department_id}", response_model=DepartmentResponse)
def get_department(
    department_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles(
            "super_admin",
            "college_admin",
            "hod",
            "faculty"
        )
    )
):
    department = db.query(Department).filter(
        Department.id == department_id
    ).first()

    if not department:
        raise HTTPException(
            status_code=404,
            detail="Department not found."
        )

    return department


# UPDATE DEPARTMENT
@router.put("/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: int,
    department_data: DepartmentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    department = db.query(Department).filter(
        Department.id == department_id
    ).first()

    if not department:
        raise HTTPException(
            status_code=404,
            detail="Department not found."
        )

    update_data = department_data.model_dump(exclude_unset=True)

    if "department_code" in update_data:
        existing = db.query(Department).filter(
            Department.department_code == update_data["department_code"],
            Department.id != department_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Department code already exists."
            )

    for field, value in update_data.items():
        setattr(department, field, value)

    db.commit()
    db.refresh(department)

    return department


# ACTIVATE / DEACTIVATE DEPARTMENT
@router.patch("/{department_id}/status", response_model=DepartmentResponse)
def update_department_status(
    department_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    department = db.query(Department).filter(
        Department.id == department_id
    ).first()

    if not department:
        raise HTTPException(
            status_code=404,
            detail="Department not found."
        )

    department.is_active = is_active

    db.commit()
    db.refresh(department)

    return department