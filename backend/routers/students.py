from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Student, Course, Semester, Section, AcademicYear
from schemas import StudentCreate, StudentUpdate, StudentResponse
from services.auth_service import require_roles

router = APIRouter(
    prefix="/api/students",
    tags=["Student Management"]
)

WRITE_ROLES = ("super_admin", "college_admin")
READ_ROLES = ("super_admin", "college_admin", "hod", "faculty")


def validate_academic_allocation(data, db):
    course = db.query(Course).filter(
        Course.id == data.course_id,
        Course.is_active == True
    ).first()

    if not course:
        raise HTTPException(400, "Active course not found")

    semester = db.query(Semester).filter(
        Semester.id == data.semester_id,
        Semester.is_active == True,
        Semester.course_id == data.course_id
    ).first()

    if not semester:
        raise HTTPException(
            400,
            "Active semester does not belong to the selected course"
        )

    academic_year = db.query(AcademicYear).filter(
        AcademicYear.id == data.academic_year_id
    ).first()

    if not academic_year or semester.academic_year_id != data.academic_year_id:
        raise HTTPException(400, "Academic year does not match the semester")

    if data.section_id is not None:
        section = db.query(Section).filter(
            Section.id == data.section_id,
            Section.semester_id == data.semester_id,
            Section.is_active == True
        ).first()

        if not section:
            raise HTTPException(
                400,
                "Active section does not belong to the selected semester"
            )


@router.post(
    "/",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_student(
    student_data: StudentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    existing = db.query(Student).filter(
        Student.admission_number == student_data.admission_number
    ).first()

    if existing:
        raise HTTPException(400, "Admission number already exists")

    validate_academic_allocation(student_data, db)

    student = Student(**student_data.model_dump())

    db.add(student)
    db.commit()
    db.refresh(student)

    return student


@router.get("/", response_model=list[StudentResponse])
def list_students(
    course_id: int | None = None,
    semester_id: int | None = None,
    section_id: int | None = None,
    academic_year_id: int | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    query = db.query(Student)

    if course_id is not None:
        query = query.filter(Student.course_id == course_id)

    if semester_id is not None:
        query = query.filter(Student.semester_id == semester_id)

    if section_id is not None:
        query = query.filter(Student.section_id == section_id)

    if academic_year_id is not None:
        query = query.filter(Student.academic_year_id == academic_year_id)

    if is_active is not None:
        query = query.filter(Student.is_active == is_active)

    return query.order_by(Student.admission_number).all()


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(404, "Student not found")

    return student

@router.get("/search", response_model=list[StudentResponse])
def search_students(
    q: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    search_term = f"%{q.strip()}%"

    if not q.strip():
        raise HTTPException(400, "Search term cannot be empty")

    students = db.query(Student).filter(
        (Student.admission_number.ilike(search_term)) |
        (Student.first_name.ilike(search_term)) |
        (Student.middle_name.ilike(search_term)) |
        (Student.last_name.ilike(search_term)) |
        (Student.email.ilike(search_term)) |
        (Student.phone.ilike(search_term))
    ).order_by(Student.first_name).limit(50).all()

    return students


@router.get("/lookup/{admission_number}", response_model=StudentResponse)
def get_student_by_admission_number(
    admission_number: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    student = db.query(Student).filter(
        Student.admission_number == admission_number
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student with this admission number not found"
        )

    return student

@router.put("/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: int,
    student_data: StudentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(404, "Student not found")

    update_data = student_data.model_dump(exclude_unset=True)

    allocation_fields = {
        "course_id", "semester_id", "section_id", "academic_year_id"
    }

    if allocation_fields.intersection(update_data):
        proposed = {
            "course_id": update_data.get("course_id", student.course_id),
            "semester_id": update_data.get("semester_id", student.semester_id),
            "section_id": update_data.get("section_id", student.section_id),
            "academic_year_id": update_data.get(
                "academic_year_id", student.academic_year_id
            )
        }

        class Allocation:
            pass

        allocation = Allocation()
        for key, value in proposed.items():
            setattr(allocation, key, value)

        validate_academic_allocation(allocation, db)

    for key, value in update_data.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)

    return student


@router.patch("/{student_id}/status")
def update_student_status(
    student_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(404, "Student not found")

    student.is_active = is_active

    db.commit()

    return {
        "message": "Student status updated successfully",
        "student_id": student.id,
        "is_active": student.is_active
    }
