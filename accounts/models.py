from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    ROLE_STUDENT = "student"
    ROLE_TEACHER = "teacher"
    ROLE_CHOICES = [
        (ROLE_STUDENT, "Étudiant"),
        (ROLE_TEACHER, "Enseignant"),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    # Affectée par l'admin pour les étudiants (et optionnel pour enseignants)
    assigned_class = models.ForeignKey(
        "courses.ClassRoom",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
    )
    
    # Nouveaux champs
    profile_picture = models.ImageField(
        upload_to='profiles/',
        null=True,
        blank=True
    )
    bio = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    last_active = models.DateTimeField(default=timezone.now)
    
    # Gamification
    total_points = models.IntegerField(default=0)
    streak_days = models.IntegerField(default=0)
    
    # Préférences
    email_notifications = models.BooleanField(default=True)
    theme_preference = models.CharField(
        max_length=10,
        choices=[('light', 'Clair'), ('dark', 'Sombre')],
        default='dark'
    )

    def is_student(self):
        return self.role == self.ROLE_STUDENT

    def is_teacher(self):
        return self.role == self.ROLE_TEACHER
    
    def get_full_name(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
    
    class Meta:
        ordering = ['username']
