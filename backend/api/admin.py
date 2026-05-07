from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.html import format_html
from django.db.models import Q
import csv, io
from .models import StudentProfile, Department, Announcement, Complaint, IndexNumber
from django.contrib.auth.models import Group

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name',)

@admin.register(IndexNumber)
class IndexNumberAdmin(admin.ModelAdmin):
    list_display = ('number', 'is_used')
    list_filter = ('is_used',)
    search_fields = ('number',)
    
    # Custom URLs for Bulk Upload
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('bulk-upload/', self.admin_site.admin_view(self.bulk_upload), name='bulk-upload-index'),
        ]
        return custom_urls + urls

    def bulk_upload(self, request):
        if request.method == "POST":
            csv_file = request.FILES.get('csv_file')
            if not csv_file or not csv_file.name.endswith('.csv'):
                messages.error(request, 'Please upload a valid CSV file')
                return redirect("..")
            
            try:
                data_set = csv_file.read().decode('UTF-8')
                io_string = io.StringIO(data_set)
                next(io_string) # Skip header if exists
                count = 0
                for row in csv.reader(io_string):
                    if row:
                        IndexNumber.objects.get_or_create(number=row[0])
                        count += 1
                messages.success(request, f'Successfully uploaded {count} index numbers.')
            except Exception as e:
                messages.error(request, f'Error: {str(e)}')
            return redirect("..")
        
        return render(request, "admin/bulk_upload_form.html")

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('index_number', 'get_full_name', 'department', 'level', 'class_group')
    list_filter = ('department', 'level', 'class_group')
    search_fields = ('index_number', 'user__first_name', 'user__last_name')

    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Name'

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'target_type', 'department', 'level', 'class_group', 'created_at')
    list_filter = ('target_type', 'department', 'level', 'created_at')

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('student', 'category', 'student_department', 'student_level', 'message_preview', 'created_at')
    readonly_fields = ('student', 'message', 'attachment', 'created_at')
    list_filter = ('category', 'student__department', 'student__level', 'student__class_group')
    search_fields = ('student__user__username', 'student__index_number', 'message')

    def student_department(self, obj):
        return obj.student.department.name
    student_department.short_description = 'Department'

    def student_level(self, obj):
        return obj.student.level
    student_level.short_description = 'Level'

    def student_class(self, obj):
        return obj.student.class_group
    student_class.short_description = 'Class'

    def message_preview(self, obj):
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message


admin.site.unregister(Group)
