from django import forms
from .models import Student, Lesson
from django.contrib.auth.models import User

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['last_name', 'first_name', 'middle_name', 'birth_date', 'email', 'phone', 'address', 'direction']
        widgets = {
            'birth_date': forms.DateInput(attrs={'type': 'date'}),
        }

class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ['course', 'title', 'date', 'time', 'duration_minutes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
        }