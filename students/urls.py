from django.urls import path
from . import views

app_name = 'students'

urlpatterns = [
    path("dashboard/", views.student_dashboard, name="student_dashboard"),
    path('profile/', views.student_profile, name='student_profile'),
    path("api/course/<int:course_id>/semesters/", views.get_course_semesters, name="get_course_semesters"),

    path("timetable/", views.student_timetable, name="student_timetable"),
    
    path("attendance/", views.student_attendance, name="student_attendance"),
    
    path('announcements/', views.student_announcements, name='student_announcements'),
    path('announcements/<int:pk>/', views.student_announcement_detail, name='student_announcement_detail'),
    
    path('assignments/', views.student_assignments, name='student_assignments'),    
    
    path('marksheet/', views.my_marksheet, name='my_marksheet'),
    
    path('helpdesk/', views.ticket_list, name='ticket_list'),
    path('helpdesk/create/', views.create_ticket, name='create_ticket'),
    path('helpdesk/<int:ticket_id>/', views.ticket_detail, name='ticket_detail'),
    
    path("verification/", views.student_verification, name="student_verification"),
    
    path("api/course/<int:course_id>/semesters/", views.get_course_semesters, name="get_course_semesters"),
    path("api/course/<int:course_id>/semester/<int:semester>/faculty/", views.get_faculty_for_course_semester, name="get_faculty_for_course_semester"),
]