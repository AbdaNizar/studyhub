from django.urls import path
from . import views

urlpatterns = [
    # Classe
    path('my-class/', views.my_class, name='my_class'),
    path('class/<int:class_id>/', views.class_detail, name='class_detail'),
    
    # Supports de cours
    path('upload-material/', views.upload_material, name='upload_material'),
    path('material/<int:material_id>/download/', views.download_material, name='download_material'),
    
    # Devoirs - Enseignant
    path('assignments/teacher/', views.teacher_assignments, name='teacher_assignments'),
    path('assignments/create/', views.create_assignment, name='create_assignment'),
    path('assignment/<int:assignment_id>/', views.assignment_detail, name='assignment_detail'),
    path('submission/<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),
    
    # Devoirs - Étudiant
    path('assignments/student/', views.student_assignments, name='student_assignments'),
    path('assignment/<int:assignment_id>/submit/', views.submit_assignment, name='submit_assignment'),
    
    # Quiz
    path('quiz/create/', views.create_quiz, name='create_quiz'),
    path('quiz/<int:quiz_id>/questions/', views.manage_quiz_questions, name='manage_quiz_questions'),
    path('quiz/<int:quiz_id>/question/add/', views.add_quiz_question, name='add_quiz_question'),
    path('question/<int:question_id>/delete/', views.delete_quiz_question, name='delete_quiz_question'),
    path('quizzes/student/', views.student_quizzes, name='student_quizzes'),
    path('quiz/<int:quiz_id>/take/', views.take_quiz, name='take_quiz'),
    path('quiz/result/<int:attempt_id>/', views.quiz_result, name='quiz_result'),
    
    # Calendrier
    path('calendar/', views.calendar_view, name='calendar'),
    path('event/create/', views.create_event, name='create_event'),
    
    # Analytics
    path('analytics/', views.class_analytics, name='class_analytics'),
]
