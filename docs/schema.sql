BEGIN;
--
-- Create model Course
--
CREATE TABLE "enrollment_course" ("course_id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "course_name" varchar(150) NOT NULL, "course_code" varchar(32) COLLATE nocase NOT NULL UNIQUE, "course_duration" integer unsigned NOT NULL CHECK ("course_duration" >= 0), CONSTRAINT "positive_duration" CHECK ("course_duration" > 0));
--
-- Create model Student
--
CREATE TABLE "enrollment_student" ("student_id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "full_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL, "course_id" bigint NOT NULL REFERENCES "enrollment_course" ("course_id") DEFERRABLE INITIALLY DEFERRED, "user_id" integer NOT NULL UNIQUE REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE UNIQUE INDEX "student_email_unique" ON "enrollment_student" ((LOWER("email")));
CREATE INDEX "enrollment_student_course_id_d1b18bca" ON "enrollment_student" ("course_id");
COMMIT;
