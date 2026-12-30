from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from models import AttendanceRecord
from config import settings
from schemas import StudentAttendanceSummary

from database import get_db
from models import (
    AttendanceSession,
    AttendanceRecord,
    Student,
    Faculty,
    Subject,
    Semester,
    Section,
    FacultySubject
)
from schemas import (
    AttendanceSessionCreate,
    AttendanceSessionResponse
)
from services.auth_service import require_roles

router = APIRouter(
    prefix="/api/attendance",
    tags=["Attendance Management"]
)

WRITE_ROLES = ("super_admin", "college_admin", "hod", "faculty")
READ_ROLES = ("super_admin", "college_admin", "hod", "faculty")


@router.post(
    "/mark",
    response_model=AttendanceSessionResponse,
    status_code=status.HTTP_201_CREATED
)
def mark_attendance(
    attendance_data: AttendanceSessionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*WRITE_ROLES))
):
    from datetime import datetime, timezone, timedelta
    if attendance_data.attendance_date > datetime.now(timezone(timedelta(hours=5, minutes=30))).date():
        raise HTTPException(400, "Future attendance is not permitted")
    # Validate faculty
    faculty = db.query(Faculty).filter(
        Faculty.id == attendance_data.faculty_id,
        Faculty.is_active == True
    ).first()

    if not faculty:
        raise HTTPException(404, "Active faculty not found")

    # Faculty users can only mark attendance for their own profile.
    if current_user.role.name == "faculty":
        if faculty.user_id != current_user.id:
            raise HTTPException(
                403,
                "You can only mark attendance using your own faculty profile"
            )

    # Validate subject
    subject = db.query(Subject).filter(
        Subject.id == attendance_data.subject_id,
        Subject.is_active == True
    ).first()

    if not subject:
        raise HTTPException(404, "Active subject not found")

    from datetime import datetime, timezone, timedelta
    if attendance_data.attendance_date > datetime.now(timezone(timedelta(hours=5, minutes=30))).date():
        raise HTTPException(400, "Future attendance is not permitted")
    # Validate faculty-subject assignment
    assignment = db.query(FacultySubject).filter(
        FacultySubject.faculty_id == attendance_data.faculty_id,
        FacultySubject.subject_id == attendance_data.subject_id,
        FacultySubject.is_active == True
    ).first()

    if not assignment:
        raise HTTPException(
            403,
            "Faculty is not assigned to this subject"
        )

    # Validate semester
    semester = db.query(Semester).filter(
        Semester.id == attendance_data.semester_id,
        Semester.is_active == True,
        Semester.course_id == subject.semester.course_id
    ).first()

    if not semester or semester.id != subject.semester_id:
        raise HTTPException(
            400,
            "Subject does not belong to the selected semester"
        )

    # Validate section
    section = db.query(Section).filter(
        Section.id == attendance_data.section_id,
        Section.semester_id == attendance_data.semester_id,
        Section.is_active == True
    ).first()

    if not section:
        raise HTTPException(
            400,
            "Active section does not belong to the selected semester"
        )

    # Prevent duplicate attendance session
    existing_session = db.query(AttendanceSession).filter(

        AttendanceSession.section_id == attendance_data.section_id,
        AttendanceSession.attendance_date == attendance_data.attendance_date,
        AttendanceSession.period_number == attendance_data.period_number
    ).first()

    if existing_session:
        raise HTTPException(
            409,
            "Attendance has already been marked for this subject, section, date and period"
        )

    # Validate all students before saving
    student_ids = [record.student_id for record in attendance_data.records]

    if len(student_ids) != len(set(student_ids)):
        raise HTTPException(
            400,
            "Duplicate student IDs found in attendance records"
        )

    students = db.query(Student).filter(

        Student.course_id == subject.semester.course_id,
        Student.semester_id == attendance_data.semester_id,
        Student.section_id == attendance_data.section_id,
        Student.is_active == True
    ).all()

    valid_student_ids = {student.id for student in students}

    if valid_student_ids != set(student_ids):
        raise HTTPException(
            400,
            "Include every active student in the selected section exactly once"
        )

    # Create attendance session and records
    session = AttendanceSession(
        subject_id=attendance_data.subject_id,
        faculty_id=attendance_data.faculty_id,
        semester_id=attendance_data.semester_id,
        section_id=attendance_data.section_id,
        attendance_date=attendance_data.attendance_date,
        period_number=attendance_data.period_number,
        remarks=attendance_data.remarks
    )

    session.records = [
        AttendanceRecord(
            student_id=record.student_id,
            status=record.status,
            remarks=record.remarks
        )
        for record in attendance_data.records
    ]

    try:
        db.add(session)
        db.commit()
        db.refresh(session)
    except Exception:
        db.rollback()
        raise HTTPException(
            409,
            "Unable to save attendance. Check for duplicate sessions and try again."
        )

    return session


@router.get("/sessions", response_model=list[AttendanceSessionResponse])
def list_attendance_sessions(
    subject_id: int | None = None,
    section_id: int | None = None,
    attendance_date: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    query = db.query(AttendanceSession).options(
        joinedload(AttendanceSession.records)
    )

    if subject_id is not None:
        query = query.filter(
            AttendanceSession.subject_id == subject_id
        )

    if section_id is not None:
        query = query.filter(
            AttendanceSession.section_id == section_id
        )

    if attendance_date is not None:
        query = query.filter(
            AttendanceSession.attendance_date == attendance_date
        )

    return query.order_by(
        AttendanceSession.attendance_date.desc(),
        AttendanceSession.period_number
    ).all()


@router.get("/sessions/{session_id}", response_model=AttendanceSessionResponse)
def get_attendance_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    session = db.query(AttendanceSession).options(
        joinedload(AttendanceSession.records)
    ).filter(
        AttendanceSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(404, "Attendance session not found")

    return session

@router.get(
    "/students/{student_id}/summary",
    response_model=StudentAttendanceSummary
)
def get_student_attendance_summary(
    student_id: int,
    subject_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(*READ_ROLES))
):
    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(404, "Student not found")

    query = db.query(AttendanceRecord).join(
        AttendanceSession,
        AttendanceRecord.session_id == AttendanceSession.id
    ).filter(
        AttendanceRecord.student_id == student_id
    )

    if subject_id is not None:
        query = query.filter(
            AttendanceSession.subject_id == subject_id
        )

    records = query.all()

    present_count = sum(
        1 for record in records if record.status == "PRESENT"
    )

    absent_count = sum(
        1 for record in records if record.status == "ABSENT"
    )

    late_count = sum(
        1 for record in records if record.status == "LATE"
    )

    leave_count = sum(
        1 for record in records if record.status == "ON_LEAVE"
    )

    # Approved leave is excluded from the attendance denominator.
    total_sessions = present_count + absent_count + late_count

    attended_sessions = present_count + late_count

    if total_sessions > 0:
        attendance_percentage = round(
            (attended_sessions / total_sessions) * 100,
            2
        )
    else:
        attendance_percentage = 0.0

    minimum_required = float(
        settings.DEFAULT_ATTENDANCE_THRESHOLD
    )

    return {
        "student_id": student.id,
        "admission_number": student.admission_number,
        "student_name": (
            f"{student.first_name} {student.last_name}"
        ),
        "total_sessions": total_sessions,
        "present_count": present_count,
        "absent_count": absent_count,
        "late_count": late_count,
        "leave_count": leave_count,
        "attendance_percentage": attendance_percentage,
        "minimum_required": minimum_required,
        "eligible": (
            total_sessions > 0
            and attendance_percentage >= minimum_required
        )
    }

@router.get("/reports/overview")
def attendance_overview(
    department_id: int | None = None,
    course_id: int | None = None,
    semester_id: int | None = None,
    section_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin", "hod")
    )
):
    from models import Department, Course

    session_query = db.query(AttendanceSession)

    if semester_id is not None:
        session_query = session_query.filter(
            AttendanceSession.semester_id == semester_id
        )

    if section_id is not None:
        session_query = session_query.filter(
            AttendanceSession.section_id == section_id
        )

    if course_id is not None or department_id is not None:
        session_query = session_query.join(
            AttendanceSession.subject
        ).join(Subject.semester).join(Semester.course)

        if course_id is not None:
            session_query = session_query.filter(
                Course.id == course_id
            )

        if department_id is not None:
            session_query = session_query.filter(
                Course.department_id == department_id
            )

    sessions = session_query.all()
    session_ids = [item.id for item in sessions]

    records = []

    if session_ids:
        records = db.query(AttendanceRecord).filter(
            AttendanceRecord.session_id.in_(session_ids)
        ).all()

    students_query = db.query(Student).filter(
        Student.is_active == True
    )

    if course_id is not None:
        students_query = students_query.filter(
            Student.course_id == course_id
        )

    if semester_id is not None:
        students_query = students_query.filter(
            Student.semester_id == semester_id
        )

    if section_id is not None:
        students_query = students_query.filter(
            Student.section_id == section_id
        )

    if department_id is not None:
        students_query = students_query.join(
            Course,
            Student.course_id == Course.id
        ).filter(Course.department_id == department_id)

    return {
        "total_students": students_query.count(),
        "total_sessions": len(sessions),
        "total_records": len(records),
        "present": sum(r.status == "PRESENT" for r in records),
        "absent": sum(r.status == "ABSENT" for r in records),
        "late": sum(r.status == "LATE" for r in records),
        "on_leave": sum(r.status == "ON_LEAVE" for r in records)
    }

@router.get("/reports/low-attendance")
def low_attendance_report(
    threshold: float | None = None,
    course_id: int | None = None,
    semester_id: int | None = None,
    section_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_roles("super_admin", "college_admin", "hod")
    )
):
    from collections import defaultdict

    minimum = (
        threshold
        if threshold is not None
        else float(settings.DEFAULT_ATTENDANCE_THRESHOLD)
    )

    if minimum < 0 or minimum > 100:
        raise HTTPException(
            400,
            "Attendance threshold must be between 0 and 100"
        )

    student_query = db.query(Student).filter(
        Student.is_active == True
    )

    if course_id is not None:
        student_query = student_query.filter(
            Student.course_id == course_id
        )

    if semester_id is not None:
        student_query = student_query.filter(
            Student.semester_id == semester_id
        )

    if section_id is not None:
        student_query = student_query.filter(
            Student.section_id == section_id
        )

    students = student_query.all()

    student_ids = [student.id for student in students]

    if not student_ids:
        return {
            "threshold": minimum,
            "total_low_attendance_students": 0,
            "students": []
        }

    query = db.query(
        AttendanceRecord,
        AttendanceSession
    ).join(
        AttendanceSession,
        AttendanceRecord.session_id == AttendanceSession.id
    ).filter(
        AttendanceRecord.student_id.in_(student_ids)
    )

    records = query.all()

    attendance = defaultdict(
        lambda: {
            "present": 0,
            "absent": 0,
            "late": 0,
            "on_leave": 0
        }
    )

    for record, session in records:
        item = attendance[record.student_id]

        if record.status == "PRESENT":
            item["present"] += 1
        elif record.status == "ABSENT":
            item["absent"] += 1
        elif record.status == "LATE":
            item["late"] += 1
        elif record.status == "ON_LEAVE":
            item["on_leave"] += 1

    low_attendance = []

    for student in students:
        counts = attendance[student.id]

        total = (
            counts["present"]
            + counts["absent"]
            + counts["late"]
        )

        attended = counts["present"] + counts["late"]

        percentage = (
            round((attended / total) * 100, 2)
            if total > 0
            else 0.0
        )

        if total > 0 and percentage < minimum:
            low_attendance.append({
                "student_id": student.id,
                "admission_number": student.admission_number,
                "student_name": (
                    f"{student.first_name} {student.last_name}"
                ),
                "course_id": student.course_id,
                "semester_id": student.semester_id,
                "section_id": student.section_id,
                "total_sessions": total,
                "attended_sessions": attended,
                "attendance_percentage": percentage,
                "required_percentage": minimum,
                "shortage_percentage": round(minimum - percentage, 2)
            })

    low_attendance.sort(
        key=lambda item: item["attendance_percentage"]
    )

    return {
        "threshold": minimum,
        "total_low_attendance_students": len(low_attendance),
        "students": low_attendance
    }

