from secrets import token_urlsafe

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from enrollment.models import Course, Student


class Command(BaseCommand):
    help = "Create local demonstration accounts and display their generated passwords once."

    def handle(self, *args, **options):
        if settings.PRODUCTION:
            raise CommandError("Demo setup is available only in local development.")
        admin_id, student_id = "registrar.admin", "maya.student"
        admin_password, student_password = token_urlsafe(18), token_urlsafe(18)
        with transaction.atomic():
            if User.objects.filter(username__in=[admin_id, student_id]).exists():
                raise CommandError("Demo accounts already exist. Use changepassword to reset one.")
            course, _ = Course.objects.get_or_create(course_code="DB101", defaults={
                "course_name": "Database Fundamentals", "course_duration": 12,
            })
            User.objects.create_superuser(username=admin_id, password=admin_password)
            user = User.objects.create_user(username=student_id, password=student_password)
            Student.objects.create(user=user, full_name="Maya Shah", email="maya@example.test", course=course)
        self.stdout.write(f"Admin   {admin_id}  {admin_password}")
        self.stdout.write(f"Student {student_id}  {student_password}")
