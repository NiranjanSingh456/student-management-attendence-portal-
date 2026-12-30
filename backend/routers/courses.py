from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Course, Department
from schemas import CourseCreate, CourseUpdate, CourseResponse
from services.auth_service import require_roles


router = APIRouter(
    prefix="/api/courses",
    tags=["Course Management"]
)


# CREATE COURSE
@router.post(
    "/",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_course(
    course_data: CourseCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    department = db.query(Department).filter(
        Department.id == course_data.department_id,
        Department.is_active == True
    ).first()

    if not department:
        raise HTTPException(
            status_code=404,
            detail="Active department not found."
        )

    existing = db.query(Course).filter(
        Course.course_code == course_data.course_code
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Course code already exists."
        )

    course = Course(**course_data.model_dump())

    db.add(course)
    db.commit()
    db.refresh(course)

    return course


# GET ALL COURSES
@router.get("/", response_model=list[CourseResponse])
def get_courses(
    department_id: int | None = None,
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
    query = db.query(Course)

    if department_id is not None:
        query = query.filter(
            Course.department_id == department_id
        )

    return query.order_by(Course.course_name).all()


# GET COURSE BY ID
@router.get("/{course_id}", response_model=CourseResponse)
def get_course(
    course_id: int,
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
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    return course


# UPDATE COURSE
@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: int,
    course_data: CourseUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    update_data = course_data.model_dump(exclude_unset=True)

    if "department_id" in update_data:
        department = db.query(Department).filter(
            Department.id == update_data["department_id"],
            Department.is_active == True
        ).first()

        if not department:
            raise HTTPException(
                status_code=404,
                detail="Active department not found."
            )

    if "course_code" in update_data:
        existing = db.query(Course).filter(
            Course.course_code == update_data["course_code"],
            Course.id != course_id
        ).first()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Course code already exists."
            )

    for field, value in update_data.items():
        setattr(course, field, value)

    db.commit()
    db.refresh(course)

    return course


# ACTIVATE / DEACTIVATE COURSE
@router.patch("/{course_id}/status", response_model=CourseResponse)
def update_course_status(
    course_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    course.is_active = is_active

    db.commit()
    db.refresh(course)

    return course