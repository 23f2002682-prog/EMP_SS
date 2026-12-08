from datetime import datetime, date
from flask import current_app as app
from flask import render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from model import (
    db,
    User_Credentials,
    Student_Profile,
    Examiner_Profile,
    Course,
    Examination,
    Examiner_Exam,
    Rubric,
    Exam_Slot,
    Booking,
    Evaluation,
    Evaluation_Score,
)


def check_role(required_role):
    if "user_id" not in session or session.get("role") != required_role:
        flash("Please log in with the authorized account to continue.", "error")
        return False

    if required_role == "e":
        examiner = Examiner_Profile.query.filter_by(user_id=session["user_id"]).first()
        if not examiner or examiner.status != "approved":
            session.clear()
            flash("Your examiner account is deactivated or pending approval.", "error")
            return False

    return True


# =========================================================
# 1. LOGIN, SIGNUP & LOGOUT
# =========================================================

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
@app.route("/login/", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = User_Credentials.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password, password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        if user.role == "e":
            examiner = Examiner_Profile.query.filter_by(user_id=user.id).first()
            if not examiner or examiner.status != "approved":
                flash("Your examiner account is pending admin approval or deactivated.", "error")
                return render_template("login.html")

        session["user_id"] = user.id
        session["role"] = user.role
        session["name"] = user.name

        if user.role == "a":
            return redirect(url_for("admin_dashboard"))
        elif user.role == "e":
            return redirect(url_for("examiner_dashboard"))
        elif user.role == "s":
            return redirect(url_for("student_dashboard"))

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if role not in ["s", "e"]:
            flash("Please select Student or Examiner.", "error")
            return render_template("signup.html")

        if User_Credentials.query.filter_by(email=email).first():
            flash("This email is already registered.", "error")
            return render_template("signup.html")

        roll_no = request.form.get("roll_no", "").strip() or None
        if role == "s" and roll_no:
            if Student_Profile.query.filter_by(roll_no=roll_no).first():
                flash("This Roll Number is already registered.", "error")
                return render_template("signup.html")

        new_user = User_Credentials(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role=role,
        )
        db.session.add(new_user)
        db.session.commit()

        if role == "s":
            department = request.form.get("department", "").strip()
            sem = request.form.get("semester", "").strip()
            student = Student_Profile(
                user_id=new_user.id,
                roll_no=roll_no,
                department=department,
                semester=int(sem) if sem else None,
            )
            db.session.add(student)
        else:
            contact_no = request.form.get("contact_no", "").strip()
            department = request.form.get("department", "").strip()
            examiner = Examiner_Profile(
                user_id=new_user.id,
                contact_no=contact_no,
                department=department,
                status="pending",
            )
            db.session.add(examiner)

        db.session.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("signin"))

    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("signin"))


# =========================================================
# 2. ADMIN ROUTES
# =========================================================

@app.route("/admin")
def admin_dashboard():
    if not check_role("a"):
        return redirect(url_for("signin"))

    search = request.args.get("search", "").strip().lower()

    all_courses = Course.query.all()
    all_exams = Examination.query.all()
    all_examiners = Examiner_Profile.query.all()
    all_students = Student_Profile.query.all()
    all_slots = Exam_Slot.query.all()
    all_bookings = Booking.query.all()

    if search:
        courses = []
        for c in all_courses:
            if search in c.course_name.lower() or search in c.course_code.lower() or search == str(c.id):
                courses.append(c)

        exams = []
        for e in all_exams:
            if search in e.title.lower() or search == str(e.id):
                exams.append(e)

        examiners = []
        for ex in all_examiners:
            if search in ex.user.name.lower() or search == str(ex.id):
                examiners.append(ex)

        students = []
        for st in all_students:
            roll = st.roll_no.lower() if st.roll_no else ""
            if search in st.user.name.lower() or search in roll or search == str(st.id):
                students.append(st)
    else:
        courses = all_courses
        exams = all_exams
        examiners = all_examiners
        students = all_students

    return render_template(
        "admin_dashboard.html",
        courses=courses,
        exams=exams,
        examiners=examiners,
        students=students,
        total_courses=len(all_courses),
        total_exams=len(all_exams),
        total_examiners=len(all_examiners),
        total_students=len(all_students),
        slot_count=len(all_slots),
        booking_count=len(all_bookings),
        search=search,
    )


@app.route("/admin/slots")
def admin_all_slots():
    if not check_role("a"):
        return redirect(url_for("signin"))
    slots = Exam_Slot.query.all()
    return render_template("admin_slots.html", slots=slots)


@app.route("/admin/bookings")
def admin_all_bookings():
    if not check_role("a"):
        return redirect(url_for("signin"))

    search = request.args.get("search", "").strip().lower()
    all_bookings = Booking.query.all()
    all_slots = Exam_Slot.query.filter_by(status="Available").all()

    if search:
        bookings = []
        for b in all_bookings:
            s_name = b.student.user.name.lower()
            s_roll = b.student.roll_no.lower() if b.student.roll_no else ""
            exam_title = b.examination.title.lower()
            if search in s_name or search in s_roll or search in exam_title or search == str(b.id):
                bookings.append(b)
    else:
        bookings = all_bookings

    return render_template("admin_bookings.html", bookings=bookings, slots=all_slots, search=search)


# --- Course CRUD ---
@app.route("/add_course", methods=["GET", "POST"])
def add_course_page():
    if not check_role("a"):
        return redirect(url_for("signin"))

    if request.method == "POST":
        code = request.form.get("course_code", "").strip()
        if Course.query.filter_by(course_code=code).first():
            flash("Course code already exists.", "error")
            return render_template("add_course.html")

        course = Course(
            course_code=code,
            course_name=request.form.get("course_name", "").strip(),
            description=request.form.get("description", "").strip(),
            category=request.form.get("category", "").strip(),
            status="Approved",
        )
        db.session.add(course)
        db.session.commit()
        flash("Course added successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_course.html")


@app.route("/edit_course/<int:course_id>", methods=["GET", "POST"])
def edit_course(course_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    course = Course.query.filter_by(id=course_id).first()
    if not course:
        flash("Course not found.", "error")
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        new_code = request.form.get("course_code", "").strip()
        dup = Course.query.filter_by(course_code=new_code).first()
        if dup and dup.id != course.id:
            flash("Another course already uses this course code.", "error")
            return render_template("edit_course.html", course=course)

        course.course_code = new_code
        course.course_name = request.form.get("course_name", "").strip()
        course.description = request.form.get("description", "").strip()
        course.category = request.form.get("category", "").strip()
        course.status = request.form.get("status", "Approved")
        db.session.commit()
        flash("Course updated.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("edit_course.html", course=course)


@app.route("/delete_course/<int:course_id>", methods=["POST"])
def delete_course(course_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    course = Course.query.filter_by(id=course_id).first()
    if course:
        if course.examinations:
            course.status = "Inactive"
            flash("Course has exams, so it was marked Inactive instead of deleted.", "error")
        else:
            db.session.delete(course)
            flash("Course deleted.", "success")
        db.session.commit()
    return redirect(url_for("admin_dashboard"))


# --- Exam CRUD + Date Validation + Status + Examiner Change ---
def validate_exam_dates(s_start, s_end, b_start, b_end):
    if s_start and s_end and s_start > s_end:
        return "Slot start date must be on or before slot end date."
    if b_start and b_end and b_start > b_end:
        return "Booking start date must be on or before booking end date."
    if s_start and b_start and s_start > b_start:
        return "Slot creation start date should be on or before booking start date."
    return None


@app.route("/add_exam", methods=["GET", "POST"])
def save_exam():
    if not check_role("a"):
        return redirect(url_for("signin"))

    courses = Course.query.filter_by(status="Approved").all()
    examiners = Examiner_Profile.query.filter_by(status="approved").all()

    if request.method == "POST":
        s_start_str = request.form.get("slot_start")
        s_end_str = request.form.get("slot_end")
        b_start_str = request.form.get("booking_start")
        b_end_str = request.form.get("booking_end")

        s_start = datetime.strptime(s_start_str, "%Y-%m-%d").date() if s_start_str else None
        s_end = datetime.strptime(s_end_str, "%Y-%m-%d").date() if s_end_str else None
        b_start = datetime.strptime(b_start_str, "%Y-%m-%d").date() if b_start_str else None
        b_end = datetime.strptime(b_end_str, "%Y-%m-%d").date() if b_end_str else None

        date_err = validate_exam_dates(s_start, s_end, b_start, b_end)
        if date_err:
            flash(date_err, "error")
            return render_template("add_exam.html", courses=courses, examiners=examiners)

        duration = int(request.form.get("duration") or 0)
        max_marks = int(request.form.get("max_marks") or 0)
        if duration <= 0 or max_marks <= 0:
            flash("Duration and Max Marks must be greater than 0.", "error")
            return render_template("add_exam.html", courses=courses, examiners=examiners)

        exam = Examination(
            course_id=int(request.form.get("course_id")),
            title=request.form.get("title", "").strip(),
            exam_type=request.form.get("exam_type", "").strip(),
            duration=duration,
            max_marks=max_marks,
            venue=request.form.get("venue", "").strip(),
            slot_start=s_start,
            slot_end=s_end,
            booking_start=b_start,
            booking_end=b_end,
            status=request.form.get("status", "Draft"),
        )
        db.session.add(exam)
        db.session.commit()

        examiner_id = request.form.get("examiner_id")
        if examiner_id:
            db.session.add(Examiner_Exam(examiner_id=int(examiner_id), exam_id=exam.id))
            db.session.commit()

        flash("Examination created.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_exam.html", courses=courses, examiners=examiners)


@app.route("/edit_exam/<int:exam_id>", methods=["GET", "POST"])
def edit_exam(exam_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    exam = Examination.query.filter_by(id=exam_id).first()
    if not exam:
        flash("Examination not found.", "error")
        return redirect(url_for("admin_dashboard"))

    all_courses = Course.query.all()
    courses = []
    for c in all_courses:
        if c.status == "Approved" or c.id == exam.course_id:
            courses.append(c)

    if request.method == "POST":
        s_start_str = request.form.get("slot_start")
        s_end_str = request.form.get("slot_end")
        b_start_str = request.form.get("booking_start")
        b_end_str = request.form.get("booking_end")

        s_start = datetime.strptime(s_start_str, "%Y-%m-%d").date() if s_start_str else None
        s_end = datetime.strptime(s_end_str, "%Y-%m-%d").date() if s_end_str else None
        b_start = datetime.strptime(b_start_str, "%Y-%m-%d").date() if b_start_str else None
        b_end = datetime.strptime(b_end_str, "%Y-%m-%d").date() if b_end_str else None

        date_err = validate_exam_dates(s_start, s_end, b_start, b_end)
        if date_err:
            flash(date_err, "error")
            return render_template("edit_exam.html", exam=exam, courses=courses)

        duration = int(request.form.get("duration") or 0)
        max_marks = int(request.form.get("max_marks") or 0)
        if duration <= 0 or max_marks <= 0:
            flash("Duration and Max Marks must be greater than 0.", "error")
            return render_template("edit_exam.html", exam=exam, courses=courses)

        exam.course_id = int(request.form.get("course_id"))
        exam.title = request.form.get("title", "").strip()
        exam.exam_type = request.form.get("exam_type", "").strip()
        exam.duration = duration
        exam.max_marks = max_marks
        exam.venue = request.form.get("venue", "").strip()
        exam.slot_start = s_start
        exam.slot_end = s_end
        exam.booking_start = b_start
        exam.booking_end = b_end
        exam.status = request.form.get("status", exam.status)

        if exam.status == "Completed":
            for s in exam.slots:
                s.status = "Completed"

        db.session.commit()
        flash("Examination updated.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("edit_exam.html", exam=exam, courses=courses)


@app.route("/delete_exam/<int:exam_id>", methods=["POST"])
def delete_exam(exam_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    exam = Examination.query.filter_by(id=exam_id).first()
    if exam:
        existing_booking = Booking.query.filter_by(exam_id=exam.id).first()
        if existing_booking or exam.slots:
            exam.status = "Closed"
            flash("Exam has slots or bookings, so it was Closed instead of deleted.", "error")
        else:
            for r in exam.rubrics:
                db.session.delete(r)
            for link in exam.assigned_examiners:
                db.session.delete(link)
            db.session.delete(exam)
            flash("Examination deleted.", "success")
        db.session.commit()

    return redirect(url_for("admin_dashboard"))


@app.route("/exam_status/<int:exam_id>/<new_status>", methods=["POST"])
def change_exam_status(exam_id, new_status):
    if not check_role("a"):
        return redirect(url_for("signin"))

    allowed = ["Draft", "Slot Creation", "Booking Open", "Closed", "Completed"]
    exam = Examination.query.filter_by(id=exam_id).first()
    if exam and new_status in allowed:
        exam.status = new_status
        if new_status == "Completed":
            for s in exam.slots:
                s.status = "Completed"
        db.session.commit()
        flash(f"Exam status changed to {new_status}.", "success")

    return redirect(url_for("admin_dashboard"))


@app.route("/assign_examiner/<int:exam_id>", methods=["POST"])
def change_examiner(exam_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    new_examiner_id = int(request.form.get("examiner_id"))
    exam = Examination.query.filter_by(id=exam_id).first()
    if not exam:
        flash("Exam not found.", "error")
        return redirect(url_for("admin_dashboard"))

    old_links = Examiner_Exam.query.filter_by(exam_id=exam.id).all()
    for link in old_links:
        db.session.delete(link)

    db.session.add(Examiner_Exam(exam_id=exam.id, examiner_id=new_examiner_id))

    for slot in exam.slots:
        if slot.status != "Completed":
            slot.examiner_id = new_examiner_id

    db.session.commit()
    flash("Examiner reassigned for this exam and its active slots.", "success")
    return redirect(url_for("admin_dashboard"))


# --- Rubrics CRUD with Weightage & Evaluation Lock ---
@app.route("/rubrics/<int:exam_id>", methods=["GET", "POST"])
def save_rubric(exam_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    exam = Examination.query.filter_by(id=exam_id).first()
    if not exam:
        flash("Exam not found.", "error")
        return redirect(url_for("admin_dashboard"))

    rubrics = Rubric.query.filter_by(exam_id=exam.id).all()
    current_weight = round(sum(r.weightage for r in rubrics), 2)

    if request.method == "POST":
        max_m = int(request.form.get("max_marks") or 0)
        weight = round(float(request.form.get("weightage") or 0), 2)

        if max_m <= 0 or weight <= 0:
            flash("Max marks and weightage must be greater than 0.", "error")
            return render_template("rubrics.html", exam=exam, rubrics=rubrics, total_weight=current_weight)

        new_total = round(current_weight + weight, 2)
        if new_total > 100.0:
            remaining = round(100.0 - current_weight, 2)
            flash(f"Total weightage cannot exceed 100%. Remaining weightage: {remaining}%.", "error")
            return render_template("rubrics.html", exam=exam, rubrics=rubrics, total_weight=current_weight)

        rubric = Rubric(
            exam_id=exam.id,
            criteria=request.form.get("criteria", "").strip(),
            description=request.form.get("description", "").strip(),
            max_marks=max_m,
            weightage=weight,
        )
        db.session.add(rubric)
        db.session.commit()
        flash("Rubric added.", "success")
        return redirect(url_for("save_rubric", exam_id=exam.id))

    return render_template("rubrics.html", exam=exam, rubrics=rubrics, total_weight=current_weight)


@app.route("/edit_rubric/<int:rubric_id>", methods=["GET", "POST"])
def edit_rubric(rubric_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    rubric = Rubric.query.filter_by(id=rubric_id).first()
    if not rubric:
        flash("Rubric not found.", "error")
        return redirect(url_for("admin_dashboard"))

    used = Evaluation_Score.query.filter_by(rubric_id=rubric.id).first()
    if used:
        flash("Cannot edit rubric because evaluations already exist for it.", "error")
        return redirect(url_for("save_rubric", exam_id=rubric.exam_id))

    if request.method == "POST":
        max_m = int(request.form.get("max_marks") or 0)
        weight = round(float(request.form.get("weightage") or 0), 2)

        other_rubrics = Rubric.query.filter_by(exam_id=rubric.exam_id).all()
        other_weight = 0.0
        for r in other_rubrics:
            if r.id != rubric.id:
                other_weight = round(other_weight + r.weightage, 2)

        new_total = round(other_weight + weight, 2)

        if max_m <= 0 or weight <= 0 or new_total > 100.0:
            available = round(100.0 - other_weight, 2)
            flash(f"Invalid marks or total weightage exceeds 100% (available: {available}%).", "error")
            return render_template("edit_rubric.html", rubric=rubric)

        rubric.criteria = request.form.get("criteria", "").strip()
        rubric.description = request.form.get("description", "").strip()
        rubric.max_marks = max_m
        rubric.weightage = weight
        db.session.commit()
        flash("Rubric updated.", "success")
        return redirect(url_for("save_rubric", exam_id=rubric.exam_id))

    return render_template("edit_rubric.html", rubric=rubric)


@app.route("/delete_rubric/<int:rubric_id>", methods=["POST"])
def delete_rubric(rubric_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    rubric = Rubric.query.filter_by(id=rubric_id).first()
    if rubric:
        exam_id = rubric.exam_id
        used = Evaluation_Score.query.filter_by(rubric_id=rubric.id).first()
        if used:
            flash("Cannot delete rubric because evaluations already use it.", "error")
        else:
            db.session.delete(rubric)
            db.session.commit()
            flash("Rubric deleted.", "success")
        return redirect(url_for("save_rubric", exam_id=exam_id))

    return redirect(url_for("admin_dashboard"))


# --- Admin: Add Examiner & Add Student Directly ---
@app.route("/add_examiner", methods=["GET", "POST"])
def add_examiner():
    if not check_role("a"):
        return redirect(url_for("signin"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        if User_Credentials.query.filter_by(email=email).first():
            flash("Email already exists.", "error")
            return render_template("add_examiner.html")

        user = User_Credentials(
            name=request.form.get("name", "").strip(),
            email=email,
            password=generate_password_hash(request.form.get("password", "")),
            role="e",
        )
        db.session.add(user)
        db.session.commit()

        examiner = Examiner_Profile(
            user_id=user.id,
            contact_no=request.form.get("contact_no", "").strip(),
            department=request.form.get("department", "").strip(),
            status="approved",
        )
        db.session.add(examiner)
        db.session.commit()
        flash("Examiner added and approved.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_examiner.html")


@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if not check_role("a"):
        return redirect(url_for("signin"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        roll_no = request.form.get("roll_no", "").strip() or None

        if User_Credentials.query.filter_by(email=email).first():
            flash("Email already exists.", "error")
            return render_template("add_student.html")

        if roll_no and Student_Profile.query.filter_by(roll_no=roll_no).first():
            flash("Roll Number already exists.", "error")
            return render_template("add_student.html")

        user = User_Credentials(
            name=request.form.get("name", "").strip(),
            email=email,
            password=generate_password_hash(request.form.get("password", "")),
            role="s",
        )
        db.session.add(user)
        db.session.commit()

        sem = request.form.get("semester", "").strip()
        student = Student_Profile(
            user_id=user.id,
            roll_no=roll_no,
            department=request.form.get("department", "").strip(),
            semester=int(sem) if sem else None,
        )
        db.session.add(student)
        db.session.commit()
        flash("Student added successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_student.html")


@app.route("/examiner_status/<int:examiner_id>/<status>", methods=["POST"])
def update_examiner_status(examiner_id, status):
    if not check_role("a"):
        return redirect(url_for("signin"))

    examiner = Examiner_Profile.query.filter_by(id=examiner_id).first()
    if examiner and status in ["approved", "deactivated", "pending"]:
        examiner.status = status
        db.session.commit()
        flash(f"Examiner status updated to {status}.", "success")

    return redirect(url_for("admin_dashboard"))


@app.route("/reschedule_booking/<int:booking_id>", methods=["POST"])
def reschedule_booking(booking_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    booking = Booking.query.filter_by(id=booking_id).first()
    new_slot_id = int(request.form.get("new_slot_id"))
    new_slot = Exam_Slot.query.filter_by(id=new_slot_id).first()

    if not booking or not new_slot:
        flash("Booking or target slot not found.", "error")
        return redirect(url_for("admin_all_bookings"))

    if booking.status != "Booked":
        flash("Only active 'Booked' bookings can be rescheduled.", "error")
        return redirect(url_for("admin_all_bookings"))

    if new_slot.exam_id != booking.exam_id:
        flash("New slot must belong to the same examination.", "error")
        return redirect(url_for("admin_all_bookings"))

    if new_slot.id == booking.slot_id:
        flash("Student is already in that slot.", "error")
        return redirect(url_for("admin_all_bookings"))

    if new_slot.available_seats <= 0 or new_slot.status != "Available":
        flash("Selected slot is full or unavailable.", "error")
        return redirect(url_for("admin_all_bookings"))

    old_slot = booking.exam_slot
    old_slot.available_seats += 1
    if old_slot.status == "Full":
        old_slot.status = "Available"

    new_slot.available_seats -= 1
    if new_slot.available_seats == 0:
        new_slot.status = "Full"

    booking.rescheduled_from = old_slot.id
    booking.slot_id = new_slot.id
    db.session.commit()
    flash("Booking rescheduled successfully.", "success")

    return redirect(url_for("admin_all_bookings"))


@app.route("/edit_student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(id=student_id).first()
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        new_roll = request.form.get("roll_no", "").strip() or None
        if new_roll:
            dup = Student_Profile.query.filter_by(roll_no=new_roll).first()
            if dup and dup.id != student.id:
                flash("Another student already has this Roll Number.", "error")
                return render_template("edit_student.html", student=student)

        student.user.name = request.form.get("name", student.user.name).strip()
        student.roll_no = new_roll
        student.department = request.form.get("department", "").strip()
        sem = request.form.get("semester", "").strip()
        student.semester = int(sem) if sem else None
        db.session.commit()
        flash("Student profile updated.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("edit_student.html", student=student)


@app.route("/delete_student/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    if not check_role("a"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(id=student_id).first()
    if student:
        if student.bookings:
            flash("Cannot delete student who has exam bookings.", "error")
        else:
            user = student.user
            db.session.delete(student)
            db.session.delete(user)
            db.session.commit()
            flash("Student deleted.", "success")
    return redirect(url_for("admin_dashboard"))


# =========================================================
# 3. EXAMINER ROUTES
# =========================================================

@app.route("/examiner_dashboard")
def examiner_dashboard():
    if not check_role("e"):
        return redirect(url_for("signin"))

    examiner = Examiner_Profile.query.filter_by(user_id=session["user_id"]).first()
    links = Examiner_Exam.query.filter_by(examiner_id=examiner.id).all()

    assigned_exams = []
    for link in links:
        assigned_exams.append(link.examination)

    my_slots = Exam_Slot.query.filter_by(examiner_id=examiner.id).all()

    my_bookings = []
    pending_count = 0
    for slot in my_slots:
        for b in slot.bookings:
            if b.status != "Cancelled":
                my_bookings.append(b)
                if b.status == "Booked" and not b.evaluation:
                    pending_count += 1

    return render_template(
        "examiner_dashboard.html",
        examiner=examiner,
        exams=assigned_exams,
        slots=my_slots,
        bookings=my_bookings,
        pending_count=pending_count,
    )


@app.route("/create_slot/<int:exam_id>", methods=["GET", "POST"])
def save_slot(exam_id):
    if not check_role("e"):
        return redirect(url_for("signin"))

    examiner = Examiner_Profile.query.filter_by(user_id=session["user_id"]).first()
    exam = Examination.query.filter_by(id=exam_id).first()
    if not exam:
        flash("Exam not found.", "error")
        return redirect(url_for("examiner_dashboard"))

    assigned = Examiner_Exam.query.filter_by(examiner_id=examiner.id, exam_id=exam.id).first()
    if not assigned:
        flash("You are not assigned to this exam.", "error")
        return redirect(url_for("examiner_dashboard"))

    today = date.today()
    if exam.status != "Slot Creation":
        flash("Slot creation is not open for this exam.", "error")
        return redirect(url_for("examiner_dashboard"))
    if (exam.slot_start and today < exam.slot_start) or (exam.slot_end and today > exam.slot_end):
        flash("Today is outside the allowed slot creation dates.", "error")
        return redirect(url_for("examiner_dashboard"))

    if request.method == "POST":
        slot_date = datetime.strptime(request.form.get("slot_date"), "%Y-%m-%d").date()
        start_time = datetime.strptime(request.form.get("start_time"), "%H:%M").time()
        end_time = datetime.strptime(request.form.get("end_time"), "%H:%M").time()
        capacity = int(request.form.get("capacity") or 0)

        if end_time <= start_time:
            flash("End time must be after start time.", "error")
            return render_template("manage_slots.html", exam=exam)

        if capacity <= 0:
            flash("Capacity must be at least 1.", "error")
            return render_template("manage_slots.html", exam=exam)

        slot = Exam_Slot(
            exam_id=exam.id,
            examiner_id=examiner.id,
            slot_date=slot_date,
            start_time=start_time,
            end_time=end_time,
            capacity=capacity,
            available_seats=capacity,
            status="Available",
        )
        db.session.add(slot)
        db.session.commit()
        flash("Exam slot created.", "success")
        return redirect(url_for("examiner_dashboard"))

    return render_template("manage_slots.html", exam=exam)


@app.route("/edit_slot/<int:slot_id>", methods=["GET", "POST"])
def edit_slot(slot_id):
    if not check_role("e"):
        return redirect(url_for("signin"))

    examiner = Examiner_Profile.query.filter_by(user_id=session["user_id"]).first()
    slot = Exam_Slot.query.filter_by(id=slot_id).first()

    if not slot or slot.examiner_id != examiner.id:
        flash("Slot not found or access denied.", "error")
        return redirect(url_for("examiner_dashboard"))

    if slot.examination.status != "Slot Creation":
        flash("Slots can only be edited before booking opens.", "error")
        return redirect(url_for("examiner_dashboard"))

    if request.method == "POST":
        slot_date = datetime.strptime(request.form.get("slot_date"), "%Y-%m-%d").date()
        start_time = datetime.strptime(request.form.get("start_time"), "%H:%M").time()
        end_time = datetime.strptime(request.form.get("end_time"), "%H:%M").time()
        new_cap = int(request.form.get("capacity") or 0)

        if end_time <= start_time:
            flash("End time must be after start time.", "error")
            return render_template("edit_slot.html", slot=slot)

        if new_cap <= 0:
            flash("Capacity must be at least 1.", "error")
            return render_template("edit_slot.html", slot=slot)

        booked_seats = slot.capacity - slot.available_seats
        if new_cap < booked_seats:
            flash(f"Capacity cannot be less than already booked seats ({booked_seats}).", "error")
            return render_template("edit_slot.html", slot=slot)

        diff = new_cap - slot.capacity
        slot.capacity = new_cap
        slot.available_seats = slot.available_seats + diff
        slot.status = "Full" if slot.available_seats == 0 else "Available"
        slot.slot_date = slot_date
        slot.start_time = start_time
        slot.end_time = end_time
        db.session.commit()
        flash("Slot updated.", "success")
        return redirect(url_for("examiner_dashboard"))

    return render_template("edit_slot.html", slot=slot)


@app.route("/delete_slot/<int:slot_id>", methods=["POST"])
def delete_slot(slot_id):
    if not check_role("e"):
        return redirect(url_for("signin"))

    examiner = Examiner_Profile.query.filter_by(user_id=session["user_id"]).first()
    slot = Exam_Slot.query.filter_by(id=slot_id).first()

    if slot and slot.examiner_id == examiner.id:
        if slot.examination.status != "Slot Creation":
            flash("Cannot delete slot after slot creation period closes.", "error")
        elif slot.bookings:
            flash("Cannot delete slot that already has bookings.", "error")
        else:
            db.session.delete(slot)
            db.session.commit()
            flash("Slot deleted.", "success")

    return redirect(url_for("examiner_dashboard"))


@app.route("/evaluate/<int:booking_id>", methods=["GET", "POST"])
def save_evaluation(booking_id):
    if not check_role("e"):
        return redirect(url_for("signin"))

    examiner = Examiner_Profile.query.filter_by(user_id=session["user_id"]).first()
    booking = Booking.query.filter_by(id=booking_id).first()

    if not booking or booking.exam_slot.examiner_id != examiner.id:
        flash("Booking not found or does not belong to your slot.", "error")
        return redirect(url_for("examiner_dashboard"))

    if booking.status == "Cancelled":
        flash("Cannot evaluate a cancelled booking.", "error")
        return redirect(url_for("examiner_dashboard"))

    if date.today() < booking.exam_slot.slot_date:
        flash("Evaluation is only allowed on or after the exam slot date.", "error")
        return redirect(url_for("examiner_dashboard"))

    rubrics = Rubric.query.filter_by(exam_id=booking.exam_id).all()
    if not rubrics:
        flash("No rubrics configured for this exam. Ask Admin to add rubrics first.", "error")
        return redirect(url_for("examiner_dashboard"))

    total_weight = round(sum(r.weightage for r in rubrics), 2)
    if total_weight != 100.0:
        flash(f"Rubric weightage must total 100% before evaluation (currently {total_weight}%).", "error")
        return redirect(url_for("examiner_dashboard"))

    existing_scores = {}
    if booking.evaluation:
        for sc in booking.evaluation.scores:
            existing_scores[sc.rubric_id] = sc.marks

    exam_max = booking.examination.max_marks

    if request.method == "POST":
        remarks = request.form.get("remarks", "").strip()
        result_status = request.form.get("result_status", "Published")
        weighted_total = 0.0
        entries = []

        typed_scores = {}
        for r in rubrics:
            typed_scores[r.id] = request.form.get(f"rubric_{r.id}", "").strip()

        for r in rubrics:
            raw_str = typed_scores[r.id]
            mark_val = float(raw_str) if raw_str else 0.0

            if mark_val < 0 or mark_val > r.max_marks:
                flash(f"Marks for '{r.criteria}' must be between 0 and {r.max_marks}.", "error")
                return render_template(
                    "Examiner_rubrics.html",
                    booking=booking,
                    rubrics=rubrics,
                    existing_scores=typed_scores,
                )

            weighted_mark = (mark_val / r.max_marks) * (r.weightage / 100.0) * exam_max
            weighted_total += weighted_mark
            entries.append((r.id, mark_val))

        evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()
        if not evaluation:
            evaluation = Evaluation(booking_id=booking.id, examiner_id=examiner.id)
            db.session.add(evaluation)
            db.session.commit()

        evaluation.marks_obtained = round(weighted_total, 2)
        evaluation.remarks = remarks
        evaluation.result_status = result_status

        old_scores = Evaluation_Score.query.filter_by(evaluation_id=evaluation.id).all()
        for s in old_scores:
            db.session.delete(s)
        db.session.commit()

        for r_id, mark_val in entries:
            db.session.add(Evaluation_Score(evaluation_id=evaluation.id, rubric_id=r_id, marks=mark_val))

        booking.status = "Completed"

        slot = booking.exam_slot
        any_pending = False
        for b in slot.bookings:
            if b.status == "Booked":
                any_pending = True
                break
        if not any_pending and len(slot.bookings) > 0:
            slot.status = "Completed"

        db.session.commit()
        flash("Evaluation saved successfully.", "success")
        return redirect(url_for("examiner_dashboard"))

    return render_template(
        "Examiner_rubrics.html",
        booking=booking,
        rubrics=rubrics,
        existing_scores=existing_scores,
    )


# =========================================================
# 4. STUDENT ROUTES
# =========================================================

@app.route("/student_dashboard")
def student_dashboard():
    if not check_role("s"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(user_id=session["user_id"]).first()
    search = request.args.get("search", "").strip().lower()
    course_filter = request.args.get("course_id", "").strip()
    type_filter = request.args.get("exam_type", "").strip().lower()

    all_open_exams = Examination.query.filter_by(status="Booking Open").all()
    open_exams = []
    for ex in all_open_exams:
        if search and search not in ex.title.lower():
            continue
        if course_filter and str(ex.course_id) != course_filter:
            continue
        if type_filter and (not ex.exam_type or type_filter != ex.exam_type.lower()):
            continue
        open_exams.append(ex)

    my_bookings = Booking.query.filter_by(student_id=student.id).all()
    upcoming = []
    published_results = []
    for b in my_bookings:
        if b.status == "Booked":
            upcoming.append(b)
        if b.evaluation and b.evaluation.result_status == "Published":
            published_results.append(b)

    courses = Course.query.filter_by(status="Approved").all()

    return render_template(
        "student_dashboard.html",
        student=student,
        open_exams=open_exams,
        courses=courses,
        bookings=upcoming,
        results=published_results,
        search=search,
        course_filter=course_filter,
        type_filter=type_filter,
    )


@app.route("/student_profile", methods=["GET", "POST"])
def student_profile():
    if not check_role("s"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(user_id=session["user_id"]).first()

    if request.method == "POST":
        new_roll = request.form.get("roll_no", "").strip() or None
        if new_roll:
            dup = Student_Profile.query.filter_by(roll_no=new_roll).first()
            if dup and dup.id != student.id:
                flash("This Roll Number is already taken by another student.", "error")
                return render_template("Profile.html", student=student)

        student.user.name = request.form.get("name", student.user.name).strip()
        student.roll_no = new_roll
        student.department = request.form.get("department", "").strip()
        sem = request.form.get("semester", "").strip()
        student.semester = int(sem) if sem else None
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("student_dashboard"))

    return render_template("Profile.html", student=student)


@app.route("/book_slot/<int:slot_id>", methods=["POST"])
def book_slot(slot_id):
    if not check_role("s"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(user_id=session["user_id"]).first()
    slot = Exam_Slot.query.filter_by(id=slot_id).first()
    if not slot:
        flash("Slot not found.", "error")
        return redirect(url_for("student_dashboard"))

    exam = slot.examination
    today = date.today()

    if exam.status != "Booking Open":
        flash("Booking is not open for this exam.", "error")
        return redirect(url_for("student_dashboard"))
    if (exam.booking_start and today < exam.booking_start) or (exam.booking_end and today > exam.booking_end):
        flash("Today is outside the booking window.", "error")
        return redirect(url_for("student_dashboard"))

    if slot.status != "Available" or slot.available_seats <= 0:
        flash("This slot is full or unavailable.", "error")
        return redirect(url_for("student_dashboard"))

    existing_bookings = Booking.query.filter_by(student_id=student.id, exam_id=exam.id).all()
    for b in existing_bookings:
        if b.status in ["Booked", "Completed"]:
            flash("You have already booked or completed this examination.", "error")
            return redirect(url_for("student_dashboard"))

    new_booking = Booking(
        student_id=student.id,
        exam_id=exam.id,
        slot_id=slot.id,
        status="Booked",
    )
    slot.available_seats -= 1
    if slot.available_seats == 0:
        slot.status = "Full"

    db.session.add(new_booking)
    db.session.commit()
    flash("Exam slot booked successfully!", "success")
    return redirect(url_for("student_dashboard"))


@app.route("/cancel_slot/<int:booking_id>", methods=["POST"])
def cancel_slot(booking_id):
    if not check_role("s"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(user_id=session["user_id"]).first()
    booking = Booking.query.filter_by(id=booking_id).first()

    if not booking or booking.student_id != student.id or booking.status != "Booked":
        flash("Invalid booking or already cancelled.", "error")
        return redirect(url_for("student_dashboard"))

    today = date.today()
    if booking.examination.booking_end and today > booking.examination.booking_end:
        flash("Cancellation deadline has passed.", "error")
        return redirect(url_for("student_dashboard"))

    booking.status = "Cancelled"
    booking.cancelled_on = datetime.utcnow()

    slot = booking.exam_slot
    slot.available_seats += 1
    if slot.status == "Full":
        slot.status = "Available"

    db.session.commit()
    flash("Booking cancelled and seat freed.", "success")
    return redirect(url_for("student_dashboard"))


@app.route("/exam_history")
def student_history_page():
    if not check_role("s"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(user_id=session["user_id"]).first()
    all_bookings = Booking.query.filter_by(student_id=student.id).all()
    return render_template("exam_history.html", student=student, bookings=all_bookings)


@app.route("/results")
def student_results():
    if not check_role("s"):
        return redirect(url_for("signin"))

    student = Student_Profile.query.filter_by(user_id=session["user_id"]).first()
    bookings = Booking.query.filter_by(student_id=student.id).all()
    published = []
    for b in bookings:
        if b.evaluation and b.evaluation.result_status == "Published":
            published.append(b)
    return render_template("results.html", student=student, results=published)