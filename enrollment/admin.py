from django.contrib import admin
from .models import Course, Student


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["course_code", "course_name", "course_duration"]
    search_fields = ["course_code", "course_name"]


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["full_name", "email", "course"]
    list_select_related = ["course", "user"]
    list_filter = ["course"]
    search_fields = ["full_name", "email", "user__username"]
    readonly_fields = ["user"]

    # The API creates and deletes the login and enrollment together.
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
