from app import app, db, Teacher, Course, Student, Attendance

with app.app_context():
    teacher = Teacher.query.filter_by(email='test@example.com').first()
    if not teacher:
        teacher = Teacher(name='Test Teacher', email='test@example.com', password='pass')
        db.session.add(teacher)
        db.session.commit()
    course = Course.query.filter_by(name='Math Test', teacher_id=teacher.id).first()
    if not course:
        course = Course(name='Math Test', teacher_id=teacher.id)
        db.session.add(course)
        db.session.commit()

    with app.test_client() as client:
        resp = client.post('/add_student', json={
            'name': 'Alice',
            'student_id': 'S001',
            'email': 'alice@example.com',
            'course_id': course.id,
            'teacher_id': teacher.id
        })
        print('add_student', resp.status_code, resp.json)

        student = Student.query.filter_by(student_id='S001', course_id=course.id).first()
        if student:
            resp = client.put(f'/students/{student.id}', json={
                'name': 'Alice Updated',
                'student_id': 'S001',
                'email': 'alice2@example.com',
                'course_id': course.id,
                'teacher_id': teacher.id,
                'remove_face': True
            })
            print('update_student', resp.status_code, resp.json)

            resp = client.delete(f'/students/{student.id}', json={
                'course_id': course.id,
                'teacher_id': teacher.id
            })
            print('delete_student', resp.status_code, resp.json)

        resp = client.put(f'/courses/{course.id}', json={
            'teacher_id': teacher.id,
            'name': 'Math Test Updated'
        })
        print('update_course', resp.status_code, resp.json)

        resp = client.delete(f'/courses/{course.id}', json={
            'teacher_id': teacher.id
        })
        print('delete_course', resp.status_code, resp.json)
