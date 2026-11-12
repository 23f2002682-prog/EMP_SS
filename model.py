from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User_Credentials(db.Model):
    __tablename__ = 'user_credentials'
    id=db.Column(db.Integer,primary_key=True)
    email=db.Column(db.String,unique=True,nullable=False)
    password=db.Column(db.String,nullable=False)
    role=db.Column(db.String,nullable=False) #allowed only a/e/s
class Student_Profile(db.Model):
    __tablename__ = 'student_profile'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user_credentials.id'), unique=True) #linking child to parent 
    roll_no = db.Column(db.String(20), unique=True)
    department = db.Column(db.String(100))
    semester = db.Column(db.Integer)
class Examiner_Profile(db.Model):
    __tablename__ = 'examiner_profile'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user_credentials.id'), unique=True)
    department = db.Column(db.String(100))
    contact_no = db.Column(db.String(15))
    status = db.Column(db.String(20), default='pending')   
class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), unique=True)
    course_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300))
    status = db.Column(db.String(20), default='active')

class Examination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    title = db.Column(db.String(100), nullable=False)
    exam_type = db.Column(db.String(30))
    duration = db.Column(db.Integer)
    max_marks = db.Column(db.Integer)
    slot_start = db.Column(db.DateTime)
    slot_end = db.Column(db.DateTime)
    booking_start = db.Column(db.DateTime)
    booking_end = db.Column(db.DateTime)
    status = db.Column(db.String(30), default='draft')
class Rubric(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('examination.id'))
    criteria = db.Column(db.String(100))
    max_marks = db.Column(db.Integer)
    weightage = db.Column(db.Float)
    description = db.Column(db.String(300))
class Exam_Slot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('examination.id'))
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profile.id'))
    slot_date = db.Column(db.Date)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    capacity = db.Column(db.Integer)
    status = db.Column(db.String(20), default='available')
class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey('exam_slot.id'))
    student_id = db.Column(db.Integer, db.ForeignKey('student_profile.id'))
    booking_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='booked')
class Evaluation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), unique=True)
    marks_obtained = db.Column(db.Integer)
    feedback = db.Column(db.String(500))
    evaluated_on = db.Column(db.DateTime)
    result_status = db.Column(db.String(20), default='pending')                            