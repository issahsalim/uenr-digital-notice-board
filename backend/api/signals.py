from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Announcement, StudentProfile
from .utils import send_push_notification

@receiver(post_save, sender=Announcement)
def notify_students_on_announcement(sender, instance, created, **kwargs):
    if created:
        print(f"DEBUG: New announcement created: {instance.title}. Target type: {instance.target_type}")
        # Determine target group
        target_profiles = StudentProfile.objects.exclude(expo_push_token=None).exclude(expo_push_token="")
        print(f"DEBUG: Initial target profiles count (with tokens): {target_profiles.count()}")
        
        if instance.target_type == 'DEPT' and instance.department:
            target_profiles = target_profiles.filter(department=instance.department)
            print(f"DEBUG: Filtered by department: {instance.department.name}. Count: {target_profiles.count()}")
        elif instance.target_type == 'LEVEL' and instance.level:
            target_profiles = target_profiles.filter(level=instance.level)
            print(f"DEBUG: Filtered by level: {instance.level}. Count: {target_profiles.count()}")
        elif instance.target_type == 'COMBINED':
            if instance.department:
                target_profiles = target_profiles.filter(department=instance.department)
            if instance.level:
                target_profiles = target_profiles.filter(level=instance.level)
            if instance.class_group:
                target_profiles = target_profiles.filter(class_group=instance.class_group)
            print(f"DEBUG: Filtered by combined fields. Count: {target_profiles.count()}")

        # Get tokens and ensure they are unique
        tokens = list(set(target_profiles.values_list('expo_push_token', flat=True)))
        
        if tokens:
            print(f"DEBUG: Sending notifications to tokens: {tokens}")
            title = f"New Announcement: {instance.title}"
            body = instance.content[:100] + ("..." if len(instance.content) > 100 else "")
            
            # Send notification
            result = send_push_notification(
                tokens=tokens,
                title=title,
                body=body,
                data={"announcement_id": instance.id}
            )
            print(f"DEBUG: Notification result: {result}")
        else:
            print("DEBUG: No valid tokens found for this announcement.")
