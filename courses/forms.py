from django import forms
from .models import (
    CourseMaterial, Assignment, AssignmentSubmission,
    Quiz, QuizQuestion, QuizChoice, CalendarEvent, ClassRoom
)


class CourseMaterialForm(forms.ModelForm):
    class Meta:
        model = CourseMaterial
        fields = ['course_class', 'title', 'description', 'pdf']
        widgets = {
            'course_class': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre du support'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description (optionnel)'
            }),
            'pdf': forms.FileInput(attrs={'class': 'form-control'}),
        }


class AssignmentForm(forms.ModelForm):
    due_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='Date limite'
    )

    class Meta:
        model = Assignment
        fields = ['course_class', 'title', 'description', 'attachment', 'max_score', 'due_date', 'status']
        widgets = {
            'course_class': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre du devoir'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Instructions et consignes'
            }),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
            'max_score': forms.NumberInput(attrs={
                'class': 'form-control',
                'value': 100
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        teacher = kwargs.pop('teacher', None)
        super().__init__(*args, **kwargs)
        if teacher:
            self.fields['course_class'].queryset = ClassRoom.objects.filter(teacher=teacher)


class AssignmentSubmissionForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ['file', 'text_response']
        widgets = {
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'text_response': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Réponse écrite (optionnel)'
            }),
        }


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['course_class', 'title', 'description', 'time_limit', 'passing_score', 'is_active']
        widgets = {
            'course_class': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre du quiz'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description du quiz'
            }),
            'time_limit': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Temps en minutes (optionnel)'
            }),
            'passing_score': forms.NumberInput(attrs={
                'class': 'form-control',
                'value': 70
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        teacher = kwargs.pop('teacher', None)
        super().__init__(*args, **kwargs)
        if teacher:
            self.fields['course_class'].queryset = ClassRoom.objects.filter(teacher=teacher)


class QuizQuestionForm(forms.ModelForm):
    class Meta:
        model = QuizQuestion
        fields = ['question_text', 'question_type', 'points', 'order']
        widgets = {
            'question_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Question'
            }),
            'question_type': forms.Select(attrs={'class': 'form-select'}),
            'points': forms.NumberInput(attrs={
                'class': 'form-control',
                'value': 1
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'value': 0
            }),
        }


class QuizChoiceForm(forms.ModelForm):
    class Meta:
        model = QuizChoice
        fields = ['choice_text', 'is_correct']
        widgets = {
            'choice_text': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choix'
            }),
            'is_correct': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class EventForm(forms.ModelForm):
    event_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='Date de début'
    )
    end_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='Date de fin (optionnel)'
    )

    class Meta:
        model = CalendarEvent
        fields = ['course_class', 'title', 'description', 'event_type', 'event_date', 'end_date']
        widgets = {
            'course_class': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de l\'événement'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description'
            }),
            'event_type': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        teacher = kwargs.pop('teacher', None)
        super().__init__(*args, **kwargs)
        if teacher:
            self.fields['course_class'].queryset = ClassRoom.objects.filter(teacher=teacher)


class ClassRoomForm(forms.ModelForm):
    class Meta:
        model = ClassRoom
        fields = ['name', 'description', 'color']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de la classe'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description de la classe'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            }),
        }
