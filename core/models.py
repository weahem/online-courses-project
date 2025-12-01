from django.db import models
from django.contrib.auth.models import User

class Direction(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название направления")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Направление"
        verbose_name_plural = "Направления"


class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    last_name = models.CharField(max_length=50, verbose_name="Фамилия")
    first_name = models.CharField(max_length=50, verbose_name="Имя")
    middle_name = models.CharField(max_length=50, blank=True, null=True, verbose_name="Отчество")
    email = models.EmailField(unique=True, verbose_name="Электронная почта")
    phone = models.CharField(max_length=20, verbose_name="Телефон")
    direction = models.ForeignKey(Direction, on_delete=models.SET_NULL, null=True, verbose_name="Направление")
    qualification = models.CharField(max_length=100, blank=True, verbose_name="Квалификация")


    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.qualification})"

    class Meta:
        verbose_name = "Преподаватель"
        verbose_name_plural = "Преподаватели"


class Course(models.Model):
    title = models.CharField(max_length=100, verbose_name="Название курса")
    description = models.TextField(blank=True, verbose_name="Описание")
    direction = models.ForeignKey(Direction, on_delete=models.SET_NULL, null=True, verbose_name="Направление")
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, verbose_name="Преподаватель")
    duration_hours = models.IntegerField(verbose_name="Длительность (часы)")

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Курс"
        verbose_name_plural = "Курсы"


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    last_name = models.CharField(max_length=50, verbose_name="Фамилия")
    first_name = models.CharField(max_length=50, verbose_name="Имя")
    middle_name = models.CharField(max_length=50, blank=True, null=True, verbose_name="Отчество")
    birth_date = models.DateField(verbose_name="Дата рождения")
    email = models.EmailField(unique=True, verbose_name="Электронная почта")
    phone = models.CharField(max_length=20, verbose_name="Телефон")
    address = models.TextField(blank=True, verbose_name="Адрес")
    direction = models.ForeignKey(Direction, on_delete=models.SET_NULL, null=True, verbose_name="Направление")

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    class Meta:
        verbose_name = "Студент"
        verbose_name_plural = "Студенты"


class Lesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name="Курс")
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, verbose_name="Преподаватель")
    title = models.CharField(max_length=100, verbose_name="Тема занятия")
    date = models.DateField(verbose_name="Дата")
    time = models.TimeField(verbose_name="Время")
    duration_minutes = models.IntegerField(verbose_name="Продолжительность (мин)")

    def __str__(self):
        return f"{self.title} ({self.date})"

    class Meta:
        verbose_name = "Занятие"
        verbose_name_plural = "Занятия"


class Enrollment(models.Model):
    STATUS_CHOICES = [
        ('ожидание', 'Ожидание'),
        ('подтверждена', 'Подтверждена'),
        ('отклонена', 'Отклонена'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    enrollment_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ожидание')

    class Meta:
        unique_together = ('student', 'course')
        verbose_name = "Запись на курс"
        verbose_name_plural = "Записи на курсы"

    def __str__(self):
        return f"{self.student} → {self.course}"


class Grade(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, verbose_name="Студент")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name="Курс")
    grade = models.IntegerField(verbose_name="Оценка")

    class Meta:
        unique_together = ('student', 'course')
        verbose_name = "Оценка"
        verbose_name_plural = "Успеваемость"

    def __str__(self):
        return f"{self.student} — {self.grade} ({self.course})"

class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    present = models.BooleanField(default=False)  
    comment = models.TextField(blank=True, null=True)  

    class Meta:
        unique_together = ('student', 'lesson')
        verbose_name = "Посещаемость"
        verbose_name_plural = "Посещаемость"

    def __str__(self):
        return f"{self.student} — {self.lesson} — {'Присутствовал' if self.present else 'Отсутствовал'}"
