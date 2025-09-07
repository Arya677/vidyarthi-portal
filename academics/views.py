from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from students.models import Student
from .models import Attendance, GeneralNotice, Subject

@login_required
def attendance_list(request):
    student = Student.objects.get(user=request.user)
    attendance_records = Attendance.objects.filter(student=student)

    # Subject-wise stats
    subjects = Subject.objects.filter(attendance__student=student).distinct()
    subject_data = []
    for subject in subjects:
        total_classes = Attendance.objects.filter(subject=subject).count()
        attended_classes = Attendance.objects.filter(subject=subject, student=student, status='Present').count()
        percentage = (attended_classes / total_classes) * 100 if total_classes > 0 else 0
        subject_data.append({
            'subject': subject,
            'total_classes': total_classes,
            'attended_classes': attended_classes,
            'percentage': round(percentage, 2)
        })

    context = {
        'subject_data': subject_data,
        'attendance_list': attendance_records
    }
    return render(request, 'students/attendance.html', context)

def general_notice_list(request):
    notices = GeneralNotice.objects.all().order_by('-created_at')
    return render(request, 'students/notice_list.html', {'notices': notices})