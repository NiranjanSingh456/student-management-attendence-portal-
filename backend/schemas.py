from datetime import date, datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Literal

# =====================================
# AUTHENTICATION SCHEMAS
# =====================================

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RoleResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: str | None = None
    is_active: bool
    role: RoleResponse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# =====================================
# DEPARTMENT SCHEMAS
# =====================================

class DepartmentCreate(BaseModel):
    department_code: str = Field(min_length=2, max_length=20)
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None


class DepartmentUpdate(BaseModel):
    department_code: str | None = None
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None


class DepartmentResponse(BaseModel):
    id: int
    department_code: str
    name: str
    description: str | None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# =====================================
# COURSE SCHEMAS
# =====================================

class CourseCreate(BaseModel):
    department_id: int
    course_code: str = Field(min_length=2, max_length=20)
    course_name: str = Field(min_length=2, max_length=100)
    duration_years: int = Field(ge=1, le=8)


class CourseUpdate(BaseModel):
    department_id: int | None = None
    course_code: str | None = None
    course_name: str | None = None
    duration_years: int | None = Field(default=None, ge=1, le=8)
    is_active: bool | None = None


class CourseResponse(BaseModel):
    id: int
    department_id: int
    course_code: str
    course_name: str
    duration_years: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# =====================================
# ACADEMIC YEAR SCHEMAS
# =====================================

class AcademicYearCreate(BaseModel):
    name: str = Field(min_length=4, max_length=20)
    start_date: date
    end_date: date


class AcademicYearUpdate(BaseModel):
    name: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None


class AcademicYearResponse(BaseModel):
    id: int
    name: str
    start_date: date
    end_date: date
    is_current: bool

    model_config = ConfigDict(from_attributes=True)


# =====================================
# SEMESTER SCHEMAS
# =====================================

class SemesterCreate(BaseModel):
    course_id: int
    academic_year_id: int
    semester_number: int = Field(ge=1, le=16)
    start_date: date
    end_date: date


class SemesterUpdate(BaseModel):
    academic_year_id: int | None = None
    semester_number: int | None = Field(default=None, ge=1, le=16)
    start_date: date | None = None
    end_date: date | None = None
    is_active: bool | None = None


class SemesterResponse(BaseModel):
    id: int
    course_id: int
    academic_year_id: int
    semester_number: int
    start_date: date
    end_date: date
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# =====================================
# SECTION SCHEMAS
# =====================================

class SectionCreate(BaseModel):
    semester_id: int
    section_name: str = Field(min_length=1, max_length=20)
    capacity: int = Field(ge=1, le=500)


class SectionUpdate(BaseModel):
    section_name: str | None = None
    capacity: int | None = Field(default=None, ge=1, le=500)
    is_active: bool | None = None


class SectionResponse(BaseModel):
    id: int
    semester_id: int
    section_name: str
    capacity: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# =====================================
# SUBJECT SCHEMAS
# =====================================

class SubjectCreate(BaseModel):
    semester_id: int
    subject_code: str = Field(min_length=2, max_length=20)
    subject_name: str = Field(min_length=2, max_length=150)
    credits: int = Field(ge=0, le=20)


class SubjectUpdate(BaseModel):
    subject_code: str | None = None
    subject_name: str | None = None
    credits: int | None = Field(default=None, ge=0, le=20)
    is_active: bool | None = None


class SubjectResponse(BaseModel):
    id: int
    semester_id: int
    subject_code: str
    subject_name: str
    credits: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)

class StudentBase(BaseModel):
    admission_number: str = Field(min_length=1, max_length=50)

    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = None
    last_name: str = Field(min_length=1, max_length=100)

    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None

    email: EmailStr | None = None
    phone: str = Field(min_length=10, max_length=20)
    alternate_phone: str | None = None

    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None

    parent_name: str = Field(min_length=1, max_length=150)
    parent_phone: str = Field(min_length=10, max_length=20)
    parent_email: EmailStr | None = None
    parent_occupation: str | None = None

    course_id: int
    semester_id: int
    section_id: int | None = None
    academic_year_id: int

    admission_date: date

    is_active: bool = True


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None

    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None

    email: EmailStr | None = None
    phone: str | None = None
    alternate_phone: str | None = None

    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None

    parent_name: str | None = None
    parent_phone: str | None = None
    parent_email: EmailStr | None = None
    parent_occupation: str | None = None

    course_id: int | None = None
    semester_id: int | None = None
    section_id: int | None = None
    academic_year_id: int | None = None

    admission_date: date | None = None


class StudentResponse(StudentBase):
    id: int
    user_id: int | None = None
    photo_path: str | None = None
    documents_path: str | None = None

    model_config = ConfigDict(from_attributes=True)    

class FacultyBase(BaseModel):
    employee_id: str = Field(min_length=1, max_length=50)

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)

    email: EmailStr
    phone: str = Field(min_length=10, max_length=20)

    gender: str | None = None
    date_of_birth: date | None = None

    department_id: int

    designation: str = Field(min_length=1, max_length=100)
    qualification: str | None = None
    specialization: str | None = None
    experience_years: int = Field(default=0, ge=0, le=60)

    joining_date: date

    address: str | None = None
    is_active: bool = True


class FacultyCreate(FacultyBase):
    pass


class FacultyUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None

    email: EmailStr | None = None
    phone: str | None = None

    gender: str | None = None
    date_of_birth: date | None = None

    department_id: int | None = None

    designation: str | None = None
    qualification: str | None = None
    specialization: str | None = None
    experience_years: int | None = Field(default=None, ge=0, le=60)

    joining_date: date | None = None
    address: str | None = None


class FacultyResponse(FacultyBase):
    id: int
    user_id: int | None = None
    photo_path: str | None = None

    model_config = ConfigDict(from_attributes=True)

AttendanceStatus = Literal["PRESENT", "ABSENT", "LATE", "ON_LEAVE"]


class AttendanceRecordInput(BaseModel):
    student_id: int
    status: AttendanceStatus
    remarks: str | None = None


class AttendanceSessionCreate(BaseModel):
    subject_id: int
    faculty_id: int
    semester_id: int
    section_id: int
    attendance_date: date
    period_number: int = Field(ge=1, le=12)
    remarks: str | None = None
    records: list[AttendanceRecordInput] = Field(min_length=1)


class AttendanceRecordResponse(BaseModel):
    id: int
    student_id: int
    status: AttendanceStatus
    remarks: str | None = None

    model_config = ConfigDict(from_attributes=True)


class AttendanceSessionResponse(BaseModel):
    id: int
    subject_id: int
    faculty_id: int
    semester_id: int
    section_id: int
    attendance_date: date
    period_number: int
    remarks: str | None = None
    records: list[AttendanceRecordResponse] = []

    model_config = ConfigDict(from_attributes=True)


class StudentAttendanceSummary(BaseModel):
    student_id: int
    admission_number: str
    student_name: str
    total_sessions: int
    present_count: int
    absent_count: int
    late_count: int
    leave_count: int
    attendance_percentage: float
    minimum_required: float
    eligible: bool