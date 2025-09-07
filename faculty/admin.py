from django.contrib import admin
from .models import Faculty, FacultyCourseAssignment, TimeTableEntry

@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'department', 'experience')
    search_fields = ('name', 'email', 'department')

@admin.register(FacultyCourseAssignment)
class FacultyCourseAssignmentAdmin(admin.ModelAdmin):
    list_display = ('faculty', 'course') 
    list_filter = ('course',)                   
    search_fields = ('faculty__name', 'course__name')

@admin.register(TimeTableEntry)
class TimeTableEntryAdmin(admin.ModelAdmin):
    list_display = ('course', 'semester', 'subject', 'day', 'period_number', 'assigned_teacher')  
    list_filter = ('course', 'semester', 'day')                                                  
    search_fields = ('course__name', 'subject__name', 'assigned_teacher__name')
