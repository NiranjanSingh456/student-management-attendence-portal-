from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Section, Semester
from schemas import (
    SectionCreate,
    SectionUpdate,
    SectionResponse
)
from services.auth_service import require_roles


router = APIRouter(
    prefix="/api/sections",
    tags=["Section Management"]
)


# CREATE SECTION
@router.post(
    "/",
    response_model=SectionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_section(
    section_data: SectionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    semester = db.query(Semester).filter(
        Semester.id == section_data.semester_id,
        Semester.is_active == True
    ).first()

    if not semester:
        raise HTTPException(
            status_code=404,
            detail="Active semester not found."
        )

    existing = db.query(Section).filter(
        Section.semester_id == section_data.semester_id,
        Section.section_name == section_data.section_name
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Section already exists for this semester."
        )

    section = Section(**section_data.model_dump())

    db.add(section)
    db.commit()
    db.refresh(section)

    return section


# GET ALL SECTIONS
@router.get("/", response_model=list[SectionResponse])
def get_sections(
    semester_id: int | None = None,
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
    query = db.query(Section)

    if semester_id is not None:
        query = query.filter(
            Section.semester_id == semester_id
        )

    return query.order_by(
        Section.semester_id,
        Section.section_name
    ).all()


# GET SECTION BY ID
@router.get("/{section_id}", response_model=SectionResponse)
def get_section(
    section_id: int,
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
    section = db.query(Section).filter(
        Section.id == section_id
    ).first()

    if not section:
        raise HTTPException(
            status_code=404,
            detail="Section not found."
        )

    return section


# UPDATE SECTION
@router.put("/{section_id}", response_model=SectionResponse)
def update_section(
    section_id: int,
    section_data: SectionUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    section = db.query(Section).filter(
        Section.id == section_id
    ).first()

    if not section:
        raise HTTPException(
            status_code=404,
            detail="Section not found."
        )

    update_data = section_data.model_dump(exclude_unset=True)

    new_name = update_data.get(
        "section_name",
        section.section_name
    )

    duplicate = db.query(Section).filter(
        Section.semester_id == section.semester_id,
        Section.section_name == new_name,
        Section.id != section_id
    ).first()

    if duplicate:
        raise HTTPException(
            status_code=400,
            detail="Section name already exists in this semester."
        )

    for field, value in update_data.items():
        setattr(section, field, value)

    db.commit()
    db.refresh(section)

    return section


# ACTIVATE / DEACTIVATE SECTION
@router.patch("/{section_id}/status", response_model=SectionResponse)
def update_section_status(
    section_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    section = db.query(Section).filter(
        Section.id == section_id
    ).first()

    if not section:
        raise HTTPException(
            status_code=404,
            detail="Section not found."
        )

    section.is_active = is_active

    db.commit()
    db.refresh(section)

    return section