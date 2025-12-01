from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('grades/report/', views.grades_report, name='grades_report'),
    path('schedule/report/', views.schedule_report, name='schedule_report'),
    path('courses/report/', views.courses_report, name='courses_report'),
    path('students/add/', views.add_student, name='add_student'),
    path('', views.index, name='index'),
    path('courses/', views.public_courses, name='public_courses'),
    path('schedule/', views.public_schedule, name='public_schedule'),
    path('teacher/course/<int:course_id>/grades/', views.assign_grade, name='assign_grade'),
    path('teacher/course/<int:course_id>/students/', views.course_students, name='course_students'),
    path('student/courses/', views.available_courses, name='available_courses'),
    path('student/enroll/<int:course_id>/', views.enroll_course, name='enroll_course'),
    path('teacher/requests/', views.pending_requests, name='pending_requests'),
    path('teacher/requests/<int:enrollment_id>/<str:action>/', views.handle_enrollment, name='handle_enrollment'),
    path('courses/<int:course_id>/grades/', views.view_grades, name='view_grades'),
    path('course/<int:course_id>/student/<int:student_id>/remove/', views.remove_student_from_course, name='remove_student'),
    path('attendance/<int:lesson_id>/', views.mark_attendance, name='mark_attendance'),
    path('course/<int:course_id>/attendance/', views.view_attendance, name='view_attendance'),
    path('lessons/add/', views.add_lesson, name='add_lesson'),
    path('lessons/edit/<int:lesson_id>/', views.edit_lesson, name='edit_lesson'),
    path('lessons/delete/<int:lesson_id>/', views.delete_lesson, name='delete_lesson'),
    path('reports/', views.reports_home, name='reports_home'),
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])