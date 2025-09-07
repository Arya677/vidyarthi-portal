from django.contrib.auth.models import User
from django.db import models
from academics.models import Course, Subject

class Faculty(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)

    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )

    name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    qualification = models.CharField(max_length=100, null=True, blank=True)
    experience = models.PositiveIntegerField(help_text="Experience in years", null=True, blank=True)
    joining_date = models.DateField(null=True, blank=True)
    subject_specialization = models.CharField(max_length=150, null=True, blank=True)
    profile_image = models.ImageField(upload_to='faculty_profiles/', blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.user and not self.user.is_staff:
            self.user.is_staff = True
            self.user.save()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Faculty"
        verbose_name_plural = "Faculty"
        
# Faculty-Course Assign Model      
class FacultyCourseAssignment(models.Model):
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='course_faculties')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='course_faculties')
    semester = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.faculty.name} - {self.course.name} - Sem {self.semester}"

    class Meta:
        verbose_name = "Faculty Course Assignment"
        verbose_name_plural = "Faculty Course Assignments"
        unique_together = ('faculty', 'course', 'semester')

# Timetable Entry Model
class TimeTableEntry(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    semester = models.PositiveIntegerField()

    day = models.CharField(
        max_length=15,
        choices=[
            ('Monday', 'Monday'),
            ('Tuesday', 'Tuesday'),
            ('Wednesday', 'Wednesday'),
            ('Thursday', 'Thursday'),
            ('Friday', 'Friday'),
            ('Saturday', 'Saturday'),
        ]
    )

    period_number = models.PositiveIntegerField()

    # Optional field, used in view to mark who created it
    created_by = models.ForeignKey(
        Faculty,
        related_name='created_timetables',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    # Main teacher assigned for the period
    assigned_teacher = models.ForeignKey(
        Faculty,
        related_name='assigned_periods',
        on_delete=models.CASCADE
    )

    def __str__(self):
        return f"{self.course.name} | {self.subject.name} | Sem {self.semester} | {self.day} | Period {self.period_number}"

    class Meta:
        verbose_name = "Timetable Entry"
        verbose_name_plural = "Timetable Entries"
        unique_together = ('course', 'semester', 'day', 'period_number')

class StudentMessage(models.Model):
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE)
    subject = models.ForeignKey("academics.Subject", on_delete=models.CASCADE)
    faculty = models.ForeignKey("faculty.Faculty", on_delete=models.CASCADE)
    message = models.TextField()
    attachment = models.FileField(upload_to='messages/attachments/', blank=True, null=True)
    reply = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    replied_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.student.full_name} to {self.faculty.name}"
    
    
class CourseAnnouncement(models.Model):
    CATEGORY_CHOICES = [
        ('Exam', 'Exam'),
        ('Notice', 'Notice'),
    ]

    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    year = models.IntegerField()
    semester = models.IntegerField()
    title = models.CharField(max_length=200)
    content = models.TextField()
    pdf_file = models.FileField(upload_to='announcements/course/', null=True, blank=True)

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='Notice',
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.course.name}"


    