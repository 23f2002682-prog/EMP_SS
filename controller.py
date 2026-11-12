from flask import current_app as app
from flask import render_template, request, redirect, url_for,session
from model import *

# Define all routes here 
# Login route
@app.route("/login", methods=["GET", "POST"])
def signin():
    if request.method == 'POST':
        uname = request.form.get('emailid')  # data from end form 
        pwd = request.form.get('pwd')

        user = db.session.query(User_Credentials).filter(
            User_Credentials.email == uname,
            User_Credentials.password == pwd
        ).first()
        
        if user and user.role == 'a':
            return redirect(url_for("admin_dashboard"))
        elif user and user.role == 'e':
            return render_template("examiner_dashboard.html")
        elif user and user.role == 's':
            return render_template("student_dashboard.html")
        else:
            return redirect(url_for("signup"))

    return render_template("login.html") 


# Registration 
@app.route("/register", methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        uname = request.form.get('emailid')
        pwd = request.form.get('pwd')
        phno = request.form.get('phno')
        dept = request.form.get('dept')      # Added: capture department
        role = request.form.get('utype')

        user = db.session.query(User_Credentials).filter(
            User_Credentials.email == uname
        ).first()

        if user:
            return render_template("signup.html", err_msg="E-mail already exist")
        else:
            new_user = User_Credentials(email=uname, password=pwd, role=role)
            db.session.add(new_user)
            db.session.commit()
            
            # Role specific profile creation with department
            if role == 's':
                student = Student_Profile(
                    user_id=new_user.id,
                    department=dept
                )
                db.session.add(student)
            elif role == 'e':
                examiner = Examiner_Profile(
                    user_id=new_user.id,
                    contact_no=phno,
                    department=dept
                )
                db.session.add(examiner)
                
            db.session.commit()
            return render_template("login.html")
            
    return render_template("signup.html")

# Helper functions to fetch all records
def get_all_courses():
    return db.session.query(Course).all()

def get_all_exams():
    return db.session.query(Examination).all()

def get_all_examiners():
    return db.session.query(Examiner_Profile).all()


# Admin Dashboard Route
@app.route("/admin")
def admin_dashboard():
    courses = get_all_courses()
    exams = get_all_exams()
    examiners = get_all_examiners()
    return render_template(
        "admin_dashboard.html",
        courses=courses,
        exams=exams,
        examiners=examiners
    )

@app.route("/approve_examiner")
def approve_examiner():
    examiner_id = request.args.get('id')
    examiner = db.session.query(Examiner_Profile).filter(
        Examiner_Profile.id == examiner_id
    ).first()
    
    if examiner:
        examiner.status = 'approved'
        db.session.commit()
        
    return redirect(url_for("admin_dashboard"))  

# navbar tab
@app.route("/courses")
def add_course_page():
    return render_template("course.html", course=None)


#edit button
@app.route("/edit_course")
def edit_course():
    course_id = request.args.get('id')
    course = db.session.query(Course).filter(Course.id == course_id).first()
    return render_template("course.html", course=course)


#save or update course
@app.route("/save_course", methods=['POST'])
def save_course():
    course_id = request.form.get('course_id')
    code = request.form.get('Course_code')
    name = request.form.get('name')
    desc = request.form.get('description')
    status = request.form.get('status')

    if course_id:  # Agar ID hai toh Update karein
        course = db.session.query(Course).filter(Course.id == course_id).first()
        if course:
            course.course_code = code
            course.course_name = name
            course.description = desc
            course.status = status
    else:          # Agar ID nahi hai toh Naya Course add karein
        new_course = Course(
            course_code=code,
            course_name=name,
            description=desc,
            status=status
        )
        db.session.add(new_course)

    db.session.commit()
    return redirect(url_for("admin_dashboard"))


# Delete Course
@app.route("/delete_course")
def delete_course():
    course_id = request.args.get('id')
    course = db.session.query(Course).filter(Course.id == course_id).first()
    if course:
        db.session.delete(course)
        db.session.commit()

    return redirect(url_for("admin_dashboard"))

# Navbar examintations
@app.route("/examinations")
def add_exam_page():
    courses = get_all_courses()
    return render_template("Examination.html", exam=None, courses=courses)


# edit exam
@app.route("/edit_exam")
def edit_exam():
    exam_id = request.args.get('id')
    exam = db.session.query(Examination).filter(Examination.id == exam_id).first()
    courses = get_all_courses()
    return render_template("Examination.html", exam=exam, courses=courses)


# save exam 
@app.route("/save_exam", methods=['POST'])
def save_exam():
    exam_id = request.form.get('exam_id')
    course_id = request.form.get('course_id')
    title = request.form.get('name')
    exam_type = request.form.get('type')
    duration = request.form.get('duration')
    max_marks = request.form.get('max_marks')

    if exam_id:  # Update existing exam
        exam = db.session.query(Examination).filter(Examination.id == exam_id).first()
        if exam:
            exam.course_id = int(course_id)
            exam.title = title
            exam.exam_type = exam_type
            exam.duration = duration
            exam.max_marks = int(max_marks)
    else:        # Add new exam
        new_exam = Examination(
            course_id=int(course_id),
            title=title,
            exam_type=exam_type,
            duration=duration,
            max_marks=int(max_marks)
        )
        db.session.add(new_exam)

    db.session.commit()
    return redirect(url_for("admin_dashboard"))

#delete
@app.route("/delete_exam")
def delete_exam():
    exam_id = request.args.get('id')
    exam = db.session.query(Examination).filter(Examination.id == exam_id).first()
    if exam:
        db.session.delete(exam)
        db.session.commit()

    return redirect(url_for("admin_dashboard"))

#rubrics
@app.route("/rubrics")
def rubrics_page():
    exam_id = request.args.get('exam_id')
    return render_template("rubrics.html", exam_id=exam_id)


#save rubric
@app.route("/save_rubric", methods=['POST'])
def save_rubric():
    exam_id = request.form.get('exam_id')
    criteria = request.form.get('criteria_name')
    max_num = request.form.get('max_number')
    desc = request.form.get('description')

    new_rubric = Rubric(
        exam_id=int(exam_id),
        criteria_name=criteria,
        max_marks=int(max_num),
        description=desc
    )
    db.session.add(new_rubric)
    db.session.commit()

    return redirect(url_for("admin_dashboard")) 


@app.route("/examiners")
@app.route("/edit_examiner")
def edit_examiner():
    examiner_id = request.args.get('id')
    if examiner_id:
        examiner = db.session.query(Examiner_Profile).filter(Examiner_Profile.id == examiner_id).first()
    else:
        examiner = db.session.query(Examiner_Profile).first()
    return render_template("Examiner.html", examiner=examiner)


@app.route("/update_examiner", methods=['POST'])
def update_examiner():
    examiner_id = request.form.get('examiner_id')
    contact = request.form.get('contact')
    dept = request.form.get('department')
    status = request.form.get('status')

    examiner = db.session.query(Examiner_Profile).filter(Examiner_Profile.id == examiner_id).first()
    if examiner:
        examiner.contact_no = contact
        examiner.department = dept
        examiner.status = status
        db.session.commit()

    return redirect(url_for("admin_dashboard"))

@app.route("/students", methods=['GET', 'POST'])
def student_history():
    exam_id = request.form.get('exam_id')
    student_id = request.form.get('student_id')

    query = db.session.query(Booking)

    if student_id:
        query = query.filter(Booking.student_id == student_id)
    if exam_id:
        query = query.join(Exam_Slot).filter(Exam_Slot.exam_id == exam_id)

    bookings = query.all()
    return render_template("exam_history.html", bookings=bookings)

#Examiner dashboard
@app.route("/examiner_dashboard")
def examiner_dashboard():
    exams = db.session.query(Examination).all()
    bookings = db.session.query(Booking).all()
    return render_template("examiner_dashboard.html", exams=exams, bookings=bookings)

#examiner availablitiy
@app.route("/examiner_availability", methods=['GET', 'POST'])
def examiner_availability():
    exam_id = request.form.get('exam_id') or request.args.get('exam_id')
    examiner_id = request.form.get('examiner_id') or request.args.get('examiner_id')

    if exam_id:
        slots = db.session.query(Exam_Slot).filter(Exam_Slot.exam_id == exam_id).all()
    else:
        slots = db.session.query(Exam_Slot).all()

    return render_template(
        "Examiner_Availability.html",
        slots=slots,
        exam_id=exam_id,
        examiner_id=examiner_id
    )


@app.route("/select_slot")
def select_slot():
    slot_id = request.args.get('slot_id')
    examiner_id = request.args.get('examiner_id')
    exam_id = request.args.get('exam_id')

    slot = db.session.query(Exam_Slot).filter(Exam_Slot.id == slot_id).first()
    if slot:
        if examiner_id:
            slot.examiner_id = int(examiner_id)
        slot.status = 'Assigned'
        db.session.commit()

    return redirect(url_for("examiner_availability", exam_id=exam_id, examiner_id=examiner_id))

#Examiner_Exam
@app.route("/examiner_exam", methods=['GET', 'POST'])
def examiner_exam():
    exam_id = request.form.get('exam_id') or request.args.get('exam_id')

    if exam_id:
        exams = db.session.query(Examination).filter(Examination.id == exam_id).all()
    else:
        exams = db.session.query(Examination).all()

    return render_template("Examiner_exam.html", exams=exams)

# examiner rubrics
# 1. Examiner Rubrics page kholne ke liye (booking_id ya exam_id se)
@app.route("/examiner_rubrics")
def examiner_rubrics():
    booking_id = request.args.get('booking_id')
    exam_id = request.args.get('exam_id')

    booking = None
    if booking_id:
        booking = db.session.query(Booking).filter(Booking.id == booking_id).first()
        if booking and booking.slot:
            exam_id = booking.slot.exam_id

    if exam_id:
        rubrics = db.session.query(Rubric).filter(Rubric.exam_id == exam_id).all()
    else:
        rubrics = db.session.query(Rubric).all()

    return render_template("Examiner_rubrics.html", booking=booking, rubrics=rubrics)


# 2. Awarded Marks save karne ke liye
@app.route("/save_evaluation", methods=['POST'])
def save_evaluation():
    booking_id = request.form.get('booking_id')
    marks_list = request.form.getlist('marks')
    total_marks = sum(int(m) for m in marks_list if m)

    if booking_id:
        booking = db.session.query(Booking).filter(Booking.id == booking_id).first()
        if booking:
            booking.marks_obtained = total_marks
            booking.status = 'Evaluated'
            db.session.commit()

    return redirect(url_for("examiner_dashboard"))

#student dashboard 
@app.route("/student_dashboard")
def student_dashboard():
    slots = db.session.query(Exam_Slot).all()
    exams = db.session.query(Examination).all()
    return render_template("Student_dashboard.html", slots=slots, exams=exams)


@app.route("/book_slot")
def book_slot():
    slot_id = request.args.get('slot_id')
    student_id = session.get('user_id', 1)

    new_booking = Booking(
        slot_id=int(slot_id),
        student_id=student_id,
        status='Booked'
    )
    db.session.add(new_booking)
    db.session.commit()
    return redirect(url_for("student_dashboard"))


@app.route("/cancel_slot")
def cancel_slot():
    slot_id = request.args.get('slot_id')
    student_id = session.get('user_id', 1)

    booking = db.session.query(Booking).filter(
        Booking.slot_id == slot_id,
        Booking.student_id == student_id
    ).first()
    if booking:
        db.session.delete(booking)
        db.session.commit()

    return redirect(url_for("student_dashboard"))

#student_exam 
@app.route("/student_exams", methods=['GET', 'POST'])
def student_exams():
    exam_id = request.form.get('exam_id') or request.args.get('exam_id')

    if exam_id:
        exams = db.session.query(Examination).filter(Examination.id == exam_id).all()
    else:
        exams = db.session.query(Examination).all()

    return render_template("Student_exam.html", exams=exams)
#profile 

@app.route("/student_profile")
def student_profile():
    user_id = session.get('user_id', 1)
    user = db.session.query(User).filter(User.id == user_id).first()
    return render_template("Profile.html", user=user)

@app.route("/update_profile", methods=['POST'])
def update_profile():
    student_id = request.form.get('Student_ID')
    name = request.form.get('name')
    dept = request.form.get('department')
    phone = request.form.get('phone_no')

    user = db.session.query(User).filter(User.id == student_id).first()
    if user:
        user.name = name
        user.department = dept
        user.phone_no = phone
        db.session.commit()

    return redirect(url_for("student_dashboard"))


#slot booking 
@app.route("/student_slots", methods=['GET', 'POST'])
def student_slots():
    exam_id = request.form.get('exam_id') or request.args.get('exam_id')

    if exam_id:
        slots = db.session.query(Exam_Slot).filter(Exam_Slot.exam_id == exam_id).all()
    else:
        slots = db.session.query(Exam_Slot).all()

    return render_template("Student_slot.html", slots=slots, exam_id=exam_id)


# History page 
@app.route("/student_history", methods=['GET', 'POST'])
def student_history_page():
    user_id = session.get('user_id', 1)
    slot_id = request.form.get('slot_id')

    query = db.session.query(Booking).filter(Booking.student_id == user_id)
    if slot_id:
        query = query.filter(Booking.slot_id == slot_id)

    bookings = query.all()
    return render_template("history.html", bookings=bookings)