from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models import User

@receiver(pre_save, sender=User)
def remember_old_state(sender, instance: User, **kwargs):
    if not instance.pk:
        instance._old_is_active = False
        instance._old_class_id = None
        return

    old = User.objects.filter(pk=instance.pk).only("is_active", "assigned_class_id").first()
    instance._old_is_active = old.is_active if old else False
    instance._old_class_id = old.assigned_class_id if old else None

@receiver(post_save, sender=User)
def notify_admin_changes(sender, instance: User, created, **kwargs):
    if created:
        return

    # 1) mail activation
    old_active = getattr(instance, "_old_is_active", False)
    if (not old_active) and instance.is_active and instance.email:
        send_mail(
            subject="Votre compte StudyHub est activé ✅",
            message=(
                f"Bonjour {instance.username},\n\n"
                "Votre compte vient d'être activé par l'administration.\n"
                "Vous pouvez maintenant vous connecter.\n\n"
                "— StudyHub"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[instance.email],
            fail_silently=True,
        )

    # 2) mail affectation de classe (surtout pour étudiants)
    old_class_id = getattr(instance, "_old_class_id", None)
    new_class_id = instance.assigned_class_id

    if old_class_id != new_class_id and instance.email:
        if new_class_id:
            class_name = instance.assigned_class.name
            send_mail(
                subject="Affectation à une classe 📚",
                message=(
                    f"Bonjour {instance.username},\n\n"
                    f"Vous avez été affecté à la classe : {class_name}.\n"
                    "Vous pouvez consulter les supports et accéder au chat.\n\n"
                    "— StudyHub"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[instance.email],
                fail_silently=True,
            )
