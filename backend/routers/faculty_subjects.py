from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import FacultySubject, Faculty, Subject
from services.auth_service import require_roles

router = APIRouter(
    prefix="/api/faculty-subjects",
    tags=["Faculty Subject Assignment"]
)

WRITE_ROLES = ("super_admin", "college_admin")
READ_ROLES = ("super_admin", "college_admin", "hod", "faculty")


@router.post("/", status_code=status.HTTP_201_CREATED)
def assign_subject(
    faculty_id: int,
    subject_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    faculty = db.query(Faculty).filter(
        Faculty.id == faculty_id,
        Faculty.is_active == True
    ).first()

    if not faculty:
        raise HTTPException(404, "Active faculty not found")

    subject = db.query(Subject).filter(
        Subject.id == subject_id,
        Subject.is_active == True
    ).first()

    if not subject:
        raise HTTPException(404, "Active subject not found")

    if faculty.department_id != subject.semester.course.department_id:
        raise HTTPException(
            400,
            "Faculty and subject must belong to the same department"
        )

    existing = db.query(FacultySubject).filter(
        FacultySubject.faculty_id == faculty_id,
        FacultySubject.subject_id == subject_id
    ).first()

    if existing:
        if existing.is_active:
            raise HTTPException(400, "Subject already assigned to faculty")

        existing.is_active = True
        db.commit()
        db.refresh(existing)

        return {
            "message": "Subject assignment reactivated",
            "assignment_id": existing.id
        }

    assignment = FacultySubject(
        faculty_id=faculty_id,
        subject_id=subject_id
    )

    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return {
        "message": "Subject assigned successfully",
        "assignment_id": assignment.id,
        "faculty_id": faculty_id,
        "subject_id": subject_id
    }


@router.get("/")
def list_assignments(
    faculty_id: int | None = None,
    subject_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    query = db.query(FacultySubject).filter(
        FacultySubject.is_active == True
    )

    if faculty_id is not None:
        query = query.filter(
            FacultySubject.faculty_id == faculty_id
        )

    if subject_id is not None:
        query = query.filter(
            FacultySubject.subject_id == subject_id
        )

    assignments = query.order_by(FacultySubject.id.desc()).all()

    return [
        {
            "id": item.id,
            "faculty_id": item.faculty_id,
            "faculty_name": (
                f"{item.faculty.first_name} {item.faculty.last_name}"
            ),
            "employee_id": item.faculty.employee_id,
            "subject_id": item.subject_id,
            "subject_code": item.subject.subject_code,
            "subject_name": item.subject.subject_name,
            "semester_id": item.subject.semester_id,
            "department_id": item.faculty.department_id,
            "is_active": item.is_active
        }
        for item in assignments
    ]


@router.delete("/{assignment_id}")
def remove_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    assignment = db.query(FacultySubject).filter(
        FacultySubject.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(404, "Assignment not found")

    assignment.is_active = False

    db.commit()

    return {
        "message": "Faculty subject assignment removed successfully"
    }