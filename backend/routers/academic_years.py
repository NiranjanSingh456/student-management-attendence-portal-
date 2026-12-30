from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import AcademicYear
from schemas import (
    AcademicYearCreate,
    AcademicYearUpdate,
    AcademicYearResponse
)
from services.auth_service import require_roles


router = APIRouter(
    prefix="/api/academic-years",
    tags=["Academic Year Management"]
)


# CREATE ACADEMIC YEAR
@router.post(
    "/",
    response_model=AcademicYearResponse,
    status_code=status.HTTP_201_CREATED
)
def create_academic_year(
    year_data: AcademicYearCreate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    if year_data.end_date <= year_data.start_date:
        raise HTTPException(
            status_code=400,
            detail="End date must be after start date."
        )

    existing = db.query(AcademicYear).filter(
        AcademicYear.name == year_data.name
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Academic year already exists."
        )

    overlapping = db.query(AcademicYear).filter(
        AcademicYear.start_date <= year_data.end_date,
        AcademicYear.end_date >= year_data.start_date
    ).first()

    if overlapping:
        raise HTTPException(
            status_code=400,
            detail="This academic year overlaps with an existing year."
        )

    academic_year = AcademicYear(
        **year_data.model_dump()
    )

    db.add(academic_year)
    db.commit()
    db.refresh(academic_year)

    return academic_year


# GET ALL ACADEMIC YEARS
@router.get("/", response_model=list[AcademicYearResponse])
def get_academic_years(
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
    return db.query(AcademicYear).order_by(
        AcademicYear.start_date.desc()
    ).all()


# GET ACADEMIC YEAR BY ID
@router.get("/{year_id}", response_model=AcademicYearResponse)
def get_academic_year(
    year_id: int,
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
    year = db.query(AcademicYear).filter(
        AcademicYear.id == year_id
    ).first()

    if not year:
        raise HTTPException(
            status_code=404,
            detail="Academic year not found."
        )

    return year


# UPDATE ACADEMIC YEAR
@router.put("/{year_id}", response_model=AcademicYearResponse)
def update_academic_year(
    year_id: int,
    year_data: AcademicYearUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    year = db.query(AcademicYear).filter(
        AcademicYear.id == year_id
    ).first()

    if not year:
        raise HTTPException(
            status_code=404,
            detail="Academic year not found."
        )

    update_data = year_data.model_dump(exclude_unset=True)

    new_start = update_data.get("start_date", year.start_date)
    new_end = update_data.get("end_date", year.end_date)

    if new_end <= new_start:
        raise HTTPException(
            status_code=400,
            detail="End date must be after start date."
        )

    new_name = update_data.get("name", year.name)

    duplicate_name = db.query(AcademicYear).filter(
        AcademicYear.name == new_name,
        AcademicYear.id != year_id
    ).first()

    if duplicate_name:
        raise HTTPException(
            status_code=400,
            detail="Academic year name already exists."
        )

    overlapping = db.query(AcademicYear).filter(
        AcademicYear.id != year_id,
        AcademicYear.start_date <= new_end,
        AcademicYear.end_date >= new_start
    ).first()

    if overlapping:
        raise HTTPException(
            status_code=400,
            detail="This academic year overlaps with another year."
        )

    make_current = update_data.pop("is_current", None)

    for field, value in update_data.items():
        setattr(year, field, value)

    if make_current is True:
        db.query(AcademicYear).filter(
            AcademicYear.id != year_id
        ).update({"is_current": False})

        year.is_current = True

    elif make_current is False:
        year.is_current = False

    db.commit()
    db.refresh(year)

    return year


# SET CURRENT ACADEMIC YEAR
@router.patch(
    "/{year_id}/set-current",
    response_model=AcademicYearResponse
)
def set_current_academic_year(
    year_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin")
    )
):
    year = db.query(AcademicYear).filter(
        AcademicYear.id == year_id
    ).first()

    if not year:
        raise HTTPException(
            status_code=404,
            detail="Academic year not found."
        )

    db.query(AcademicYear).update(
        {"is_current": False}
    )

    year.is_current = True

    db.commit()
    db.refresh(year)

    return year