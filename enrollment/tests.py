from django.contrib.auth.models import User
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from .models import Course, Student


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class EnrollmentTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser("registrar", password="admin-fixture")
        cls.math = Course.objects.create(course_name="Math", course_code="M1", course_duration=12)
        cls.art = Course.objects.create(course_name="Art", course_code="A1", course_duration=8)
        cls.student = User.objects.create_user("maya", password="student-fixture")
        cls.maya = Student.objects.create(user=cls.student, full_name="Maya", email="maya@example.com", course=cls.math)
        cls.peer = Student.objects.create(user=User.objects.create_user("peer"), full_name="Peer",
                                          email="peer@example.com", course=cls.math)
        cls.payload = dict(username="sam", password="VeryLong-Sample482!", full_name="Sam",
                           email="sam@example.com", course_id=cls.art.pk)

    def test_login_form_and_authenticated_session(self):
        client = APIClient(enforce_csrf_checks=True)
        client.get("/api/auth/login/")
        data = dict(username="maya", password="incorrect", csrfmiddlewaretoken=client.cookies["csrftoken"].value)
        self.assertEqual(client.post("/api/auth/login/", data).status_code, 200)
        self.assertEqual(client.get("/api/students/").status_code, 403)
        data["password"] = "student-fixture"
        self.assertEqual(client.post("/api/auth/login/", data).status_code, 302)
        self.assertEqual(client.get("/api/students/").data["count"], 1)

    def test_repeated_invalid_passwords_lock_login(self):
        for _ in range(5):
            response = self.client.post("/api/auth/login/", {"username": "maya", "password": "wrong"})
        self.assertEqual(response.status_code, 429)
        response = self.client.post("/api/auth/login/", {"username": "maya", "password": "student-fixture"})
        self.assertEqual(response.status_code, 429)

    def test_admin_csrf_required(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post("/api/students/", self.payload).status_code, 403)

    def test_student_reads_only_own_record_and_course(self):
        self.client.force_login(self.student)
        response = self.client.get("/api/students/").data
        self.assertEqual(response["count"], 1)
        self.assertEqual(response["results"][0]["student_id"], self.maya.pk)
        self.assertEqual(response["results"][0]["course"]["course_code"], "M1")
        self.assertEqual(self.client.get("/api/courses/").data["count"], 1)
        for path in [f"/api/students/{self.peer.pk}/", f"/api/courses/{self.art.pk}/"]:
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get(f"/api/courses/{self.math.pk}/students/").status_code, 403)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_student_cannot_write_or_see_roster(self):
        self.client.force_login(self.student)
        for resource, pk in [("students", self.maya.pk), ("courses", self.math.pk)]:
            root = f"/api/{resource}/"
            self.assertEqual(self.client.post(root, {}).status_code, 403)
            for method in [self.client.put, self.client.patch, self.client.delete]:
                self.assertEqual(method(f"{root}{pk}/").status_code, 403)

    def test_admin_student_lifecycle_and_delete_modes(self):
        self.client.force_login(self.admin)
        result = self.client.post("/api/students/", self.payload)
        self.assertEqual(result.status_code, 201, result.data)
        self.assertNotIn("password", result.data)
        self.assertTrue(User.objects.get(username="sam").check_password(self.payload["password"]))
        url = f"/api/students/{result.data['student_id']}/"
        self.assertEqual(self.client.get("/api/students/").data["count"], 3)
        self.assertEqual(self.client.get(f"/api/courses/{self.art.pk}/students/").data["count"], 1)
        self.assertEqual(self.client.patch(url, {"course_id": self.math.pk, "full_name": "Sam Lee"}).data["course"]["course_id"], self.math.pk)
        self.assertEqual(self.client.delete(url + "?mode=restrict").status_code, 409)
        self.assertEqual(self.client.delete(url + "?mode=typo").status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(User.objects.filter(username="sam").exists())
        self.assertTrue(Course.objects.filter(pk=self.math.pk).exists())

    def test_invalid_registrations_leave_no_account(self):
        self.client.force_login(self.admin)
        for invalid in [dict(course_id=9999), dict(password="123"), dict(email="MAYA@example.com"), dict(email="invalid")]:
            self.assertEqual(self.client.post("/api/students/", self.payload | invalid).status_code, 400)
            self.assertFalse(User.objects.filter(username="sam").exists())
        self.assertEqual(self.client.post("/api/students/", self.payload | {"username": "maya"}).status_code, 400)

    def test_admin_course_lifecycle_constraints_and_fk_protection(self):
        self.client.force_login(self.admin)
        url = "/api/courses/"
        data = dict(course_name="Systems", course_code="s1", course_duration=8)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 201)
        detail = f"{url}{response.data['course_id']}/"
        self.assertEqual(self.client.patch(detail, {"course_duration": 10}).status_code, 200)
        for invalid in [dict(course_code="S1"), dict(course_code="S2", course_duration=0)]:
            self.assertEqual(self.client.post(url, data | invalid).status_code, 400)
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.delete(f"{url}{self.math.pk}/").status_code, 409)
