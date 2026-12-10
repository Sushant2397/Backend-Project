from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as PasswordValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Course, Student


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["course_id", "course_name", "course_code", "course_duration"]

    course_duration = serializers.IntegerField(min_value=1, max_value=2147483647)

    def validate_course_code(self, value):
        return value.upper()


class StudentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    course = CourseSerializer(read_only=True)
    course_id = serializers.PrimaryKeyRelatedField(source="course", queryset=Course.objects.all(), write_only=True)
    email = serializers.EmailField(max_length=254, validators=[
        UniqueValidator(queryset=Student.objects.all(), lookup="iexact")
    ])

    class Meta:
        model = Student
        fields = ["student_id", "username", "full_name", "email", "course", "course_id"]


class StudentRegistrationSerializer(StudentSerializer):
    username = serializers.CharField(max_length=150, validators=[
        UnicodeUsernameValidator(), UniqueValidator(queryset=User.objects.all())
    ])
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta(StudentSerializer.Meta):
        fields = [*StudentSerializer.Meta.fields, "password"]

    def validate(self, attrs):
        user = User(username=attrs["username"], email=attrs["email"])
        try:
            validate_password(attrs["password"], user=user)
        except PasswordValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data.pop("username"), password=validated_data.pop("password")
        )
        return Student.objects.create(user=user, **validated_data)

    def to_representation(self, instance):
        return StudentSerializer(instance, context=self.context).data
