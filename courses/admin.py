from django.contrib import admin
from .models import (
    ClassRoom, CourseMaterial, Assignment, AssignmentSubmission,
    Quiz, QuizQuestion, QuizChoice, QuizAttempt, QuizAnswer,
    Notification, CalendarEvent, Badge, UserBadge
)

@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'teacher', 'created_at', 'get_students_count']
    search_fields = ['name', 'teacher__username']
    list_filter = ['created_at']
    
    def get_students_count(self, obj):
        return obj.get_students_count()
    get_students_count.short_description = 'Nombre d\'étudiants'

@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
    list_display = ['title', 'course_class', 'uploaded_at', 'views_count']
    search_fields = ['title', 'course_class__name']
    list_filter = ['uploaded_at', 'course_class']
    readonly_fields = ['views_count', 'uploaded_at']

@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ['title', 'course_class', 'due_date', 'status', 'max_score']
    search_fields = ['title', 'course_class__name']
    list_filter = ['status', 'due_date', 'course_class']
    date_hierarchy = 'due_date'

@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ['student', 'assignment', 'submitted_at', 'score', 'is_late']
    search_fields = ['student__username', 'assignment__title']
    list_filter = ['submitted_at', 'graded_at']
    readonly_fields = ['submitted_at']

@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'course_class', 'duration_minutes', 'passing_score', 'is_active']
    search_fields = ['title', 'course_class__name']
    list_filter = ['is_active', 'course_class']

class QuizChoiceInline(admin.TabularInline):
    model = QuizChoice
    extra = 4

@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ['question_text', 'quiz', 'points', 'order']
    search_fields = ['question_text', 'quiz__title']
    list_filter = ['quiz']
    inlines = [QuizChoiceInline]

@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'quiz', 'score', 'started_at', 'completed_at']
    search_fields = ['student__username', 'quiz__title']
    list_filter = ['started_at', 'completed_at']
    readonly_fields = ['started_at']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'title', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    list_filter = ['notification_type', 'is_read', 'created_at']
    readonly_fields = ['created_at']

@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ['title', 'course_class', 'event_date', 'duration_minutes', 'created_by']
    search_fields = ['title', 'course_class__name']
    list_filter = ['event_date', 'course_class']
    date_hierarchy = 'event_date'

@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ['name', 'badge_type', 'requirement', 'icon']
    search_fields = ['name', 'description']
    list_filter = ['badge_type']

@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ['user', 'badge', 'earned_at']
    search_fields = ['user__username', 'badge__name']
    list_filter = ['earned_at', 'badge']
    readonly_fields = ['earned_at']
