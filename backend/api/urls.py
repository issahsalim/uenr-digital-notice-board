from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import (
    RegisterView, UserProfileView, AnnouncementListView, 
    ComplaintCreateView, AdminBulkIndexUploadView, DepartmentListView,home,
    AIChatView
)

urlpatterns = [
    path('', home, name='home'),
    # Auth
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/profile/', UserProfileView.as_view(), name='user_profile'),
    
    # Data
    path('departments/', DepartmentListView.as_view(), name='departments'),
    path('announcements/', AnnouncementListView.as_view(), name='announcements'),
    path('complaints/', ComplaintCreateView.as_view(), name='complaint_create'),
    path('ai/chat/', AIChatView.as_view(), name='ai_chat'),
    
    # Admin
    path('admin/upload-indexes/', AdminBulkIndexUploadView.as_view(), name='bulk_upload_indexes'),
]


