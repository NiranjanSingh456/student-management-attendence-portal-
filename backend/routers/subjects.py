from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Subject, Semester
from schemas import SubjectCreate, SubjectUpdate, SubjectResponse
from services.auth_service import get_current_user, require_roles

router = APIRouter(
    prefix="/api/subjects",
    tags=["Subject Management"]
)


@router.post(
    "/",
    response_model=SubjectResponse,
    status_code=status.HTTP_201_CREATED
)
def create_subject(
    subject_data: SubjectCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("super_admin", "college_admin"))
):
    semester = db.query(Semester).filter(
        Semester.id == subject_data.semester_id,
        Semester.is_active == True
    ).first()

    if not semester:
        raise HTTPException(
            status_code=404,
            detail="Active semester not found"
        )

    existing = db.query(Subject).filter(
        Subject.subject_code == subject_data.subject_code
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Subject code already exists"
        )

    subject = Subject(**subject_data.model_dump())

    db.add(subject)
    db.commit()
    db.refresh(subject)

    return subject


@router.get("/", response_model=list[SubjectResponse])
def list_subjects(
    semester_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin", "hod", "faculty")
    )
):
    query = db.query(Subject)

    if semester_id is not None:
        query = query.filter(Subject.semester_id == semester_id)

    return query.order_by(Subject.subject_name).all()


@router.get("/{subject_id}", response_model=SubjectResponse)
def get_subject(
    subject_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin", "hod", "faculty")
    )
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id
    ).first()

    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    return subject


@router.put("/{subject_id}", response_model=SubjectResponse)
def update_subject(
    subject_id: int,
    subject_data: SubjectUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("super_admin", "college_admin"))
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id
    ).first()

    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    update_data = subject_data.model_dump(exclude_unset=True)

    new_code = update_data.get("subject_code")

    if new_code and new_code != subject.subject_code:
        duplicate = db.query(Subject).filter(
            Subject.subject_code == new_code,
            Subject.id != subject_id
        ).first()

        if duplicate:
            raise HTTPException(
                status_code=400,
                detail="Subject code already exists"
            )

    for key, value in update_data.items():
        setattr(subject, key, value)

    db.commit()
    db.refresh(subject)

    return subject


@router.patch("/{subject_id}/status")
def update_subject_status(
    subject_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("super_admin", "college_admin"))
):
    subject = db.query(Subject).filter(
        Subject.id == subject_id
    ).first()

    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    subject.is_active = is_active

    db.commit()

    return {
        "message": "Subject status updated successfully",
        "subject_id": subject.id,
        "is_active": subject.is_active
    }