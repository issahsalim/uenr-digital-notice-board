from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from .models import StudentProfile, Department, Announcement, Complaint, IndexNumber
from .serializers import (
    RegistrationSerializer, StudentProfileSerializer, AnnouncementSerializer,
    ComplaintSerializer, DepartmentSerializer
)
import pandas as pd
from django.db.models import Q
from django.shortcuts import render
from .ai_utils import get_ai_response
from .ml_utils import predict_complaint_category
 
from django.contrib.auth.decorators import login_required, user_passes_test

from django.db.models import Count
from django.db.models.functions import TruncMonth, TruncDay
from datetime import timedelta
from django.utils import timezone
import json

@login_required
@user_passes_test(lambda u: u.is_staff)
def home(request):
    # 1. Total Students per Department
    dept_stats = list(StudentProfile.objects.values('department__name')
                     .annotate(total=Count('id'))
                     .order_by('-total'))
    
    # 2. Announcements per Month (Last 6 Months)
    six_months_ago = timezone.now() - timedelta(days=180)
    announcements_stats = list(Announcement.objects.filter(created_at__gte=six_months_ago)
                              .annotate(month=TruncMonth('created_at'))
                              .values('month')
                              .annotate(count=Count('id'))
                              .order_by('month'))
    
    # 3. Complaints per Day (Last 7 Days)
    seven_days_ago = timezone.now() - timedelta(days=7)
    complaints_stats = list(Complaint.objects.filter(created_at__gte=seven_days_ago)
                           .annotate(day=TruncDay('created_at'))
                           .values('day')
                           .annotate(count=Count('id'))
                           .order_by('day'))
    
    # 4. Complaints per Category
    category_stats = list(Complaint.objects.values('category')
                         .annotate(total=Count('id'))
                         .order_by('-total'))
    
    # 5. Total counts for summary stats
    total_students = StudentProfile.objects.count()
    total_announcements = Announcement.objects.count()
    total_complaints = Complaint.objects.count()

    context = {
        'dept_stats_json': json.dumps(dept_stats),
        'announcements_stats_json': json.dumps([{ 'month': x['month'].strftime('%b %Y'), 'count': x['count'] } for x in announcements_stats]),
        'complaints_stats_json': json.dumps([{ 'day': x['day'].strftime('%d %b'), 'count': x['count'] } for x in complaints_stats]),
        'category_stats_json': json.dumps(category_stats),
        'total_students': total_students,
        'total_announcements': total_announcements,
        'total_complaints': total_complaints,
    }
    
    return render(request, 'admin/index.html', context)

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh), 
                'access': str(refresh.access_token),
                'user': StudentProfileSerializer(user.profile).data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = StudentProfileSerializer

    def get_object(self):
        return self.request.user.profile

class DepartmentListView(generics.ListAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.AllowAny]

class AnnouncementListView(generics.ListAPIView):
    serializer_class = AnnouncementSerializer

    def get_queryset(self):
        profile = self.request.user.profile
        # Filter logic:
        # 1. School-wide
        # 2. Dept-based (if matches)
        # 3. Level-based (if matches)
        # 4. Combined (Matches Dept AND Level AND (Class if set))
        
        return Announcement.objects.filter(
            Q(target_type='SCHOOL') |
            Q(target_type='DEPT', department=profile.department) |
            Q(target_type='LEVEL', level=profile.level) |
            Q(
                target_type='COMBINED', 
                department__in=[profile.department, None], 
                level__in=[profile.level, None],
                class_group__in=[profile.class_group, None]
            )
        ).filter(  # Ensure at least one was matched for combined
            ~Q(target_type='COMBINED') | 
            (Q(department=profile.department) | Q(level=profile.level) | Q(class_group=profile.class_group))
        ).order_by('-created_at')

class ComplaintCreateView(generics.CreateAPIView):
    serializer_class = ComplaintSerializer

    def perform_create(self, serializer):
        message = self.request.data.get('message', '')
        # Use our AI model to predict the category
        category = predict_complaint_category(message)
        
        # Save with the predicted category
        serializer.save(
            student=self.request.user.profile,
            category=category
        )

class AdminBulkIndexUploadView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({"error": "No file uploaded"}, status=400)
                
        try:
            if file.name.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            # Expecting a column named 'index_number'
            if 'index_number' not in df.columns:
                return Response({"error": "CSV must have 'index_number' column"}, status=400)
            
            new_counts = 0
            for index, row in df.iterrows():
                num = str(row['index_number']).strip()
                obj, created = IndexNumber.objects.get_or_create(number=num)
                if created:
                    new_counts += 1
            
            return Response({"message": f"Successfully added {new_counts} new index numbers."}, status=200)
        except Exception as e:
            return Response({"error": str(e)}, status=400)

class AIChatView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        query = request.data.get('query')
        if not query:
            return Response({"error": "Query is required"}, status=400)

        profile = request.user.profile
        
        # Fetch relevant announcements (up to 20)
        announcements = Announcement.objects.filter(
            Q(target_type='SCHOOL') |
            Q(target_type='DEPT', department=profile.department) |
            Q(target_type='LEVEL', level=profile.level) |
            Q(
                target_type='COMBINED', 
                department__in=[profile.department, None], 
                level__in=[profile.level, None],
                class_group__in=[profile.class_group, None]
            )
        ).filter(
            ~Q(target_type='COMBINED') | 
            (Q(department=profile.department) | Q(level=profile.level) | Q(class_group=profile.class_group))
        ).order_by('-created_at')[:10]

        # Format context
        context_text = ""
        for a in announcements:
            context_text += f"- Title: {a.title}\n  Content: {a.content}\n  Date: {a.created_at}\n\n"

        if not context_text:
            context_text = "No announcements available for your department/level yet."

        # Get AI response
        ai_reply = get_ai_response(context_text, query)

        return Response({
            "reply": ai_reply
        })
