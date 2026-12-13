from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel
from app.models import UserRole, LeadStatus, AttendanceStatus, PaymentMethod


class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    full_name: str
    user_id: int


class UserCreate(BaseModel):
    full_name: str
    username: str
    password: str
    phone: Optional[str] = None
    role: UserRole = UserRole.STUDENT
    parent_phone: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    salary_percentage: Optional[float] = 40.0


class UserOut(BaseModel):
    id: int
    full_name: str
    username: str
    phone: Optional[str]
    role: UserRole
    parent_phone: Optional[str]
    telegram_chat_id: Optional[str]
    balance: float
    salary_percentage: float
    is_active: bool

    class Config:
        from_attributes = True


class CourseCreate(BaseModel):
    name: str
    description: Optional[str] = None
    monthly_fee: float
    duration_months: int = 3


class CourseOut(CourseCreate):
    id: int
    is_active: bool

    class Config:
        from_attributes = True


class RoomCreate(BaseModel):
    name: str
    capacity: int = 15


class RoomOut(RoomCreate):
    id: int

    class Config:
        from_attributes = True


class GroupCreate(BaseModel):
    name: str
    course_id: int
    teacher_id: int
    room_id: Optional[int] = None
    schedule_days: str
    schedule_time: str


class GroupOut(BaseModel):
    id: int
    name: str
    course_id: int
    teacher_id: int
    room_id: Optional[int]
    schedule_days: str
    schedule_time: str
    is_active: bool

    class Config:
        from_attributes = True


class EnrollCreate(BaseModel):
    student_id: int
    group_id: int


class LeadCreate(BaseModel):
    full_name: str
    phone: str
    interested_course: Optional[str] = None
    source: str = "Instagram"
    notes: Optional[str] = None


class LeadStatusUpdate(BaseModel):
    status: LeadStatus


class LeadOut(LeadCreate):
    id: int
    status: LeadStatus
    created_at: datetime

    class Config:
        from_attributes = True


class AttendanceItem(BaseModel):
    student_id: int
    status: AttendanceStatus
    grade: Optional[int] = None
    comment: Optional[str] = None


class AttendanceBulkCreate(BaseModel):
    group_id: int
    lesson_date: date
    records: List[AttendanceItem]


class PaymentCreate(BaseModel):
    student_id: int
    group_id: Optional[int] = None
    amount: float
    payment_method: PaymentMethod = PaymentMethod.CASH
    note: Optional[str] = None


class ExpenseCreate(BaseModel):
    title: str
    category: str = "Boshqa"
    amount: float
    note: Optional[str] = None


class AIChatRequest(BaseModel):
    message: str
    language: str = "uz"