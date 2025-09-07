from django.contrib import admin
from .models import Attendance, Course, Subject, Result, GeneralNotice, Assignment, StudentAssignmentSubmission, TeacherCourseAssignment

@admin.register(TeacherCourseAssignment)
class TeacherCourseAssignmentAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'course')
    list_filter = ('course', 'teacher')
    search_fields = ('teacher__name', 'course__name')
    
@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'date', 'status')

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'duration_years')

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject_code', 'course', 'semester')

@admin.register(GeneralNotice)
class GeneralNoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at')

@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'semester', 'uploaded_by', 'uploaded_at')
    search_fields = ('title', 'description', 'course__name', 'uploaded_by__name')
    list_filter = ('course', 'semester', 'uploaded_at')

@admin.register(StudentAssignmentSubmission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ['assignment', 'student', 'submitted_at', 'is_checked']
    list_filter = ['assignment', 'is_checked']
    search_fields = ['student__user__username', 'assignment__title']

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "subject",
        "assignment_marks",
        "midterm_marks",
        "final_marks",
        "total",
        "percentage",
        "exam_date",
    )
    list_filter = ("subject__course", "subject__semester", "exam_date")
    search_fields = (
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
        "subject__name",
        "subject__subject_code",
    )
    list_editable = ("assignment_marks", "midterm_marks", "final_marks")
    ordering = ("student", "subject")

    readonly_fields = ("total", "percentage")

    fieldsets = (
        ("Student & Subject", {
            "fields": ("student", "subject")
        }),
        ("Marks", {
            "fields": (
                ("assignment_marks", "max_assignment"),
                ("midterm_marks", "max_midterm"),
                ("final_marks", "max_final"),
            )
        }),
        ("Exam Info", {
            "fields": ("exam_date",)
        }),
        ("Computed", {
            "fields": ("total", "percentage"),
        }),
    )
