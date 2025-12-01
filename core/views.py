from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils import timezone
from django import forms
from django.db.models import Q, Count, Avg
from django.contrib.auth.models import Group

from .models import Course, Grade, Enrollment, Lesson, Student, Teacher, Attendance
from .forms import StudentForm, LessonForm

@staff_member_required
def reports_home(request):
    return render(request, 'reports/reports_home.html')

def index(request):
    return render(request, 'index.html')

def public_courses(request):
    courses = Course.objects.select_related('direction', 'teacher')
    return render(request, 'public_courses.html', {'courses': courses})

def public_schedule(request):
    lessons = Lesson.objects.select_related('course', 'teacher').order_by('date', 'time')
    return render(request, 'public_schedule.html', {'lessons': lessons})

def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    return redirect('login')

@login_required
def schedule_report(request):
    user = request.user

    if hasattr(user, 'teacher'):
        # Преподаватель видит только свои занятия
        teacher = user.teacher
        lessons = Lesson.objects.select_related('course', 'course__teacher')\
            .filter(course__teacher=teacher)\
            .order_by('date', 'time')
    else:
        # Админ — все занятия
        lessons = Lesson.objects.select_related('course', 'course__teacher')\
            .order_by('date', 'time')

    return render(request, 'schedule_report.html', {'lessons': lessons})

@login_required
def courses_report(request):
    user = request.user

    if hasattr(user, 'teacher'):
        return redirect('dashboard')  # преподавателям нельзя

    courses = Course.objects.select_related('teacher')\
        .annotate(
            student_count=Count('enrollment'),
            avg_grade=Avg('grade__grade')
        ).order_by('title')

    return render(request, 'courses_report.html', {'courses': courses})

@login_required
def grades_report(request):
    user = request.user

    if hasattr(user, 'teacher'):
        # Преподаватель — получаем только его курсы
        teacher = user.teacher
        grades = Grade.objects.select_related('student', 'course')\
            .filter(course__teacher=teacher)\
            .order_by('course__title', 'student__last_name')
    else:
        # Админ или кто-то с правами — все курсы
        grades = Grade.objects.select_related('student', 'course')\
            .order_by('course__title', 'student__last_name')

    return render(request, 'grades_report.html', {'grades': grades})

@login_required
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Студент успешно добавлен.")
            return redirect('dashboard')  # можно сделать redirect на список студентов
    else:
        form = StudentForm()
    return render(request, 'add_student.html', {'form': form})

@login_required
def dashboard(request):
    user = request.user

    if user.groups.filter(name="Студенты").exists():
        student = Student.objects.get(email=user.email)
        courses = Course.objects.filter(
            enrollment__student=student,
            enrollment__status='подтверждена'
        ).distinct()
        grades = Grade.objects.filter(student=student)
        lessons = Lesson.objects.filter(course__in=courses).order_by('date', 'time')

        pending_enrollments = Enrollment.objects.filter(student=student, status='ожидание')
        rejected_enrollments = Enrollment.objects.filter(
            student=student,
            status='отклонена'
        ).select_related('course')

        return render(request, 'student_dashboard.html', {
            'student': student,
            'courses': courses,
            'grades': grades,
            'lessons': lessons,
            'pending_enrollments': pending_enrollments,
            'rejected_enrollments': rejected_enrollments,
        })

    elif user.groups.filter(name="Преподаватели").exists():
        try:
            teacher = Teacher.objects.get(user=request.user)
        except Teacher.DoesNotExist:
            return render(request, 'error.html', {'message': 'Нет данных преподавателя'})

        courses = Course.objects.filter(teacher=teacher)
        lessons = Lesson.objects.filter(course__in=courses).order_by('date', 'time')
        enrollments = Enrollment.objects.filter(
            course__in=courses,
            status='подтверждена'
        ).select_related('student', 'course')
        attendance_stats = {}
        for course in courses:
            lesson_ids = Lesson.objects.filter(course=course).values_list('id', flat=True)
            total_students = Enrollment.objects.filter(course=course, status='подтверждена').count()
            attended_students = Attendance.objects.filter(
                lesson_id__in=lesson_ids,
                present=True
            ).values('student').distinct().count()
            attendance_stats[course.id] = {
                'total': total_students,
                'attended': attended_students
            }
        

        return render(request, 'teacher_dashboard.html', {
            'teacher': teacher,
            'courses': courses,
            'lessons': lessons,
            'enrollments': enrollments,
            'attendance_stats': attendance_stats,
        })


    else:
        return redirect('/admin/')


@login_required
def assign_grade(request, course_id):
    user = request.user
    try:
        teacher = Teacher.objects.get(user=user)
    except Teacher.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не привязаны к преподавателю.'})

    course = Course.objects.get(id=course_id, teacher=teacher)
    enrollments = Enrollment.objects.filter(
        course=course,
        status='подтверждена'
    ).select_related('student')


    class GradeForm(forms.Form):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for e in enrollments:
                field_name = f"grade_{e.student.id}"
                self.fields[field_name] = forms.IntegerField(
                    label=f"{e.student.last_name} {e.student.first_name}",
                    min_value=0, max_value=100, required=False
                )

    if request.method == 'POST':
        form = GradeForm(request.POST)
        if form.is_valid():
            for e in enrollments:
                grade_val = form.cleaned_data.get(f"grade_{e.student.id}")
                if grade_val is not None:
                    Grade.objects.update_or_create(
                        student=e.student,
                        course=course,
                        defaults={'grade': grade_val}
                    )
            messages.success(request, "Оценки обновлены.")
            return redirect('dashboard')
    else:
        form = GradeForm()

    return render(request, 'assign_grades.html', {
        'form': form,
        'course': course
    })

@login_required
def course_students(request, course_id):
    user = request.user
    try:
        teacher = Teacher.objects.get(user=user)
    except Teacher.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не преподаватель.'})

    course = Course.objects.get(id=course_id, teacher=teacher)
    enrollments = Enrollment.objects.filter(
        course=course,
        status='подтверждена'
    ).select_related('student')


    return render(request, 'course_students.html', {
        'course': course,
        'enrollments': enrollments
    })

@login_required
def available_courses(request):
    user = request.user
    try:
        student = Student.objects.get(user=request.user)

    except Student.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не студент.'})

    enrolled_courses = Enrollment.objects.filter(
        student=student
    ).exclude(status='отклонена').values_list('course_id', flat=True)

    courses = Course.objects.exclude(id__in=enrolled_courses)

    return render(request, 'available_courses.html', {
        'courses': courses
    })

@login_required
def enroll_course(request, course_id):
    user = request.user
    try:
        student = Student.objects.get(user=user)
    except Student.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не студент.'})

    course = Course.objects.get(id=course_id)

    enrollment, created = Enrollment.objects.get_or_create(
        student=student,
        course=course,
        defaults={
            'enrollment_date': timezone.now(),
            'status': 'ожидание'
        }
    )

    if not created:
        if enrollment.status == 'отклонена':
            # повторная заявка → обновляем статус и дату
            enrollment.status = 'ожидание'
            enrollment.enrollment_date = timezone.now()
            enrollment.save()
            messages.info(request, f'Вы повторно подали заявку на курс "{course.title}".')
        else:
            messages.warning(request, f'Вы уже подали заявку на курс "{course.title}".')
    else:
        messages.success(request, f'Вы успешно подали заявку на курс "{course.title}".')

    return redirect('dashboard')

@login_required
def pending_requests(request):
    user = request.user
    try:
        teacher = Teacher.objects.get(user=user)
    except Teacher.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не преподаватель.'})

    # Все заявки на курсы, которые ведёт преподаватель
    enrollments = Enrollment.objects.filter(
        course__teacher=teacher,
        status='ожидание'
    ).select_related('student', 'course')

    return render(request, 'pending_requests.html', {'enrollments': enrollments})


@login_required
def handle_enrollment(request, enrollment_id, action):
    enrollment = get_object_or_404(Enrollment, id=enrollment_id)

    if action == 'approve':
        enrollment.status = 'подтверждена'
        messages.success(request, f'Заявка от {enrollment.student.last_name} подтверждена.')
    elif action == 'reject':
        enrollment.status = 'отклонена'
        messages.info(request, f'Заявка от {enrollment.student.last_name} отклонена.')

    enrollment.save()
    return redirect('pending_requests')

@login_required
def view_grades(request, course_id):
    user = request.user

    # Проверка: только для преподавателя
    try:
        teacher = Teacher.objects.get(user=user)
    except Teacher.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не преподаватель.'})

    # Получаем курс и оценки
    course = get_object_or_404(Course, id=course_id, teacher=teacher)

    grades = Grade.objects.filter(course=course).select_related('student')

    return render(request, 'view_grades.html', {
        'course': course,
        'grades': grades
    })

@login_required
def remove_student_from_course(request, course_id, student_id):
    user = request.user
    try:
        teacher = Teacher.objects.get(user=user)
    except Teacher.DoesNotExist:
        return render(request, 'error.html', {'message': 'Вы не преподаватель.'})

    course = get_object_or_404(Course, id=course_id, teacher=teacher)
    student = get_object_or_404(Student, id=student_id)

    # Удаление записи о зачислении
    enrollment = Enrollment.objects.filter(
        course=course,
        student=student,
        status='подтверждена'
    ).first()

    if enrollment:
        enrollment.delete()

        # Удаление оценки, если есть
        Grade.objects.filter(course=course, student=student).delete()

        messages.success(request, f'Студент {student.last_name} удалён с курса вместе с оценкой.')
    else:
        messages.warning(request, 'Студент не найден или не был зачислен.')

    return redirect('course_students', course_id=course.id)

@login_required
def admin_dashboard(request):
    if not request.user.is_superuser:
        return render(request, 'error.html', {'message': 'Доступ только для администратора.'})

    courses = Course.objects.all()
    teachers = Teacher.objects.select_related('user').all()
    students = Student.objects.select_related('user').all()
    enrollments = Enrollment.objects.select_related('student', 'course').all()

    return render(request, 'admin_dashboard.html', {
        'courses': courses,
        'teachers': teachers,
        'students': students,
        'enrollments': enrollments
    })



@login_required
def mark_attendance(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    students = Student.objects.filter(enrollment__course=lesson.course, enrollment__status='подтверждена').distinct()

    if request.method == 'POST':
        for student in students:
            present = f'present_{student.id}' in request.POST
            Attendance.objects.update_or_create(
                student=student,
                lesson=lesson,
                defaults={'present': present}
            )
        messages.success(request, 'Посещаемость обновлена.')
        return redirect('dashboard')

    # если GET
    attendances = {att.student.id: att.present for att in Attendance.objects.filter(lesson=lesson)}
    return render(request, 'mark_attendance.html', {
        'lesson': lesson,
        'students': students,
        'attendances': attendances,
    })


@login_required
def view_attendance(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    lessons = Lesson.objects.filter(course=course).order_by('date')
    # получаем студентов, у которых есть Attendance по этому курсу
    students = Student.objects.filter(
        attendance__lesson__course=course,
        enrollment__course=course  # <-- вот это важно!
    ).distinct()

    # Фильтры
    lesson_id = request.GET.get('lesson_id')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    student_name = request.GET.get('student_name', '').strip().lower()

    if lesson_id:
        lessons = lessons.filter(id=lesson_id)

    if from_date:
        lessons = lessons.filter(date__gte=from_date)

    if to_date:
        lessons = lessons.filter(date__lte=to_date)

    if student_name:
        students = students.filter(
            Q(last_name__icontains=student_name) |
            Q(first_name__icontains=student_name)
        )

    attendance_data = {}
    attendance_percentages = {}

    for student in students:
        attendance_data[student.id] = {}
        present_count = 0
        relevant_lessons = 0

        for lesson in lessons:
            try:
                att = Attendance.objects.get(student=student, lesson=lesson)
                value = att.present
                attendance_data[student.id][lesson.id] = value

                if value is not None:
                    relevant_lessons += 1
                    if value:
                        present_count += 1

            except Attendance.DoesNotExist:
                attendance_data[student.id][lesson.id] = None

        percentage = round((present_count / relevant_lessons) * 100) if relevant_lessons else 0
        attendance_percentages[student.id] = percentage

    return render(request, 'view_attendance.html', {
        'course': course,
        'lessons': lessons,
        'students': students,
        'attendance_data': attendance_data,
        'attendance_percentages': attendance_percentages
    })

@login_required
@login_required
def add_lesson(request):
    teacher = Teacher.objects.get(user=request.user)
    courses = Course.objects.filter(teacher=teacher)

    if request.method == 'POST':
        title = request.POST.get('title')
        date = request.POST.get('date')
        time = request.POST.get('time')
        course_id = request.POST.get('course')

        if title and date and time and course_id:
            course = Course.objects.get(id=course_id)
            Lesson.objects.create(
                course=course,
                teacher=teacher,
                title=title,
                date=date,
                time=time,
                duration_minutes=90  # можно сделать поле для этого
            )
            return redirect('dashboard')

    return render(request, 'add_lesson.html', {'courses': courses})

@login_required
def edit_lesson(request, lesson_id):
    teacher = Teacher.objects.get(user=request.user)
    lesson = get_object_or_404(Lesson, id=lesson_id, teacher=teacher)
    courses = Course.objects.filter(teacher=teacher)

    if request.method == 'POST':
        lesson.title = request.POST.get('title')
        lesson.date = request.POST.get('date')
        lesson.time = request.POST.get('time')
        course_id = request.POST.get('course')
        lesson.course = Course.objects.get(id=course_id)
        lesson.save()
        return redirect('dashboard')

    return render(request, 'edit_lesson.html', {
        'lesson': lesson,
        'courses': courses
    })


@login_required
def delete_lesson(request, lesson_id):
    teacher = Teacher.objects.get(user=request.user)
    lesson = get_object_or_404(Lesson, id=lesson_id, teacher=teacher)
    lesson.delete()
    return redirect('dashboard')