from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Faculty, Department
from schemas import FacultyCreate, FacultyUpdate, FacultyResponse
from services.auth_service import require_roles

router = APIRouter(
    prefix="/api/faculty",
    tags=["Faculty Management"]
)

WRITE_ROLES = ("super_admin", "college_admin")
READ_ROLES = ("super_admin", "college_admin", "hod", "faculty")


@router.post(
    "/",
    response_model=FacultyResponse,
    status_code=status.HTTP_201_CREATED
)
def create_faculty(
    faculty_data: FacultyCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    existing_employee = db.query(Faculty).filter(
        Faculty.employee_id == faculty_data.employee_id
    ).first()

    if existing_employee:
        raise HTTPException(400, "Employee ID already exists")

    existing_email = db.query(Faculty).filter(
        Faculty.email == faculty_data.email
    ).first()

    if existing_email:
        raise HTTPException(400, "Faculty email already exists")

    department = db.query(Department).filter(
        Department.id == faculty_data.department_id,
        Department.is_active == True
    ).first()

    if not department:
        raise HTTPException(400, "Active department not found")

    faculty = Faculty(**faculty_data.model_dump())

    db.add(faculty)
    db.commit()
    db.refresh(faculty)

    return faculty


@router.get("/", response_model=list[FacultyResponse])
def list_faculty(
    department_id: int | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    query = db.query(Faculty)

    if department_id is not None:
        query = query.filter(Faculty.department_id == department_id)

    if is_active is not None:
        query = query.filter(Faculty.is_active == is_active)

    return query.order_by(Faculty.first_name).all()


@router.get("/{faculty_id}", response_model=FacultyResponse)
def get_faculty(
    faculty_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    faculty = db.query(Faculty).filter(
        Faculty.id == faculty_id
    ).first()

    if not faculty:
        raise HTTPException(404, "Faculty not found")

    return faculty


@router.put("/{faculty_id}", response_model=FacultyResponse)
def update_faculty(
    faculty_id: int,
    faculty_data: FacultyUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    faculty = db.query(Faculty).filter(
        Faculty.id == faculty_id
    ).first()

    if not faculty:
        raise HTTPException(404, "Faculty not found")

    update_data = faculty_data.model_dump(exclude_unset=True)

    new_email = update_data.get("email")

    if new_email and new_email != faculty.email:
        duplicate = db.query(Faculty).filter(
            Faculty.email == new_email,
            Faculty.id != faculty_id
        ).first()

        if duplicate:
            raise HTTPException(400, "Faculty email already exists")

    if "department_id" in update_data:
        department = db.query(Department).filter(
            Department.id == update_data["department_id"],
            Department.is_active == True
        ).first()

        if not department:
            raise HTTPException(400, "Active department not found")

    for key, value in update_data.items():
        setattr(faculty, key, value)

    db.commit()
    db.refresh(faculty)

    return faculty


@router.patch("/{faculty_id}/status")
def update_faculty_status(
    faculty_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    faculty = db.query(Faculty).filter(
        Faculty.id == faculty_id
    ).first()

    if not faculty:
        raise HTTPException(404, "Faculty not found")

    faculty.is_active = is_active

    db.commit()

    return {
        "message": "Faculty status updated successfully",
        "faculty_id": faculty.id,
        "is_active": faculty.is_active
    }