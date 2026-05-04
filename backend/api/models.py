from django.db import models
from django.contrib.auth.models import User

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name

class IndexNumber(models.Model):
    number = models.CharField(max_length=50, unique=True)
    is_used = models.BooleanField(default=False)
    
    def __str__(self):
        return self.number

class StudentProfile(models.Model):
    LEVEL_CHOICES = [
        ('100', 'Level 100'),
        ('200', 'Level 200'),
        ('300', 'Level 300'),
        ('400', 'Level 400'),
    ]
    CLASS_CHOICES = [
        ('A', 'Class A'),
        ('B', 'Class B'),
        ('C', 'Class C'),
        ('D', 'Class D'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    index_number = models.CharField(max_length=50, unique=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    class_group = models.CharField(max_length=10, choices=CLASS_CHOICES)
    expo_push_token = models.CharField(max_length=255, null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.index_number})"

class Announcement(models.Model):
    TARGET_TYPE_CHOICES = [
        ('SCHOOL', 'Entire School'),
        ('DEPT', 'Specific Department'),
        ('LEVEL', 'Specific Level'),
        ('COMBINED', 'Combined Targeting'),
    ]
    
    title = models.CharField(max_length=255)
    content = models.TextField()
    target_type = models.CharField(max_length=10, choices=TARGET_TYPE_CHOICES, default='SCHOOL')
    
    # Filter fields
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    level = models.CharField(max_length=10, choices=StudentProfile.LEVEL_CHOICES, null=True, blank=True)
    class_group = models.CharField(max_length=10, choices=StudentProfile.CLASS_CHOICES, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class Complaint(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='complaints')
    message = models.TextField()
    attachment = models.FileField(upload_to='complaints/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Complaint by {self.student.user.username} at {self.created_at}"
