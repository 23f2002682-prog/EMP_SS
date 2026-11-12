from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


# Stores login details of Admin, Examiner and Student
class User_Credentials(db.Model):
    __tablename__ = 'user_credentials'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String, unique=True, nullable=False)
    password = db.Column(db.String, nullable=False)
    role = db.Column(db.String, nullable=False)  # allowed only a/e/s

    # One user  one student or examiner profile
    student_profile = db.relationship(
        'Student_Profile', back_populates='user', uselist=False
    )
    examiner_profile = db.relationship(
        'Examiner_Profile', back_populates='user', uselist=False
    )


# Stores student personal and academic details
class Student_Profile(db.Model):
    __tablename__ = 'student_profile'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user_credentials.id'), unique=True)
    roll_no = db.Column(db.String(20), unique=True)
    department = db.Column(db.String(100))
    semester = db.Column(db.Integer)

    # Connects student profile with user account
    user = db.relationship('User_Credentials', back_populates='student_profile')

    # One student can have many bookings
    bookings = db.relationship('Booking', back_populates='student')


# Stores examiner personal and academic details
class Examiner_Profile(db.Model):
    __tablename__ = 'examiner_profile'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user_credentials.id'), unique=True)
    department = db.Column(db.String(100))
    contact_no = db.Column(db.String(15))
    status = db.Column(db.String(20), default='pending')

    # Connects examiner profile with user account
    user = db.relationship('User_Credentials', back_populates='examiner_profile')

    # One examiner can create many examination slots
    exam_slots = db.relationship('Exam_Slot', back_populates='examiner')


# Stores course details
class Course(db.Model):
    __tablename__ = 'course'

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), unique=True)
    course_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300))
    status = db.Column(db.String(20), default='active')

    # One course can have many examinations
    examinations = db.relationship('Examination', back_populates='course')


# Stores examination details
class Examination(db.Model):
    __tablename__ = 'examination'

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

    # Connects examination with its course
    course = db.relationship('Course', back_populates='examinations')

    # One examination can have many rubrics
    rubrics = db.relationship('Rubric', back_populates='examination')

    # One examination can have many slots
    exam_slots = db.relationship('Exam_Slot', back_populates='examination')


# Stores marking criteria for each examination
class Rubric(db.Model):
    __tablename__ = 'rubric'

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('examination.id'))
    criteria = db.Column(db.String(100))
    max_marks = db.Column(db.Integer)
    weightage = db.Column(db.Float)
    description = db.Column(db.String(300))

    # Connects rubric with its examination
    examination = db.relationship('Examination', back_populates='rubrics')


# Stores examination slot details
class Exam_Slot(db.Model):
    __tablename__ = 'exam_slot'

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('examination.id'))
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profile.id'))
    slot_date = db.Column(db.Date)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    capacity = db.Column(db.Integer)
    status = db.Column(db.String(20), default='available')

    # Connects slot with its examination
    examination = db.relationship('Examination', back_populates='exam_slots')

    # Connects slot with its assigned examiner
    examiner = db.relationship('Examiner_Profile', back_populates='exam_slots')

    # One slot can have many bookings
    bookings = db.relationship('Booking', back_populates='exam_slot')


# Stores student slot bookings
class Booking(db.Model):
    __tablename__ = 'booking'

    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey('exam_slot.id'))
    student_id = db.Column(db.Integer, db.ForeignKey('student_profile.id'))
    booking_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='booked')

    # Connects booking with its slot
    exam_slot = db.relationship('Exam_Slot', back_populates='bookings')

    # Connects booking with its student
    student = db.relationship('Student_Profile', back_populates='bookings')

    # One booking can have one evaluation
    evaluation = db.relationship(
        'Evaluation', back_populates='booking', uselist=False
    )


# Stores examination marks and feedback
class Evaluation(db.Model):
    __tablename__ = 'evaluation'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), unique=True)
    marks_obtained = db.Column(db.Integer)
    feedback = db.Column(db.String(500))
    evaluated_on = db.Column(db.DateTime)
    result_status = db.Column(db.String(20), default='pending')

    # Connects evaluation with its booking
    booking = db.relationship('Booking', back_populates='evaluation')
