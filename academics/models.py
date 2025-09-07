from django.db import models
import datetime

class Subject(models.Model):
    name = models.CharField(max_length=100)
    subject_code = models.CharField(max_length=20, unique=True)
    course = models.ForeignKey('Course', on_delete=models.CASCADE, null=True, blank=True)
    semester = models.IntegerField(null=True, blank=True)
    credit = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.subject_code} - {self.name}"

    class Meta:
        verbose_name = "Subject"
        verbose_name_plural = "Subjects"


class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    duration_years = models.PositiveIntegerField()
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.code})"

    class Meta:
        verbose_name = "Course"
        verbose_name_plural = "Courses"


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('Present', 'Present'),
        ('Absent', 'Absent'),
    ]

    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, null=True, blank=True)
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE, null=True, blank=True)
    date = models.DateField(default=datetime.date.today)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)

    class Meta:
        verbose_name = "Attendance"
        verbose_name_plural = "Attendances"
        unique_together = ('student', 'subject', 'date')

    def __str__(self):
        return f"{self.student.user.username} - {self.subject.name} - {self.date} - {self.status}"


class Result(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, null=True, blank=True)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, null=True, blank=True)
    faculty = models.ForeignKey('faculty.Faculty', on_delete=models.CASCADE, null=True, blank=True) 

    assignment_marks = models.FloatField(default=0)
    midterm_marks = models.FloatField(default=0)
    final_marks = models.FloatField(default=0)

    max_assignment = models.FloatField(default=10)
    max_midterm = models.FloatField(default=30)
    max_final = models.FloatField(default=100)

    exam_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total(self):
        return self.assignment_marks + self.midterm_marks + self.final_marks

    @property
    def max_total(self):
        return self.max_assignment + self.max_midterm + self.max_final

    @property
    def percentage(self):
        if self.max_total > 0:
            return round((self.total / self.max_total) * 100, 2)
        return 0

    def __str__(self):
        return f"{self.student.user.username} - {self.subject.name} ({self.percentage}%)"

    class Meta:
        verbose_name = "Result"
        verbose_name_plural = "Results"
        unique_together = ('student', 'subject')



class Assignment(models.Model):
    course = models.ForeignKey('Course', on_delete=models.CASCADE, null=True, blank=True)
    semester = models.IntegerField(null=True, blank=True)
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    pdf = models.FileField(upload_to='assignments/', blank=True, null=True)
    due_date = models.DateField(null=True, blank=True)
    uploaded_by = models.ForeignKey(
        'faculty.Faculty',
        on_delete=models.CASCADE,
        related_name='assignments',
        null=True,
        blank=True
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    assignment_no = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['-uploaded_at']
        unique_together = (
            ('uploaded_by', 'course', 'semester', 'subject', 'assignment_no'),
        )

    def __str__(self):
        return f"{self.title} (#{self.assignment_no})"

    def has_pdf(self):
        return bool(self.pdf and hasattr(self.pdf, 'url'))
    

class StudentAssignmentSubmission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, null=True, blank=True)
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, null=True, blank=True)
    submitted_file = models.FileField(upload_to='assignments/student_submissions/')
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_checked = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.user.username} - {self.assignment.title}"

    class Meta:
        verbose_name = "Student Assignment Submission"
        verbose_name_plural = "Student Assignment Submissions"


class TeacherCourseAssignment(models.Model):
    teacher = models.ForeignKey('faculty.Faculty', on_delete=models.CASCADE)
    course = models.ForeignKey('Course', on_delete=models.CASCADE)

    class Meta:
        unique_together = ('teacher', 'course')
        verbose_name = "Teacher Course Assignment"
        verbose_name_plural = "Teacher Course Assignments"

    def __str__(self):
        return f"{self.teacher.name} -> {self.course.name}"


class Timetable(models.Model):
    course = models.ForeignKey('Course', on_delete=models.CASCADE, null=True, blank=True)
    semester = models.IntegerField(null=True, blank=True)
    day_of_week = models.CharField(max_length=10)  # e.g. Monday
    period_number = models.IntegerField(null=True, blank=True)
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE, null=True, blank=True)
    teacher = models.ForeignKey('faculty.Faculty', on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return f"{self.course.name} Sem-{self.semester} {self.day_of_week} P{self.period_number}"

    class Meta:
        verbose_name = "Timetable Entry"
        verbose_name_plural = "Timetable Entries"


class GeneralNotice(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    pdf_file = models.FileField(upload_to='notices/general/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "General Notice"
        verbose_name_plural = "General Notices"
