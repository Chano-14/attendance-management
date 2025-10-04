from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime, date
import os
import cv2
import face_recognition
import numpy as np
from PIL import Image
import base64
import io
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import inch

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
CORS(app)

# Database Models
class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teacher.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    teacher = db.relationship('Teacher', backref=db.backref('courses', lazy=True))


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    student_id = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    face_encoding = db.Column(db.Text)  # Store face encoding as text
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)

    course = db.relationship('Course', backref=db.backref('students', lazy=True))

    __table_args__ = (
        db.UniqueConstraint('student_id', 'course_id', name='uq_student_course'),
    )

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # 'present', 'absent', 'late'
    teacher_id = db.Column(db.Integer, db.ForeignKey('teacher.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship('Student', backref=db.backref('attendances', lazy=True))
    course = db.relationship('Course', backref=db.backref('attendances', lazy=True))
    teacher = db.relationship('Teacher', backref=db.backref('attendances', lazy=True))


# Create tables
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        teacher = Teacher.query.filter_by(email=email, password=password).first()
        if teacher:
            return jsonify({'success': True, 'teacher_id': teacher.id, 'name': teacher.name})
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'})
    
    return render_template('login.html')





@app.route('/courses', methods=['GET', 'POST'])
def courses():
    if request.method == 'POST':
        data = request.get_json()
        teacher_id = data.get('teacher_id')
        name = (data.get('name') or '').strip()

        if not teacher_id or not name:
            return jsonify({'success': False, 'message': 'Course name is required'}), 400

        teacher = Teacher.query.get(teacher_id)
        if not teacher:
            return jsonify({'success': False, 'message': 'Teacher not found'}), 404

        course = Course(name=name, teacher_id=teacher.id)
        db.session.add(course)
        db.session.commit()

        return jsonify({'success': True, 'course': {'id': course.id, 'name': course.name}})

    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    courses = Course.query.filter_by(teacher_id=teacher.id).order_by(Course.created_at.asc()).all()

    return render_template('courses.html', teacher=teacher, courses=courses)


@app.route('/logout')
def logout():
    return redirect(url_for('login'))

@app.route('/dashboard')

def dashboard():
    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    course_id = request.args.get('course_id')
    if not course_id:
        return redirect(url_for('courses', teacher_id=teacher_id))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    try:
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return redirect(url_for('courses', teacher_id=teacher_id))

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return redirect(url_for('courses', teacher_id=teacher_id))

    # Get attendance statistics scoped to the course
    today = date.today()
    total_students = Student.query.filter_by(course_id=course.id).count()
    present_today = Attendance.query.filter_by(date=today, status='present', course_id=course.id).count()
    attendance_records = (
        db.session.query(Attendance, Student)
        .join(Student)
        .filter(
            Attendance.date == today,
            Attendance.course_id == course.id
        )
        .all()
    )

    return render_template('dashboard.html',
                           teacher=teacher,
                           course=course,
                           total_students=total_students,
                           present_today=present_today,
                           attendance_records=attendance_records)


@app.route('/students')

def students():
    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    course_id = request.args.get('course_id')
    if not course_id:
        return redirect(url_for('courses', teacher_id=teacher_id))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    try:
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return redirect(url_for('courses', teacher_id=teacher_id))

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return redirect(url_for('courses', teacher_id=teacher_id))

    students = Student.query.filter_by(course_id=course.id).order_by(Student.created_at.asc()).all()
    return render_template('students.html',
                         students=students,
                         teacher_id=teacher_id,
                         course=course)


@app.route('/add_student', methods=['POST'])
def add_student():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    student_code = (data.get('student_id') or '').strip()
    email = (data.get('email') or '').strip()
    face_image = data.get('face_image')  # Base64 encoded image
    course_id = data.get('course_id')
    teacher_id = data.get('teacher_id')

    if not course_id or not teacher_id:
        return jsonify({'success': False, 'message': 'Course and teacher are required'}), 400

    try:
        course_id_int = int(course_id)
        teacher_id_int = int(teacher_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid course or teacher specified'}), 400

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher_id_int).first()
    if not course:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    if not name or not student_code or not email:
        return jsonify({'success': False, 'message': 'Name, student ID, and email are required'}), 400

    existing_student = Student.query.filter_by(student_id=student_code, course_id=course.id).first()
    if existing_student:
        return jsonify({'success': False, 'message': 'Student ID already exists in this course'}), 409

    face_encoding = None
    if face_image:
        try:
            image_data = base64.b64decode(face_image.split(',')[1])
            image = Image.open(io.BytesIO(image_data))
            image = np.array(image)

            if len(image.shape) == 3:
                image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            face_encodings = face_recognition.face_encodings(image)
            if face_encodings:
                face_encoding = face_encodings[0].tobytes().hex()
        except Exception as e:
            print(f"Error processing face image: {e}")

    new_student = Student(
        name=name,
        student_id=student_code,
        email=email,
        face_encoding=face_encoding,
        course_id=course.id
    )

    db.session.add(new_student)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Student added successfully',
        'student': {
            'id': new_student.id,
            'name': new_student.name,
            'student_id': new_student.student_id,
            'email': new_student.email
        }
    })


@app.route('/students/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    data = request.get_json() or {}
    teacher_id = data.get('teacher_id')
    course_id = data.get('course_id')
    name = (data.get('name') or '').strip()
    student_code = (data.get('student_id') or '').strip()
    email = (data.get('email') or '').strip()
    face_image = data.get('face_image')
    remove_face = data.get('remove_face')

    if not teacher_id or not course_id:
        return jsonify({'success': False, 'message': 'Teacher and course are required'}), 400

    try:
        teacher_id_int = int(teacher_id)
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid teacher or course specified'}), 400

    teacher = Teacher.query.get(teacher_id_int)
    if not teacher:
        return jsonify({'success': False, 'message': 'Teacher not found'}), 404

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    student = Student.query.filter_by(id=student_id, course_id=course.id).first()
    if not student:
        return jsonify({'success': False, 'message': 'Student not found in this course'}), 404

    if not name or not student_code or not email:
        return jsonify({'success': False, 'message': 'Name, student ID, and email are required'}), 400

    existing_student = Student.query.filter(
        Student.course_id == course.id,
        Student.student_id == student_code,
        Student.id != student.id
    ).first()
    if existing_student:
        return jsonify({'success': False, 'message': 'Another student already uses this ID in this course'}), 409

    face_encoding = student.face_encoding
    if face_image:
        try:
            image_data = base64.b64decode(face_image.split(',')[1])
            image = Image.open(io.BytesIO(image_data))
            image = np.array(image)

            if len(image.shape) == 3:
                image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            face_encodings = face_recognition.face_encodings(image)
            if face_encodings:
                face_encoding = face_encodings[0].tobytes().hex()
        except Exception as e:
            print(f"Error processing face image for update: {e}")
            return jsonify({'success': False, 'message': 'Unable to process face image'}), 400
    elif remove_face:
        face_encoding = None

    student.name = name
    student.student_id = student_code
    student.email = email
    student.face_encoding = face_encoding

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Student updated successfully',
        'student': {
            'id': student.id,
            'name': student.name,
            'student_id': student.student_id,
            'email': student.email
        }
    })


@app.route('/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    data = request.get_json() or {}
    teacher_id = data.get('teacher_id')
    course_id = data.get('course_id')

    if not teacher_id or not course_id:
        return jsonify({'success': False, 'message': 'Teacher and course are required'}), 400

    try:
        teacher_id_int = int(teacher_id)
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid teacher or course specified'}), 400

    teacher = Teacher.query.get(teacher_id_int)
    if not teacher:
        return jsonify({'success': False, 'message': 'Teacher not found'}), 404

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    student = Student.query.filter_by(id=student_id, course_id=course.id).first()
    if not student:
        return jsonify({'success': False, 'message': 'Student not found in this course'}), 404

    Attendance.query.filter_by(student_id=student.id).delete(synchronize_session=False)
    db.session.delete(student)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Student deleted successfully'})


@app.route('/courses/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    data = request.get_json() or {}
    teacher_id = data.get('teacher_id')
    name = (data.get('name') or '').strip()

    if not teacher_id or not name:
        return jsonify({'success': False, 'message': 'Teacher and course name are required'}), 400

    try:
        teacher_id_int = int(teacher_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid teacher specified'}), 400

    teacher = Teacher.query.get(teacher_id_int)
    if not teacher:
        return jsonify({'success': False, 'message': 'Teacher not found'}), 404

    course = Course.query.filter_by(id=course_id, teacher_id=teacher.id).first()
    if not course:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    duplicate_course = Course.query.filter(
        Course.teacher_id == teacher.id,
        Course.name == name,
        Course.id != course.id
    ).first()
    if duplicate_course:
        return jsonify({'success': False, 'message': 'You already have a course with this name'}), 409

    course.name = name
    db.session.commit()

    return jsonify({'success': True, 'message': 'Course updated successfully', 'course': {'id': course.id, 'name': course.name}})


@app.route('/courses/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    data = request.get_json() or {}
    teacher_id = data.get('teacher_id')

    if not teacher_id:
        return jsonify({'success': False, 'message': 'Teacher is required'}), 400

    try:
        teacher_id_int = int(teacher_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid teacher specified'}), 400

    teacher = Teacher.query.get(teacher_id_int)
    if not teacher:
        return jsonify({'success': False, 'message': 'Teacher not found'}), 404

    course = Course.query.filter_by(id=course_id, teacher_id=teacher.id).first()
    if not course:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    Attendance.query.filter_by(course_id=course.id).delete(synchronize_session=False)
    Student.query.filter_by(course_id=course.id).delete(synchronize_session=False)
    db.session.delete(course)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Course deleted successfully'})

@app.route('/attendance')

def attendance():
    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    course_id = request.args.get('course_id')
    if not course_id:
        return redirect(url_for('courses', teacher_id=teacher_id))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    try:
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return redirect(url_for('courses', teacher_id=teacher_id))

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return redirect(url_for('courses', teacher_id=teacher_id))

    today = date.today()
    attendance_records = (
        db.session.query(Attendance, Student)
        .join(Student)
        .filter(
            Attendance.date == today,
            Attendance.course_id == course.id
        )
        .all()
    )

    all_students = Student.query.filter_by(course_id=course.id).order_by(Student.name.asc()).all()

    return render_template('attendance.html',
                         attendance_records=attendance_records,
                         all_students=all_students,
                         teacher_id=teacher_id,
                         course=course,
                         today=today)


@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    data = request.get_json() or {}
    student_id = data.get('student_id')
    status = (data.get('status') or '').lower()
    teacher_id = data.get('teacher_id')
    course_id = data.get('course_id')

    if not all([student_id, status, teacher_id, course_id]):
        return jsonify({'success': False, 'message': 'Student, status, teacher, and course are required'}), 400

    if status not in {'present', 'absent', 'late'}:
        return jsonify({'success': False, 'message': 'Invalid attendance status'}), 400

    try:
        student_id_int = int(student_id)
        teacher_id_int = int(teacher_id)
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid identifiers provided'}), 400

    course = Course.query.get(course_id_int)
    if not course or course.teacher_id != teacher_id_int:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    student = Student.query.filter_by(id=student_id_int, course_id=course.id).first()
    if not student:
        return jsonify({'success': False, 'message': 'Student not found in this course'}), 404

    today = date.today()
    now = datetime.now().time()

    existing_attendance = Attendance.query.filter_by(
        student_id=student.id,
        course_id=course.id,
        date=today
    ).first()

    if existing_attendance:
        existing_attendance.status = status
        existing_attendance.time = now
    else:
        new_attendance = Attendance(
            student_id=student.id,
            course_id=course.id,
            date=today,
            time=now,
            status=status,
            teacher_id=teacher_id_int
        )
        db.session.add(new_attendance)

    db.session.commit()

    return jsonify({'success': True, 'message': 'Attendance marked successfully'})


@app.route('/facial_recognition')

def facial_recognition():
    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    course_id = request.args.get('course_id')
    if not course_id:
        return redirect(url_for('courses', teacher_id=teacher_id))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    try:
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return redirect(url_for('courses', teacher_id=teacher_id))

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return redirect(url_for('courses', teacher_id=teacher_id))

    return render_template('facial_recognition.html', teacher_id=teacher_id, course=course)


@app.route('/recognize_face', methods=['POST'])
def recognize_face():
    data = request.get_json() or {}
    image_data = data.get('image')  # Base64 encoded image
    teacher_id = data.get('teacher_id')
    course_id = data.get('course_id')

    if not image_data or not teacher_id or not course_id:
        return jsonify({'success': False, 'message': 'Image, teacher, and course are required'}), 400

    try:
        teacher_id_int = int(teacher_id)
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid identifiers provided'}), 400

    teacher = Teacher.query.get(teacher_id_int)
    if not teacher:
        return jsonify({'success': False, 'message': 'Teacher not found'}), 404

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return jsonify({'success': False, 'message': 'Course not found for this teacher'}), 404

    try:
        image_bytes = base64.b64decode(image_data.split(',')[1])
        image = Image.open(io.BytesIO(image_bytes))
        image = np.array(image)

        if len(image.shape) == 3:
            image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        face_encodings = face_recognition.face_encodings(image)

        if not face_encodings:
            return jsonify({'success': False, 'message': 'No face detected'})

        students = Student.query.filter(
            Student.course_id == course.id,
            Student.face_encoding.isnot(None)
        ).all()

        known_students = []
        known_encodings = []

        for student in students:
            if not student.face_encoding:
                continue
            try:
                known_encoding = np.frombuffer(bytes.fromhex(student.face_encoding), dtype=np.float64)
                known_students.append(student)
                known_encodings.append(known_encoding)
            except Exception as e:
                print(f"Error loading stored encoding: {e}")

        if not known_encodings:
            return jsonify({'success': False, 'message': 'No registered faces available for this course'})

        recognized_students = []
        marked_student_ids = set()
        unrecognized_faces = 0
        today = date.today()

        recognition_tolerance = 0.5

        for unknown_encoding in face_encodings:
            face_distances = face_recognition.face_distance(known_encodings, unknown_encoding)
            if face_distances.size == 0:
                unrecognized_faces += 1
                continue

            best_idx = int(np.argmin(face_distances))
            best_distance = float(face_distances[best_idx])

            if best_distance > recognition_tolerance:
                unrecognized_faces += 1
                continue

            student = known_students[best_idx]
            if student.id in marked_student_ids:
                continue

            now = datetime.now().time()

            existing_attendance = Attendance.query.filter_by(
                student_id=student.id,
                course_id=course.id,
                date=today
            ).first()

            if not existing_attendance:
                new_attendance = Attendance(
                    student_id=student.id,
                    course_id=course.id,
                    date=today,
                    time=now,
                    status='present',
                    teacher_id=teacher.id
                )
                db.session.add(new_attendance)
            else:
                existing_attendance.status = 'present'
                existing_attendance.time = now

            recognized_students.append({
                'id': student.id,
                'name': student.name,
                'student_id': student.student_id,
                'confidence': round(1 - best_distance, 3)
            })
            marked_student_ids.add(student.id)

        if recognized_students:
            db.session.commit()
            message_parts = [f"Marked {len(recognized_students)} student(s) present."]
            if unrecognized_faces:
                message_parts.append(f"{unrecognized_faces} face(s) not recognized.")
            return jsonify({
                'success': True,
                'message': ' '.join(message_parts),
                'recognized_students': recognized_students,
                'unrecognized_faces': unrecognized_faces,
                'total_detected_faces': len(face_encodings)
            })

        if unrecognized_faces:
            return jsonify({
                'success': False,
                'message': 'Face(s) detected but not recognized',
                'unrecognized_faces': unrecognized_faces,
                'total_detected_faces': len(face_encodings)
            })

        return jsonify({'success': False, 'message': 'Face not recognized'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error processing image: {str(e)}'})


@app.route('/reports')

def reports():
    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    course_id = request.args.get('course_id')
    if not course_id:
        return redirect(url_for('courses', teacher_id=teacher_id))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    try:
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return redirect(url_for('courses', teacher_id=teacher_id))

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return redirect(url_for('courses', teacher_id=teacher_id))

    attendance_summary = (
        db.session.query(
            Student.name,
            Student.student_id,
            db.func.count(Attendance.id).label('total_days'),
            db.func.coalesce(db.func.sum(db.case((Attendance.status == 'present', 1), else_=0)), 0).label('present_days'),
            db.func.coalesce(db.func.sum(db.case((Attendance.status == 'late', 1), else_=0)), 0).label('late_days')
        )
        .outerjoin(Attendance, (Attendance.student_id == Student.id) & (Attendance.course_id == course.id))
        .filter(Student.course_id == course.id)
        .group_by(Student.id)
        .all()
    )

    return render_template('reports.html',
                         attendance_summary=attendance_summary,
                         teacher_id=teacher_id,
                         course=course)


@app.route('/generate_pdf_report')

def generate_pdf_report():
    teacher_id = request.args.get('teacher_id')
    if not teacher_id:
        return redirect(url_for('login'))

    course_id = request.args.get('course_id')
    if not course_id:
        return redirect(url_for('courses', teacher_id=teacher_id))

    teacher = Teacher.query.get(teacher_id)
    if not teacher:
        return redirect(url_for('login'))

    try:
        course_id_int = int(course_id)
    except (TypeError, ValueError):
        return redirect(url_for('courses', teacher_id=teacher_id))

    course = Course.query.filter_by(id=course_id_int, teacher_id=teacher.id).first()
    if not course:
        return redirect(url_for('courses', teacher_id=teacher_id))

    attendance_summary = (
        db.session.query(
            Student.name,
            Student.student_id,
            db.func.count(Attendance.id).label('total_days'),
            db.func.coalesce(db.func.sum(db.case((Attendance.status == 'present', 1), else_=0)), 0).label('present_days'),
            db.func.coalesce(db.func.sum(db.case((Attendance.status == 'late', 1), else_=0)), 0).label('late_days')
        )
        .outerjoin(Attendance, (Attendance.student_id == Student.id) & (Attendance.course_id == course.id))
        .filter(Student.course_id == course.id)
        .group_by(Student.id)
        .all()
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    title = Paragraph("Attendance Report", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))

    data = [['Student Name', 'Student ID', 'Total Days', 'Present Days', 'Late Days', 'Attendance %']]

    for record in attendance_summary:
        attendance_percentage = (record.present_days / record.total_days * 100) if record.total_days > 0 else 0
        data.append([
            record.name,
            record.student_id,
            str(record.total_days),
            str(record.present_days),
            str(record.late_days),
            f"{attendance_percentage:.1f}%"
        ])

    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))

    story.append(table)

    doc.build(story)
    buffer.seek(0)

    return buffer.getvalue(), 200, {
        'Content-Type': 'application/pdf',
        'Content-Disposition': 'attachment; filename=attendance_report.pdf'
    }


@app.route('/create_demo_teacher', methods=['POST'])
def create_demo_teacher():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    name = email.split('@')[0].replace('.', ' ').title()
    
    # Create teacher for demo
    teacher = Teacher(name=name, email=email, password=password)
    db.session.add(teacher)
    db.session.commit()
    
    return jsonify({'success': True, 'teacher_id': teacher.id, 'name': teacher.name})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)



