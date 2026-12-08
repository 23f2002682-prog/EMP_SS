from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User_Credentials(db.Model):
    __tablename__ = "user_credentials"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # 'a' = Admin, 'e' = Examiner, 's' = Student

    student_profile = db.relationship("Student_Profile", backref="user", uselist=False)
    examiner_profile = db.relationship("Examiner_Profile", backref="user", uselist=False)


class Student_Profile(db.Model):
    __tablename__ = "student_profile"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user_credentials.id"), unique=True, nullable=False)
    roll_no = db.Column(db.String(50), unique=True, nullable=True)
    department = db.Column(db.String(100), nullable=True)
    semester = db.Column(db.Integer, nullable=True)

    bookings = db.relationship("Booking", backref="student", lazy=True)


class Examiner_Profile(db.Model):
    __tablename__ = "examiner_profile"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user_credentials.id"), unique=True, nullable=False)
    contact_no = db.Column(db.String(20), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending")  # pending, approved, deactivated

    slots = db.relationship("Exam_Slot", backref="examiner", lazy=True)
    assigned_exams = db.relationship("Examiner_Exam", backref="examiner", lazy=True)


class Course(db.Model):
    __tablename__ = "course"

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(30), unique=True, nullable=False)
    course_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(80), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Approved")

    examinations = db.relationship("Examination", backref="course", lazy=True)


class Examination(db.Model):
    __tablename__ = "examination"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(50), nullable=True)
    duration = db.Column(db.Integer, nullable=True)
    max_marks = db.Column(db.Integer, nullable=False, default=100)
    venue = db.Column(db.String(120), nullable=True)

    # 4 lifecycle dates
    slot_start = db.Column(db.Date, nullable=True)
    slot_end = db.Column(db.Date, nullable=True)
    booking_start = db.Column(db.Date, nullable=True)
    booking_end = db.Column(db.Date, nullable=True)

    # Status: Draft, Slot Creation, Booking Open, Closed, Completed
    status = db.Column(db.String(30), nullable=False, default="Draft")

    rubrics = db.relationship("Rubric", backref="examination", lazy=True)
    slots = db.relationship("Exam_Slot", backref="examination", lazy=True)
    assigned_examiners = db.relationship("Examiner_Exam", backref="examination", lazy=True)


class Examiner_Exam(db.Model):
    __tablename__ = "examiner_exam"

    id = db.Column(db.Integer, primary_key=True)
    examiner_id = db.Column(db.Integer, db.ForeignKey("examiner_profile.id"), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)


class Rubric(db.Model):
    __tablename__ = "rubric"

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    criteria = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    max_marks = db.Column(db.Integer, nullable=False)
    weightage = db.Column(db.Float, nullable=False, default=100.0)


class Exam_Slot(db.Model):
    __tablename__ = "exam_slot"

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("examiner_profile.id"), nullable=False)
    slot_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)

    # Status: Available, Full, Cancelled, Completed
    status = db.Column(db.String(20), nullable=False, default="Available")

    bookings = db.relationship("Booking", foreign_keys="Booking.slot_id", backref="exam_slot", lazy=True)


class Booking(db.Model):
    __tablename__ = "booking"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profile.id"), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("exam_slot.id"), nullable=False)

    # Status: Booked, Cancelled, Completed
    status = db.Column(db.String(20), nullable=False, default="Booked")
    booked_on = db.Column(db.DateTime, default=datetime.utcnow)
    cancelled_on = db.Column(db.DateTime, nullable=True)
    rescheduled_from = db.Column(db.Integer, db.ForeignKey("exam_slot.id"), nullable=True)

    examination = db.relationship("Examination", foreign_keys=[exam_id])
    evaluation = db.relationship("Evaluation", backref="booking", uselist=False)


class Evaluation(db.Model):
    __tablename__ = "evaluation"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), unique=True, nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("examiner_profile.id"), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False, default=0.0)
    remarks = db.Column(db.Text, nullable=True)
    result_status = db.Column(db.String(20), nullable=False, default="Draft")  # Draft, Published
    evaluated_on = db.Column(db.DateTime, default=datetime.utcnow)

    scores = db.relationship("Evaluation_Score", backref="evaluation", lazy=True)


class Evaluation_Score(db.Model):
    __tablename__ = "evaluation_score"

    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("evaluation.id"), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey("rubric.id"), nullable=False)
    marks = db.Column(db.Float, nullable=False)

    rubric = db.relationship("Rubric")