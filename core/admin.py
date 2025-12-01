from django.contrib import admin
from .models import Direction, Teacher, Course, Student, Lesson, Enrollment, Grade, Attendance

admin.site.register(Direction)
admin.site.register(Teacher)
admin.site.register(Course)
admin.site.register(Student)
admin.site.register(Lesson)
admin.site.register(Enrollment)
admin.site.register(Grade)

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'lesson', 'present', 'comment')
    list_filter = ('present', 'lesson__course')
    search_fields = ('student__last_name', 'student__first_name')

admin.site.site_header = "Онлайн-Курсы — Администрирование"
admin.site.site_title = "Панель администратора"
admin.site.index_title = "Добро пожаловать в админку"
