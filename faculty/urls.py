from django.urls import path
from . import views

app_name = 'faculty'

urlpatterns = [
    # Dashboard & Profile
    path('dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    path('profile/', views.faculty_profile, name='faculty_profile'),

    # Attendance
    path('attendance/', views.faculty_attendance, name='faculty_attendance'),
    path('attendance/take/', views.take_attendance, name='take_attendance'),
    path('attendance/view/', views.view_attendance, name='view_attendance'),

    # Timetable    
    path("timetable/dashboard/", views.timetable_dashboard, name="timetable_dashboard"),
    path("timetable/", views.faculty_timetable,name="faculty_timetable"),
    path("teaching-schedule/", views.teaching_schedule_view, name="teaching_schedule"),
    path("timetable/entry/add/", views.timetable_entry_form, name="add_timetable_entry"),
    
    path('timetable/entry/add/', views.timetable_entry_form, name='timetable_entry_add'),
    path('timetable/entry/edit/<int:entry_id>/', views.timetable_entry_form, name='timetable_entry_edit'),
    
    path("timetable/entry/<int:entry_id>/edit/", views.timetable_entry_form, name="edit_timetable_entry"),
    path("timetable/entry/<int:entry_id>/delete/", views.delete_timetable_entry, name="delete_timetable_entry"),

    # Students
    path("students/", views.student_list_view, name="student_list"),
    path("students/<int:pk>/", views.student_profile_view, name="student_profile"),

    # Announcements
    path('announcements/', views.faculty_announcement_list, name='faculty_announcement_list'),
    path('announcements/create/', views.faculty_announcement_create, name='faculty_announcement_create'),
    path('announcements/<int:pk>/edit/', views.faculty_announcement_edit, name='faculty_announcement_edit'),
    path('announcements/<int:pk>/delete/', views.faculty_announcement_delete, name='faculty_announcement_delete'),

    # Assignments
    path('assignments/', views.assignment_hub, name='faculty_assignments'),
    path('assignments/upload/', views.assignment_upload, name='assignment_upload'),
    path('assignments/list/', views.assignment_list, name='assignment_list'),
    
    path('assignments/ajax/subjects/', views.ajax_subjects_for_course_semester, name='ajax_subjects_for_course_semester'),
    path("assignments/ajax/next_no/", views.ajax_next_assignment_no, name="ajax_next_assignment_no"),
    path("assignments/ajax/recent/", views.ajax_recent_assignments, name="ajax_recent_assignments"),
    path("assignments/ajax/delete/", views.ajax_delete_assignment, name="ajax_delete_assignment"),


    path("marks/", views.marks_dashboard, name="marks_dashboard"),
    path("marks/manage/", views.manage_marks, name="manage_marks"),
    path("marks/view/", views.view_results, name="view_results"),
    path("marks/student/<int:student_id>/", views.student_marksheet, name="student_marksheet"),
    
    path("verifications/", views.manage_verifications, name="manage_verifications"),
    path("verifications/<int:request_id>/<str:action>/", views.update_verification_status, name="update_verification_status"),


]
