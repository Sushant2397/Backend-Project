from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Course(models.Model):
    course_id = models.BigAutoField(primary_key=True)
    course_name = models.CharField(max_length=150)
    course_code = models.CharField(max_length=32, unique=True, db_collation="nocase")
    course_duration = models.PositiveIntegerField(help_text="Duration in weeks")

    class Meta:
        ordering = ["course_id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(course_duration__gt=0), name="positive_duration")
        ]

    def __str__(self):
        return f"{self.course_code} — {self.course_name}"


class Student(models.Model):
    student_id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="students")

    class Meta:
        ordering = ["student_id"]
        constraints = [models.UniqueConstraint(Lower("email"), name="student_email_unique")]

    def __str__(self):
        return self.full_name
