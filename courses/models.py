from django.db import models
from django.conf import settings
from django.utils import timezone

class ClassRoom(models.Model):
    name = models.CharField(max_length=120, unique=True)
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name="teaching_classes"
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    color = models.CharField(max_length=7, default='#3B82F6')  # Couleur pour l'UI
    
    def __str__(self):
        return self.name
    
    def get_students_count(self):
        return self.members.filter(role='student').count()
    
    class Meta:
        ordering = ['-created_at']


class CourseMaterial(models.Model):
    course_class = models.ForeignKey(
        ClassRoom, 
        on_delete=models.CASCADE, 
        related_name="materials"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    pdf = models.FileField(upload_to="course_pdfs/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    views_count = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.course_class.name} - {self.title}"
    
    class Meta:
        ordering = ['-uploaded_at']


class Assignment(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Brouillon'),
        ('published', 'Publié'),
        ('archived', 'Archivé'),
    ]
    
    course_class = models.ForeignKey(
        ClassRoom,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    attachment = models.FileField(
        upload_to='assignments/',
        blank=True,
        null=True
    )
    max_score = models.IntegerField(default=100)
    due_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )
    
    def __str__(self):
        return f"{self.course_class.name} - {self.title}"
    
    def is_overdue(self):
        return timezone.now() > self.due_date
    
    class Meta:
        ordering = ['-created_at']


class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assignment_submissions'
    )
    file = models.FileField(upload_to='submissions/')
    text_response = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    score = models.IntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.student.username} - {self.assignment.title}"
    
    def is_late(self):
        """Vérifie si la soumission est en retard"""
        return self.submitted_at > self.assignment.due_date
    
    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['assignment', 'student']


class Quiz(models.Model):
    course_class = models.ForeignKey(
        ClassRoom,
        on_delete=models.CASCADE,
        related_name='quizzes'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    time_limit = models.IntegerField(
        help_text="Temps limite en minutes",
        null=True,
        blank=True
    )
    passing_score = models.IntegerField(default=70)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.course_class.name} - {self.title}"
    
    @property
    def duration_minutes(self):
        """Retourne la durée en minutes"""
        return self.time_limit if self.time_limit else 0
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Quizzes"


class QuizQuestion(models.Model):
    QUESTION_TYPES = [
        ('multiple_choice', 'Choix multiple'),
        ('true_false', 'Vrai/Faux'),
    ]
    
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='questions'
    )
    question_text = models.TextField()
    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPES,
        default='multiple_choice'
    )
    points = models.IntegerField(default=1)
    order = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.quiz.title} - Q{self.order}"
    
    class Meta:
        ordering = ['order']


class QuizChoice(models.Model):
    question = models.ForeignKey(
        QuizQuestion,
        on_delete=models.CASCADE,
        related_name='choices'
    )
    choice_text = models.CharField(max_length=200)
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return self.choice_text


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts'
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_attempts'
    )
    score = models.FloatField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.student.username} - {self.quiz.title}"
    
    class Meta:
        ordering = ['-started_at']


class QuizAnswer(models.Model):
    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    question = models.ForeignKey(
        QuizQuestion,
        on_delete=models.CASCADE
    )
    selected_choice = models.ForeignKey(
        QuizChoice,
        on_delete=models.CASCADE
    )
    is_correct = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.attempt.student.username} - {self.question.question_text[:50]}"


class CalendarEvent(models.Model):
    EVENT_TYPES = [
        ('assignment', 'Devoir'),
        ('exam', 'Examen'),
        ('meeting', 'Réunion'),
        ('holiday', 'Vacances'),
        ('other', 'Autre'),
    ]
    
    course_class = models.ForeignKey(
        ClassRoom,
        on_delete=models.CASCADE,
        related_name='events'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_type = models.CharField(
        max_length=20,
        choices=EVENT_TYPES,
        default='other'
    )
    event_date = models.DateTimeField()
    end_date = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_events'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.event_date.strftime('%d/%m/%Y')}"
    
    @property
    def duration_minutes(self):
        """Calcule la durée en minutes"""
        if self.end_date:
            delta = self.end_date - self.event_date
            return int(delta.total_seconds() / 60)
        return 0
    
    class Meta:
        ordering = ['event_date']


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('material', 'Support de cours'),
        ('assignment', 'Devoir'),
        ('grade', 'Note'),
        ('quiz', 'Quiz'),
        ('event', 'Événement'),
        ('announcement', 'Annonce'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    class Meta:
        ordering = ['-created_at']


class Badge(models.Model):
    BADGE_TYPES = [
        ('assignments', 'Devoirs'),
        ('quizzes', 'Quiz'),
        ('participation', 'Participation'),
        ('achievement', 'Réussite'),
    ]
    
    name = models.CharField(max_length=100)
    description = models.TextField()
    icon = models.CharField(max_length=50, default='bi-trophy')
    color = models.CharField(max_length=7, default='#FFD700')
    requirement = models.IntegerField(
        help_text="Nombre requis pour obtenir le badge"
    )
    badge_type = models.CharField(
        max_length=20,
        choices=BADGE_TYPES
    )
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['name']


class UserBadge(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='earned_badges'
    )
    badge = models.ForeignKey(
        Badge,
        on_delete=models.CASCADE,
        related_name='earned_by'
    )
    earned_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.badge.name}"
    
    class Meta:
        ordering = ['-earned_at']
        unique_together = ['user', 'badge']
