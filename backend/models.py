from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Table,
    Text,
    Date,
    UniqueConstraint
)
from sqlalchemy.orm import relationship

from database import Base


# =====================================
# ROLE AND PERMISSION
# =====================================

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id"), primary_key=True),
    Column("permission_id", Integer, ForeignKey("permissions.id"), primary_key=True)
)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255))

    users = relationship("User", back_populates="role")
    permissions = relationship(
        "Permission",
        secondary=role_permissions,
        back_populates="roles"
    )


class Permission(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(100), unique=True, nullable=False)
    description = Column(Text)

    roles = relationship(
        "Role",
        secondary=role_permissions,
        back_populates="permissions"
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone = Column(String(20))
    password_hash = Column(String(255), nullable=False)

    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    role = relationship("Role", back_populates="users")


# =====================================
# 1. DEPARTMENT
# =====================================

class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    department_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True, nullable=False)


# =====================================
# 2. COURSE
# =====================================

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)

    department_id = Column(
        Integer,
        ForeignKey("departments.id"),
        nullable=False
    )

    course_code = Column(String(20), unique=True, nullable=False)
    course_name = Column(String(100), nullable=False)
    duration_years = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    department = relationship("Department")


# =====================================
# 3. ACADEMIC YEAR
# =====================================

class AcademicYear(Base):
    __tablename__ = "academic_years"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(20), unique=True, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_current = Column(Boolean, default=False, nullable=False)


# =====================================
# 4. SEMESTER
# =====================================

class Semester(Base):
    __tablename__ = "semesters"

    id = Column(Integer, primary_key=True, index=True)

    course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    academic_year_id = Column(
        Integer,
        ForeignKey("academic_years.id"),
        nullable=False
    )

    semester_number = Column(Integer, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    course = relationship("Course")
    academic_year = relationship("AcademicYear")


# =====================================
# 5. SECTION
# =====================================

class Section(Base):
    __tablename__ = "sections"

    id = Column(Integer, primary_key=True, index=True)

    semester_id = Column(
        Integer,
        ForeignKey("semesters.id"),
        nullable=False
    )

    section_name = Column(String(20), nullable=False)
    capacity = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    semester = relationship("Semester")


# =====================================
# 6. SUBJECT
# =====================================

class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)

    semester_id = Column(
        Integer,
        ForeignKey("semesters.id"),
        nullable=False
    )

    subject_code = Column(String(20), unique=True, nullable=False)
    subject_name = Column(String(150), nullable=False)
    credits = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    semester = relationship("Semester")

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=True)

    admission_number = Column(String(50), unique=True, index=True, nullable=False)

    first_name = Column(String(100), nullable=False)
    middle_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=False)

    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(20), nullable=True)
    blood_group = Column(String(10), nullable=True)

    email = Column(String(150), nullable=True, index=True)
    phone = Column(String(20), nullable=False)
    alternate_phone = Column(String(20), nullable=True)

    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True)

    parent_name = Column(String(150), nullable=False)
    parent_phone = Column(String(20), nullable=False)
    parent_email = Column(String(150), nullable=True)
    parent_occupation = Column(String(100), nullable=True)

    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    semester_id = Column(Integer, ForeignKey("semesters.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("sections.id"), nullable=True)
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"), nullable=False)

    admission_date = Column(Date, nullable=False)

    photo_path = Column(String(255), nullable=True)
    documents_path = Column(String(255), nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User")
    course = relationship("Course")
    semester = relationship("Semester")
    section = relationship("Section")
    academic_year = relationship("AcademicYear")
class Faculty(Base):
    __tablename__ = "faculty"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=True
    )

    employee_id = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False
    )

    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)

    email = Column(String(150), nullable=False, unique=True)
    phone = Column(String(20), nullable=False)

    gender = Column(String(20), nullable=True)
    date_of_birth = Column(Date, nullable=True)

    department_id = Column(
        Integer,
        ForeignKey("departments.id"),
        nullable=False
    )

    designation = Column(String(100), nullable=False)
    qualification = Column(String(255), nullable=True)
    specialization = Column(String(150), nullable=True)
    experience_years = Column(Integer, default=0)

    joining_date = Column(Date, nullable=False)

    address = Column(Text, nullable=True)
    photo_path = Column(String(255), nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    user = relationship("User")
    department = relationship("Department")

class FacultySubject(Base):
    __tablename__ = "faculty_subjects"

    __table_args__ = (
        UniqueConstraint(
            "faculty_id",
            "subject_id",
            name="uq_faculty_subject"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    faculty_id = Column(
        Integer,
        ForeignKey("faculty.id"),
        nullable=False
    )

    subject_id = Column(
        Integer,
        ForeignKey("subjects.id"),
        nullable=False
    )

    assigned_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    is_active = Column(Boolean, default=True, nullable=False)

    faculty = relationship("Faculty")
    subject = relationship("Subject")

class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"

    __table_args__ = (
        UniqueConstraint(
            "section_id",
            "attendance_date",
            "period_number",
            name="uq_attendance_session"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    subject_id = Column(
        Integer,
        ForeignKey("subjects.id"),
        nullable=False
    )

    faculty_id = Column(
        Integer,
        ForeignKey("faculty.id"),
        nullable=False
    )

    semester_id = Column(
        Integer,
        ForeignKey("semesters.id"),
        nullable=False
    )

    section_id = Column(
        Integer,
        ForeignKey("sections.id"),
        nullable=False
    )

    attendance_date = Column(Date, nullable=False)
    period_number = Column(Integer, nullable=False)

    remarks = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    subject = relationship("Subject")
    faculty = relationship("Faculty")
    semester = relationship("Semester")
    section = relationship("Section")


    records = relationship("AttendanceRecord", back_populates="session", cascade="all, delete-orphan")

class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "student_id",
            name="uq_attendance_student_session"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    session_id = Column(
        Integer,
        ForeignKey("attendance_sessions.id"),
        nullable=False
    )

    student_id = Column(
        Integer,
        ForeignKey("students.id"),
        nullable=False
    )

    status = Column(
        String(20),
        nullable=False,
        default="PRESENT"
    )

    remarks = Column(Text, nullable=True)

    marked_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    session = relationship("AttendanceSession", back_populates="records")
    student = relationship("Student")


