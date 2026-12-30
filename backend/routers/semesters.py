from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Semester, Course, AcademicYear
from schemas import (
    SemesterCreate,
    SemesterUpdate,
    SemesterResponse
)
from services.auth_service import require_roles


router = APIRouter(
    prefix="/api/semesters",
    tags=["Semester Management"]
)


# CREATE SEMESTER
@router.post(
    "/",
    response_model=SemesterResponse,
    status_code=status.HTTP_201_CREATED
)
def create_semester(
    semester_data: SemesterCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    course = db.query(Course).filter(
        Course.id == semester_data.course_id,
        Course.is_active == True
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Active course not found."
        )

    academic_year = db.query(AcademicYear).filter(
        AcademicYear.id == semester_data.academic_year_id
    ).first()

    if not academic_year:
        raise HTTPException(
            status_code=404,
            detail="Academic year not found."
        )

    if semester_data.end_date <= semester_data.start_date:
        raise HTTPException(
            status_code=400,
            detail="End date must be after start date."
        )

    if semester_data.semester_number > course.duration_years * 2:
        raise HTTPException(
            status_code=400,
            detail="Semester number exceeds the course duration."
        )

    existing = db.query(Semester).filter(
        Semester.course_id == semester_data.course_id,
        Semester.academic_year_id == semester_data.academic_year_id,
        Semester.semester_number == semester_data.semester_number
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="This semester already exists for this course and academic year."
        )

    semester = Semester(**semester_data.model_dump())

    db.add(semester)
    db.commit()
    db.refresh(semester)

    return semester


# GET ALL SEMESTERS
@router.get("/", response_model=list[SemesterResponse])
def get_semesters(
    course_id: int | None = None,
    academic_year_id: int | None = None,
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
    query = db.query(Semester)

    if course_id is not None:
        query = query.filter(
            Semester.course_id == course_id
        )

    if academic_year_id is not None:
        query = query.filter(
            Semester.academic_year_id == academic_year_id
        )

    return query.order_by(
        Semester.course_id,
        Semester.semester_number
    ).all()


# GET SEMESTER BY ID
@router.get("/{semester_id}", response_model=SemesterResponse)
def get_semester(
    semester_id: int,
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
    semester = db.query(Semester).filter(
        Semester.id == semester_id
    ).first()

    if not semester:
        raise HTTPException(
            status_code=404,
            detail="Semester not found."
        )

    return semester


# UPDATE SEMESTER
@router.put("/{semester_id}", response_model=SemesterResponse)
def update_semester(
    semester_id: int,
    semester_data: SemesterUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    semester = db.query(Semester).filter(
        Semester.id == semester_id
    ).first()

    if not semester:
        raise HTTPException(
            status_code=404,
            detail="Semester not found."
        )

    update_data = semester_data.model_dump(exclude_unset=True)

    new_number = update_data.get(
        "semester_number",
        semester.semester_number
    )

    new_year_id = update_data.get(
        "academic_year_id",
        semester.academic_year_id
    )

    new_start = update_data.get(
        "start_date",
        semester.start_date
    )

    new_end = update_data.get(
        "end_date",
        semester.end_date
    )

    if new_end <= new_start:
        raise HTTPException(
            status_code=400,
            detail="End date must be after start date."
        )

    course = db.query(Course).filter(
        Course.id == semester.course_id
    ).first()

    if new_number > course.duration_years * 2:
        raise HTTPException(
            status_code=400,
            detail="Semester number exceeds the course duration."
        )

    academic_year = db.query(AcademicYear).filter(
        AcademicYear.id == new_year_id
    ).first()

    if not academic_year:
        raise HTTPException(
            status_code=404,
            detail="Academic year not found."
        )

    duplicate = db.query(Semester).filter(
        Semester.course_id == semester.course_id,
        Semester.academic_year_id == new_year_id,
        Semester.semester_number == new_number,
        Semester.id != semester_id
    ).first()

    if duplicate:
        raise HTTPException(
            status_code=400,
            detail="This semester already exists."
        )

    for field, value in update_data.items():
        setattr(semester, field, value)

    db.commit()
    db.refresh(semester)

    return semester


# ACTIVATE / DEACTIVATE SEMESTER
@router.patch("/{semester_id}/status", response_model=SemesterResponse)
def update_semester_status(
    semester_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    semester = db.query(Semester).filter(
        Semester.id == semester_id
    ).first()

    if not semester:
        raise HTTPException(
            status_code=404,
            detail="Semester not found."
        )

    semester.is_active = is_active

    db.commit()
    db.refresh(semester)

    return semester