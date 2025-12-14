from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q, Avg
from django.utils import timezone

from .forms import RegisterForm, LoginForm, ProfileUpdateForm
from .models import User
from courses.models import (
    CourseMaterial, ClassRoom, Assignment, AssignmentSubmission,
    Quiz, QuizAttempt, Notification, CalendarEvent, UserBadge
)

def register_view(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Compte créé ✅. Attends l'activation de l'admin (email).")
        return redirect("login")
    return render(request, "accounts/register.html", {"form": form})

def login_view(request):
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        # Update last active
        user.last_active = timezone.now()
        user.save(update_fields=['last_active'])
        return redirect("dashboard")
    return render(request, "accounts/login.html", {"form": form})

def logout_view(request):
    logout(request)
    messages.info(request, "Vous avez été déconnecté avec succès.")
    return redirect("login")

@login_required
def dashboard(request):
    user: User = request.user

    if user.is_teacher():
        # Enseignant - Dashboard complet
        my_classes = ClassRoom.objects.filter(teacher=user).prefetch_related('members')
        
        # Statistiques
        total_students = User.objects.filter(
            assigned_class__teacher=user,
            role='student'
        ).count()
        
        total_assignments = Assignment.objects.filter(
            course_class__teacher=user
        ).count()
        
        pending_grading = AssignmentSubmission.objects.filter(
            assignment__course_class__teacher=user,
            score__isnull=True
        ).count()
        
        total_materials = CourseMaterial.objects.filter(
            course_class__teacher=user
        ).count()
        
        # Soumissions récentes
        recent_submissions = AssignmentSubmission.objects.filter(
            assignment__course_class__teacher=user
        ).select_related('student', 'assignment').order_by('-submitted_at')[:10]
        
        # Événements à venir
        upcoming_events = CalendarEvent.objects.filter(
            course_class__teacher=user,
            event_date__gte=timezone.now()
        ).order_by('event_date')[:5]
        
        # Compte des devoirs complétés
        completed_assignments_count = AssignmentSubmission.objects.filter(
            assignment__course_class__teacher=user,
            score__isnull=False
        ).count()
        
        return render(request, "accounts/dashboard_teacher.html", {
            "my_classes": my_classes,
            "total_students": total_students,
            "total_assignments": total_assignments,
            "pending_grading": pending_grading,
            "total_materials": total_materials,
            "recent_submissions": recent_submissions,
            "upcoming_events": upcoming_events,
            "completed_assignments_count": completed_assignments_count,
        })

    # Étudiant
    if not user.assigned_class:
        # Admin doit l'affecter à une classe
        return render(request, "accounts/dashboard_student_wait.html")

    classroom = user.assigned_class
    
    # Supports de cours
    materials = CourseMaterial.objects.filter(
        course_class=classroom
    ).order_by("-uploaded_at")
    
    # Devoirs
    assignments = Assignment.objects.filter(
        course_class=classroom,
        status='published'
    ).order_by('due_date')
    
    # Devoirs en attente (non soumis)
    submitted_assignment_ids = AssignmentSubmission.objects.filter(
        student=user
    ).values_list('assignment_id', flat=True)
    
    pending_assignments = assignments.exclude(id__in=submitted_assignment_ids)
    
    # Devoirs complétés
    completed_assignments = AssignmentSubmission.objects.filter(
        student=user
    ).count()
    
    # Quiz récents
    recent_quizzes = Quiz.objects.filter(
        course_class=classroom,
        is_active=True
    ).order_by('-created_at')[:5]
    
    # Événements à venir
    events = CalendarEvent.objects.filter(
        course_class=classroom,
        event_date__gte=timezone.now()
    ).order_by('event_date')[:5]
    
    # Badges de l'utilisateur
    user_badges = UserBadge.objects.filter(
        user=user
    ).select_related('badge')[:6]
    
    # Notifications non lues
    unread_notifications = Notification.objects.filter(
        user=user,
        is_read=False
    ).count()
    
    return render(request, "accounts/dashboard_student.html", {
        "classroom": classroom,
        "materials": materials,
        "assignments": pending_assignments,
        "completed_assignments": completed_assignments,
        "pending_assignments": pending_assignments.count(),
        "recent_quizzes": recent_quizzes,
        "events": events,
        "user_badges": user_badges,
        "unread_notifications": unread_notifications,
    })

@login_required
def profile_view(request):
    """Vue du profil utilisateur"""
    user = request.user
    
    if user.is_student():
        # Statistiques étudiant
        total_submissions = AssignmentSubmission.objects.filter(student=user).count()
        graded_submissions = AssignmentSubmission.objects.filter(
            student=user, 
            score__isnull=False
        )
        
        average_score = graded_submissions.aggregate(
            Avg('score')
        )['score__avg'] or 0
        
        quiz_attempts = QuizAttempt.objects.filter(
            student=user,
            completed_at__isnull=False
        ).count()
        
        context = {
            'total_submissions': total_submissions,
            'average_score': average_score,
            'quiz_attempts': quiz_attempts,
        }
    else:
        # Statistiques enseignant
        total_classes = ClassRoom.objects.filter(teacher=user).count()
        total_students = User.objects.filter(
            assigned_class__teacher=user
        ).count()
        total_materials = CourseMaterial.objects.filter(
            course_class__teacher=user
        ).count()
        
        context = {
            'total_classes': total_classes,
            'total_students': total_students,
            'total_materials': total_materials,
        }
    
    return render(request, "accounts/profile.html", context)

@login_required
def edit_profile(request):
    """Éditer le profil utilisateur"""
    user = request.user
    
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour avec succès !")
            return redirect('profile')
    else:
        form = ProfileUpdateForm(instance=user)
    
    return render(request, "accounts/edit_profile.html", {
        "form": form
    })

@login_required
def notifications_view(request):
    """Vue des notifications"""
    notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')[:50]
    
    # Marquer comme lues
    if request.method == 'POST':
        notification_id = request.POST.get('notification_id')
        if notification_id:
            Notification.objects.filter(
                id=notification_id,
                user=request.user
            ).update(is_read=True)
            return redirect('notifications')
    
    return render(request, "accounts/notifications.html", {
        "notifications": notifications
    })
