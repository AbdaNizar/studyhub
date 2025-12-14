from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, FileResponse, JsonResponse
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta

from .models import (
    ClassRoom, CourseMaterial, Assignment, AssignmentSubmission,
    Quiz, QuizQuestion, QuizChoice, QuizAttempt, QuizAnswer,
    CalendarEvent, Notification, Badge, UserBadge
)
from .forms import (
    CourseMaterialForm, AssignmentForm, AssignmentSubmissionForm, 
    QuizForm, EventForm, QuizQuestionForm, QuizChoiceForm
)
from accounts.models import User


@login_required
def my_class(request):
    """Vue 'Ma classe' pour étudiant ou enseignant"""
    user = request.user

    if user.is_teacher():
        # Enseignant: liste de ses classes
        classes = ClassRoom.objects.filter(teacher=user).prefetch_related('members')
        return render(request, "courses/my_class_teacher.html", {"classes": classes})

    # Étudiant
    if not user.assigned_class:
        return render(request, "courses/my_class_wait.html")

    classroom = user.assigned_class
    materials = CourseMaterial.objects.filter(course_class=classroom).order_by("-uploaded_at")
    assignments = Assignment.objects.filter(
        course_class=classroom,
        status='published'
    ).order_by('due_date')
    
    return render(request, "courses/my_class_student.html", {
        "classroom": classroom,
        "materials": materials,
        "assignments": assignments,
    })


@login_required
def class_detail(request, class_id):
    """Détails d'une classe"""
    classroom = get_object_or_404(ClassRoom, id=class_id)
    
    # Vérifier les permissions
    if request.user.is_teacher():
        if classroom.teacher != request.user:
            messages.error(request, "Vous n'avez pas accès à cette classe.")
            return redirect('dashboard')
    elif request.user.is_student():
        if classroom != request.user.assigned_class:
            messages.error(request, "Vous n'avez pas accès à cette classe.")
            return redirect('dashboard')
    
    materials = CourseMaterial.objects.filter(course_class=classroom).order_by('-uploaded_at')
    assignments = Assignment.objects.filter(course_class=classroom).order_by('-created_at')
    students = User.objects.filter(assigned_class=classroom, role='student')
    
    context = {
        'classroom': classroom,
        'materials': materials,
        'assignments': assignments,
        'students': students,
    }
    
    return render(request, "courses/class_detail.html", context)


@login_required
def upload_material(request):
    """Upload un support de cours (enseignant uniquement)"""
    if not request.user.is_teacher():
        messages.error(request, "Seuls les enseignants peuvent uploader des supports.")
        return redirect("dashboard")

    form = CourseMaterialForm(request.POST or None, request.FILES or None)
    
    if request.method == "POST" and form.is_valid():
        material = form.save(commit=False)
        
        # Si l'enseignant n'a qu'une classe, l'assigner automatiquement
        teacher_classes = ClassRoom.objects.filter(teacher=request.user)
        if teacher_classes.count() == 1:
            material.course_class = teacher_classes.first()
        
        material.save()
        
        # Créer une notification pour tous les étudiants de la classe
        students = User.objects.filter(
            assigned_class=material.course_class,
            role='student'
        )
        
        for student in students:
            Notification.objects.create(
                user=student,
                notification_type='material',
                title='Nouveau support de cours',
                message=f'Un nouveau support "{material.title}" a été ajouté',
                link=f'/courses/material/{material.id}/'
            )
        
        messages.success(request, f"Support '{material.title}' uploadé avec succès !")
        return redirect("dashboard")
    
    return render(request, "courses/upload_material.html", {"form": form})


@login_required
def download_material(request, material_id):
    """Télécharger un support"""
    material = get_object_or_404(CourseMaterial, id=material_id)
    
    # Vérifier les permissions
    if request.user.is_student() and material.course_class != request.user.assigned_class:
        messages.error(request, "Vous n'avez pas accès à ce support.")
        return redirect('dashboard')
    
    # Incrémenter le compteur de vues
    material.views_count += 1
    material.save(update_fields=['views_count'])
    
    # Retourner le fichier
    return FileResponse(material.pdf.open('rb'), as_attachment=True, filename=material.pdf.name)


# ========== ASSIGNMENTS (DEVOIRS) ==========

@login_required
def create_assignment(request):
    """Créer un devoir (enseignant uniquement)"""
    if not request.user.is_teacher():
        messages.error(request, "Seuls les enseignants peuvent créer des devoirs.")
        return redirect("dashboard")
    
    form = AssignmentForm(request.POST or None, request.FILES or None, teacher=request.user)
    
    if request.method == "POST" and form.is_valid():
        assignment = form.save(commit=False)
        assignment.save()
        
        # Créer des notifications pour les étudiants
        students = User.objects.filter(
            assigned_class=assignment.course_class,
            role='student'
        )
        
        for student in students:
            Notification.objects.create(
                user=student,
                notification_type='assignment',
                title='Nouveau devoir',
                message=f'Un nouveau devoir "{assignment.title}" a été créé. Date limite: {assignment.due_date.strftime("%d/%m/%Y")}',
                link=f'/courses/assignment/{assignment.id}/'
            )
        
        messages.success(request, "Devoir créé avec succès !")
        return redirect("teacher_assignments")
    
    return render(request, "courses/create_assignment.html", {"form": form})


@login_required
def teacher_assignments(request):
    """Liste des devoirs de l'enseignant"""
    if not request.user.is_teacher():
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    assignments = Assignment.objects.filter(
        course_class__teacher=request.user
    ).annotate(
        submissions_count=Count('submissions')
    ).order_by('-created_at')
    
    return render(request, "courses/teacher_assignments.html", {
        "assignments": assignments
    })

@login_required
def assignment_detail(request, assignment_id):
    """Détails d'un devoir"""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # Vérifier les permissions
    if request.user.is_teacher():
        if assignment.course_class.teacher != request.user:
            messages.error(request, "Vous n'avez pas accès à ce devoir.")
            return redirect('dashboard')
        
        # Pour l'enseignant: liste des soumissions
        submissions = assignment.submissions.select_related('student').order_by('-submitted_at')
        
        return render(request, "courses/assignment_detail_teacher.html", {
            "assignment": assignment,
            "submissions": submissions
        })
    
    elif request.user.is_student():
        if assignment.course_class != request.user.assigned_class:
            messages.error(request, "Vous n'avez pas accès à ce devoir.")
            return redirect('dashboard')
        
        # Pour l'étudiant: sa soumission si elle existe
        submission = AssignmentSubmission.objects.filter(
            assignment=assignment,
            student=request.user
        ).first()
        
        return render(request, "courses/assignment_detail_student.html", {
            "assignment": assignment,
            "submission": submission
        })
    
    return redirect('dashboard')
@login_required
def student_assignments(request):
    """Liste des devoirs de l'étudiant"""
    if not request.user.is_student() or not request.user.assigned_class:
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    classroom = request.user.assigned_class
    assignments = Assignment.objects.filter(
        course_class=classroom,
        status='published'
    ).order_by('due_date')
    
    # Marquer les devoirs déjà soumis
    submitted_ids = AssignmentSubmission.objects.filter(
        student=request.user
    ).values_list('assignment_id', flat=True)
    
    for assignment in assignments:
        assignment.user_submitted = assignment.id in submitted_ids
        if assignment.user_submitted:
            submission = AssignmentSubmission.objects.get(
                assignment=assignment,
                student=request.user
            )
            assignment.user_submission = submission
    
    return render(request, "courses/student_assignments.html", {
        "assignments": assignments
    })


@login_required
def submit_assignment(request, assignment_id):
    """Soumettre un devoir (étudiant)"""
    if not request.user.is_student():
        messages.error(request, "Seuls les étudiants peuvent soumettre des devoirs.")
        return redirect("dashboard")
    
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # Vérifier si déjà soumis
    existing_submission = AssignmentSubmission.objects.filter(
        assignment=assignment,
        student=request.user
    ).first()
    
    if existing_submission:
        messages.warning(request, "Vous avez déjà soumis ce devoir.")
        return redirect("student_assignments")
    
    form = AssignmentSubmissionForm(request.POST or None, request.FILES or None)
    
    if request.method == "POST" and form.is_valid():
        submission = form.save(commit=False)
        submission.assignment = assignment
        submission.student = request.user
        submission.save()
        
        # Créer une notification pour l'enseignant
        Notification.objects.create(
            user=assignment.course_class.teacher,
            notification_type='assignment',
            title='Nouvelle soumission',
            message=f'{request.user.get_full_name() or request.user.username} a soumis le devoir "{assignment.title}"',
            link=f'/courses/submission/{submission.id}/grade/'
        )
        
        # Vérifier les badges
        check_and_award_badges(request.user)
        
        messages.success(request, "Devoir soumis avec succès !")
        return redirect("student_assignments")
    
    return render(request, "courses/submit_assignment.html", {
        "assignment": assignment,
        "form": form
    })


@login_required
def grade_submission(request, submission_id):
    """Noter une soumission (enseignant)"""
    if not request.user.is_teacher():
        messages.error(request, "Seuls les enseignants peuvent noter des devoirs.")
        return redirect("dashboard")
    
    submission = get_object_or_404(AssignmentSubmission, id=submission_id)
    
    if submission.assignment.course_class.teacher != request.user:
        messages.error(request, "Vous ne pouvez pas noter cette soumission.")
        return redirect("dashboard")
    
    if request.method == "POST":
        score = request.POST.get('score')
        feedback = request.POST.get('feedback', '')
        
        try:
            score = int(score)
            if score < 0 or score > submission.assignment.max_score:
                raise ValueError
            
            submission.score = score
            submission.feedback = feedback
            submission.graded_at = timezone.now()
            submission.save()
            
            # Notification pour l'étudiant
            Notification.objects.create(
                user=submission.student,
                notification_type='grade',
                title='Devoir noté',
                message=f'Votre devoir "{submission.assignment.title}" a été noté: {score}/{submission.assignment.max_score}',
                link=f'/courses/assignment/{submission.assignment.id}/'
            )
            
            # Vérifier les badges
            check_and_award_badges(submission.student)
            
            messages.success(request, "Note attribuée avec succès !")
            return redirect("teacher_assignments")
            
        except ValueError:
            messages.error(request, "Note invalide.")
    
    return render(request, "courses/grade_submission.html", {
        "submission": submission
    })


# ========== QUIZ ==========

@login_required
def create_quiz(request):
    """Créer un quiz (enseignant)"""
    if not request.user.is_teacher():
        messages.error(request, "Seuls les enseignants peuvent créer des quiz.")
        return redirect("dashboard")
    
    form = QuizForm(request.POST or None, teacher=request.user)
    
    if request.method == "POST" and form.is_valid():
        quiz = form.save()
        
        messages.success(request, "Quiz créé avec succès ! Ajoutez maintenant des questions.")
        return redirect("manage_quiz_questions", quiz_id=quiz.id)
    
    return render(request, "courses/create_quiz.html", {"form": form})


@login_required
def manage_quiz_questions(request, quiz_id):
    """Gérer les questions d'un quiz (enseignant)"""
    if not request.user.is_teacher():
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # Vérifier que c'est bien le propriétaire du quiz
    if quiz.course_class.teacher != request.user:
        messages.error(request, "Vous n'avez pas accès à ce quiz.")
        return redirect("dashboard")
    
    questions = quiz.questions.prefetch_related('choices').order_by('order')
    
    return render(request, "courses/manage_quiz_questions.html", {
        "quiz": quiz,
        "questions": questions
    })


@login_required
def add_quiz_question(request, quiz_id):
    """Ajouter une question au quiz"""
    if not request.user.is_teacher():
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    if quiz.course_class.teacher != request.user:
        messages.error(request, "Vous n'avez pas accès à ce quiz.")
        return redirect("dashboard")
    
    if request.method == "POST":
        question_form = QuizQuestionForm(request.POST)
        
        if question_form.is_valid():
            question = question_form.save(commit=False)
            question.quiz = quiz
            question.save()
            
            # Créer les choix
            for i in range(1, 5):  # 4 choix par question
                choice_text = request.POST.get(f'choice_{i}')
                is_correct = request.POST.get(f'correct_{i}') == 'on'
                
                if choice_text:
                    QuizChoice.objects.create(
                        question=question,
                        choice_text=choice_text,
                        is_correct=is_correct
                    )
            
            messages.success(request, "Question ajoutée avec succès !")
            return redirect("manage_quiz_questions", quiz_id=quiz.id)
    else:
        question_form = QuizQuestionForm()
    
    return render(request, "courses/add_quiz_question.html", {
        "quiz": quiz,
        "form": question_form
    })


@login_required
def delete_quiz_question(request, question_id):
    """Supprimer une question"""
    if not request.user.is_teacher():
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    question = get_object_or_404(QuizQuestion, id=question_id)
    quiz = question.quiz
    
    if quiz.course_class.teacher != request.user:
        messages.error(request, "Vous n'avez pas accès à ce quiz.")
        return redirect("dashboard")
    
    question.delete()
    messages.success(request, "Question supprimée avec succès !")
    return redirect("manage_quiz_questions", quiz_id=quiz.id)


@login_required
def student_quizzes(request):
    """Liste des quiz pour l'étudiant"""
    if not request.user.is_student() or not request.user.assigned_class:
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    quizzes = Quiz.objects.filter(
        course_class=request.user.assigned_class,
        is_active=True
    ).annotate(
        attempts_count=Count('attempts', filter=Q(attempts__student=request.user))
    ).order_by('-created_at')
    
    return render(request, "courses/student_quizzes.html", {
        "quizzes": quizzes
    })


@login_required
def take_quiz(request, quiz_id):
    """Passer un quiz"""
    if not request.user.is_student():
        messages.error(request, "Seuls les étudiants peuvent passer les quiz.")
        return redirect("dashboard")
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.prefetch_related('choices').all()
    
    if not questions.exists():
        messages.warning(request, "Ce quiz ne contient pas encore de questions.")
        return redirect("student_quizzes")
    
    if request.method == "POST":
        # Créer une tentative
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            student=request.user
        )
        
        correct_count = 0
        total_points = 0
        
        # Traiter les réponses
        for question in questions:
            choice_id = request.POST.get(f'question_{question.id}')
            if choice_id:
                choice = QuizChoice.objects.get(id=choice_id)
                is_correct = choice.is_correct
                
                QuizAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_choice=choice,
                    is_correct=is_correct
                )
                
                if is_correct:
                    correct_count += 1
                    total_points += question.points
        
        # Calculer le score en pourcentage
        max_points = sum(q.points for q in questions)
        score = (total_points / max_points * 100) if max_points > 0 else 0
        
        attempt.score = score
        attempt.completed_at = timezone.now()
        attempt.save()
        
        # Vérifier les badges
        check_and_award_badges(request.user)
        
        messages.success(request, f"Quiz terminé ! Votre score : {score:.1f}%")
        return redirect("quiz_result", attempt_id=attempt.id)
    
    return render(request, "courses/take_quiz.html", {
        "quiz": quiz,
        "questions": questions
    })


@login_required
def quiz_result(request, attempt_id):
    """Voir le résultat d'un quiz"""
    attempt = get_object_or_404(QuizAttempt, id=attempt_id)
    
    # Vérifier les permissions
    if request.user.is_student() and attempt.student != request.user:
        messages.error(request, "Vous n'avez pas accès à ce résultat.")
        return redirect("dashboard")
    
    answers = attempt.answers.select_related('question', 'selected_choice').all()
    
    return render(request, "courses/quiz_result.html", {
        "attempt": attempt,
        "answers": answers
    })


# ========== CALENDAR & EVENTS ==========

@login_required
def calendar_view(request):
    """Vue du calendrier"""
    if request.user.is_teacher():
        events = CalendarEvent.objects.filter(
            course_class__teacher=request.user
        ).order_by('event_date')
    elif request.user.assigned_class:
        events = CalendarEvent.objects.filter(
            course_class=request.user.assigned_class
        ).order_by('event_date')
    else:
        events = []
    
    return render(request, "courses/calendar.html", {
        "events": events
    })


@login_required
def create_event(request):
    """Créer un événement (enseignant)"""
    if not request.user.is_teacher():
        messages.error(request, "Seuls les enseignants peuvent créer des événements.")
        return redirect("dashboard")
    
    form = EventForm(request.POST or None, teacher=request.user)
    
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.created_by = request.user
        event.save()
        
        messages.success(request, "Événement créé avec succès !")
        return redirect("calendar")
    
    return render(request, "courses/create_event.html", {"form": form})


# ========== ANALYTICS ==========

@login_required
def class_analytics(request):
    """Statistiques de la classe (enseignant)"""
    if not request.user.is_teacher():
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    classes = ClassRoom.objects.filter(teacher=request.user)
    
    # Stats globales
    total_students = User.objects.filter(
        assigned_class__in=classes,
        role='student'
    ).count()
    
    total_assignments = Assignment.objects.filter(
        course_class__in=classes
    ).count()
    
    avg_score = AssignmentSubmission.objects.filter(
        assignment__course_class__in=classes,
        score__isnull=False
    ).aggregate(Avg('score'))['score__avg'] or 0
    
    # Soumissions par classe
    class_stats = []
    for classroom in classes:
        students_count = User.objects.filter(
            assigned_class=classroom,
            role='student'
        ).count()
        
        assignments_count = Assignment.objects.filter(
            course_class=classroom
        ).count()
        
        submissions_count = AssignmentSubmission.objects.filter(
            assignment__course_class=classroom
        ).count()
        
        class_stats.append({
            'classroom': classroom,
            'students_count': students_count,
            'assignments_count': assignments_count,
            'submissions_count': submissions_count
        })
    
    return render(request, "courses/class_analytics.html", {
        "total_students": total_students,
        "total_assignments": total_assignments,
        "avg_score": avg_score,
        "class_stats": class_stats
    })


# ========== HELPER FUNCTIONS ==========

def check_and_award_badges(user):
    """Vérifier et attribuer des badges à l'utilisateur"""
    if not user.is_student():
        return
    
    # Badge: 5 devoirs complétés
    submissions_count = AssignmentSubmission.objects.filter(
        student=user,
        score__isnull=False
    ).count()
    
    if submissions_count >= 5:
        badge, created = Badge.objects.get_or_create(
            name="Travailleur acharné",
            defaults={
                'description': "Complété 5 devoirs",
                'icon': "bi-trophy-fill",
                'requirement': 5,
                'badge_type': 'assignments'
            }
        )
        UserBadge.objects.get_or_create(user=user, badge=badge)
    
    # Badge: 3 quiz réussis (score >= 70%)
    successful_quizzes = QuizAttempt.objects.filter(
        student=user,
        score__gte=70,
        completed_at__isnull=False
    ).count()
    
    if successful_quizzes >= 3:
        badge, created = Badge.objects.get_or_create(
            name="Expert des quiz",
            defaults={
                'description': "Réussi 3 quiz avec 70%+",
                'icon': "bi-patch-check-fill",
                'requirement': 3,
                'badge_type': 'quizzes'
            }
        )
        UserBadge.objects.get_or_create(user=user, badge=badge)
