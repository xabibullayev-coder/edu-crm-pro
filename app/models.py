import enum
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date,
    ForeignKey, Enum, Text
)
from sqlalchemy.orm import relationship
from app.database import Base


class UserRole(str, enum.Enum):
    DIRECTOR = "director"   # Super Admin / Direktor
    ADMIN = "admin"         # Administrator / Menejer
    TEACHER = "teacher"     # O'qituvchi
    STUDENT = "student"     # O'quvchi / Ota-ona


class LeadStatus(str, enum.Enum):
    NEW = "new"             # Yangi murojaat
    CONTACTED = "contacted" # Bog'lanildi
    TRIAL = "trial"         # Sinov darsiga yozildi
    ENROLLED = "enrolled"   # O'quvchiga aylandi
    REJECTED = "rejected"   # Rad etildi


class AttendanceStatus(str, enum.Enum):
    PRESENT = "present"     # Keldi
    ABSENT = "absent"       # Kelmadi (Sababsiz)
    EXCUSED = "excused"     # Sababli


class PaymentMethod(str, enum.Enum):
    CASH = "cash"           # Naqd
    CARD = "card"           # Karta (Uzcard/Humo)
    TRANSFER = "transfer"   # Bank o'tkazmasi


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    username = Column(String(80), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    phone = Column(String(30), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.STUDENT, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # O'quvchilar uchun qo'shimcha maydonlar
    parent_phone = Column(String(30), nullable=True)
    telegram_chat_id = Column(String(50), nullable=True)
    balance = Column(Float, default=0.0)  # Ijobiy = ortiqcha to'lov, Salbiy = qarzdorlik
    
    # O'qituvchilar uchun maosh foizi (masalan, guruh tushumidan 40%)
    salary_percentage = Column(Float, default=40.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    teaching_groups = relationship("Group", back_populates="teacher")
    enrollments = relationship("Enrollment", back_populates="student")
    payments = relationship("Payment", back_populates="student")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    monthly_fee = Column(Float, nullable=False)  # Oylik narxi (so'mda)
    duration_months = Column(Integer, default=3)
    is_active = Column(Boolean, default=True)

    groups = relationship("Group", back_populates="course")


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), nullable=False)
    capacity = Column(Integer, default=15)

    groups = relationship("Group", back_populates="room")


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)  # Masalan: "Python-101"
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=True)
    
    schedule_days = Column(String(50), nullable=False)  # "Du-Chor-Jum" yoki "Se-Pay-Shan"
    schedule_time = Column(String(50), nullable=False)  # "14:00 - 16:00"
    start_date = Column(Date, default=date.today)
    is_active = Column(Boolean, default=True)

    course = relationship("Course", back_populates="groups")
    teacher = relationship("User", back_populates="teaching_groups")
    room = relationship("Room", back_populates="groups")
    enrollments = relationship("Enrollment", back_populates="group", cascade="all, delete-orphan")
    attendances = relationship("Attendance", back_populates="group", cascade="all, delete-orphan")


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    joined_at = Column(Date, default=date.today)
    is_active = Column(Boolean, default=True)

    student = relationship("User", back_populates="enrollments")
    group = relationship("Group", back_populates="enrollments")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=False)
    interested_course = Column(String(120), nullable=True)
    source = Column(String(80), default="Instagram")  # Instagram, Telegram, Tavsiya
    status = Column(Enum(LeadStatus), default=LeadStatus.NEW)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Attendance(Base):
    __tablename__ = "attendances"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    lesson_date = Column(Date, default=date.today, nullable=False)
    status = Column(Enum(AttendanceStatus), default=AttendanceStatus.PRESENT)
    grade = Column(Integer, nullable=True)  # 1 dan 100 gacha baho
    comment = Column(String(255), nullable=True)

    group = relationship("Group", back_populates="attendances")
    student = relationship("User")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=True)
    amount = Column(Float, nullable=False)
    payment_method = Column(Enum(PaymentMethod), default=PaymentMethod.CASH)
    payment_date = Column(DateTime, default=datetime.utcnow)
    receipt_number = Column(String(50), unique=True, nullable=False)
    note = Column(String(255), nullable=True)

    student = relationship("User", back_populates="payments")
    group = relationship("Group")


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)  # Masalan: "Ijara to'lovi", "Reklama"
    category = Column(String(80), default="Boshqa")
    amount = Column(Float, nullable=False)
    expense_date = Column(Date, default=date.today)
    note = Column(String(255), nullable=True)