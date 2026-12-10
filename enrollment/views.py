from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response

from .models import Course, Student
from .serializers import CourseSerializer, StudentRegistrationSerializer, StudentSerializer


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with an existing record."


class RegistrarAccess(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.user.is_superuser or
            (request.method in permissions.SAFE_METHODS and view.action != "students")
        )


class RegistrarViewSet(viewsets.ModelViewSet):
    permission_classes = [RegistrarAccess]

    def handle_exception(self, exc):
        if isinstance(exc, IntegrityError):
            exc = Conflict()
        return super().handle_exception(exc)

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.save()


class CourseViewSet(RegistrarViewSet):
    serializer_class = CourseSerializer

    def get_queryset(self):
        courses = Course.objects.all()
        if self.request.user.is_superuser:
            return courses
        return courses.filter(students__user=self.request.user)

    @action(detail=True)
    def students(self, request, pk=None):
        roster = self.get_object().students.select_related("course", "user")
        page = self.paginate_queryset(roster)
        return self.get_paginated_response(StudentSerializer(page, many=True).data)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise Conflict("Reassign or remove the enrolled students first.")


class StudentViewSet(RegistrarViewSet):
    def get_serializer_class(self):
        if self.action == "create":
            return StudentRegistrationSerializer
        return StudentSerializer

    def get_queryset(self):
        students = Student.objects.select_related("course", "user")
        if self.request.user.is_superuser:
            return students
        return students.filter(user=self.request.user)

    @transaction.atomic
    def perform_destroy(self, instance):
        mode = self.request.query_params.get("mode", "delete")
        if mode == "restrict":
            raise Conflict("Deletion restricted because the student is enrolled.")
        if mode != "delete":
            raise ValidationError({"mode": "Choose delete or restrict."})
        instance.user.delete()
