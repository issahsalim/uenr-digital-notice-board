from rest_framework import serializers
from django.contrib.auth.models import User
from .models import StudentProfile, Department, Announcement, Complaint, IndexNumber

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name', 'email')

class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    first_name = serializers.ReadOnlyField(source='user.first_name')
    last_name = serializers.ReadOnlyField(source='user.last_name')
    department_name = serializers.CharField(source='department.name', read_only=True)
    
    class Meta:
        model = StudentProfile
        fields = ['id', 'user', 'first_name', 'last_name', 'index_number', 'department', 'department_name', 'level', 'class_group', 'expo_push_token']

class RegistrationSerializer(serializers.Serializer):
    index_number = serializers.CharField(max_length=50)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    department_id = serializers.IntegerField()
    level = serializers.CharField(max_length=10)
    class_group = serializers.CharField(max_length=10)

    def validate_index_number(self, value):
        # Check if index number exists in pre-approved list
        try:
            idx = IndexNumber.objects.get(number=value)
            if idx.is_used:
                raise serializers.ValidationError("This index number is already registered.")
            return value
        except IndexNumber.DoesNotExist:
            raise serializers.ValidationError("Index number not pre-approved by admin.")

    def create(self, validated_data):
        # Create User
        user = User.objects.create_user(
            username=validated_data['index_number'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name']
        )
        
        # Mark index number as used
        IndexNumber.objects.filter(number=validated_data['index_number']).update(is_used=True)
        
        # Create Profile
        dept = Department.objects.get(id=validated_data['department_id'])
        profile = StudentProfile.objects.create(
            user=user,
            index_number=validated_data['index_number'],
            department=dept,
            level=validated_data['level'],
            class_group=validated_data['class_group']
        )
        return user

class AnnouncementSerializer(serializers.ModelSerializer):
    department_name = serializers.ReadOnlyField(source='department.name')
    target_type_display = serializers.CharField(source='get_target_type_display', read_only=True)

    class Meta:
        model = Announcement
        fields = [
            'id', 'title', 'content', 'target_type', 'target_type_display',
            'department', 'department_name', 'level', 'class_group', 'created_at'
        ]

class ComplaintSerializer(serializers.ModelSerializer):
    student_details = StudentProfileSerializer(source='student', read_only=True)
    
    class Meta:
        model = Complaint
        fields = '__all__'
        read_only_fields = ('student',)
