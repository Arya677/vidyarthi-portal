from django.utils.timezone import localtime
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .forms import TicketForm, TicketMessageForm
from faculty.models import CourseAnnouncement, FacultyCourseAssignment, TimeTableEntry
from .models import Student, Ticket, VerificationRequest
from academics.models import Attendance, Course, Assignment, Result, TeacherCourseAssignment
from django.contrib.auth.models import User

# ---------------- Student Dashboard ----------------
@login_required
def student_dashboard(request):
    student = get_object_or_404(Student, user=request.user)
    return render(request, "students/student_dashboard.html", {"student": student})


# ---------------- Student Profile ----------------
def student_profile(request):
    student = get_object_or_404(Student, user=request.user)

    if request.method == "POST":
        # --- Required fields ---
        full_name = request.POST.get("full_name")
        username = request.POST.get("user")
        email = request.POST.get("email")
        enrollment_number = request.POST.get("enrollment_number")

        # Check all required fields are filled
        if not all([full_name, username, email, enrollment_number]):
            messages.error(request, "⚠️ Please fill all required fields.")
            return redirect("students:student_profile")

        # Check duplicate enrollment_number (exclude current student)
        if Student.objects.filter(enrollment_number=enrollment_number).exclude(id=student.id).exists():
            messages.error(request, "⚠️ Enrollment number already exists. Use a unique one.")
            return redirect("students:student_profile")

        # Check duplicate username (exclude current user)
        if User.objects.filter(username=username).exclude(id=request.user.id).exists():
            messages.error(request, "⚠️ Username already taken. Choose another.")
            return redirect("students:student_profile")

        # --- Update student info ---
        student.full_name = full_name
        request.user.username = username
        request.user.email = email
        student.phone = request.POST.get("phone")
        student.date_of_birth = request.POST.get("date_of_birth") or None
        student.address = request.POST.get("address")
        student.gender = request.POST.get("gender")
        student.section = request.POST.get("section")
        student.enrollment_number = enrollment_number

        if request.FILES.get("profile_image"):
            student.profile_image = request.FILES["profile_image"]

        student.save()
        request.user.save()

        messages.success(request, "✅ Profile updated successfully.")
        return redirect("students:student_profile")

    return render(request, "students/profile.html", {
        "student": student,
    })

# ---------------- API: Get total semesters for a course ----------------
@login_required
def get_course_semesters(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
        total_semesters = course.duration_years * 2  # Assuming 2 semesters per year
        return JsonResponse({"ok": True, "total_semesters": total_semesters})
    except Course.DoesNotExist:
        return JsonResponse({"ok": False, "error": "Course not found"}, status=404)
   

@login_required
def get_faculty_for_course_semester(request, course_id, semester):
    try:
        # 1) पहले course+semester assignment देखो
        assignment = FacultyCourseAssignment.objects.filter(
            course_id=course_id,
            semester=semester
        ).select_related("faculty").first()

        if assignment:
            return JsonResponse({
                "ok": True,
                "faculty_name": assignment.faculty.name
            })

        # 2) fallback: सिर्फ course-level assignment
        course_assignment = TeacherCourseAssignment.objects.filter(
            course_id=course_id
        ).select_related("teacher").first()

        if course_assignment:
            return JsonResponse({
                "ok": True,
                "faculty_name": course_assignment.teacher.name
            })

        # अगर कुछ भी नहीं मिला
        return JsonResponse({
            "ok": True,
            "faculty_name": None
        })

    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=500)

# ---------------- Timetable ----------------
@login_required
def student_timetable(request):
    student = request.user.student
    course = getattr(student, "course", None)
    semester = getattr(student, "semester", None)

    today_day = localtime().strftime("%A")

    today_classes = (
        TimeTableEntry.objects
        .filter(course=course, semester=semester, day__iexact=today_day)
        .select_related("subject", "assigned_teacher")
        .order_by("period_number")
    )

    all_entries = (
        TimeTableEntry.objects
        .filter(course=course, semester=semester)
        .select_related("subject", "assigned_teacher")
    )

    timetable = {}
    for e in all_entries:
        timetable.setdefault(e.day, {})[e.period_number] = e

    context = {
        "today_classes": today_classes,
        "today_day": today_day,
        "timetable": timetable,
        "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
        "periods": [1, 2, 3, 4, 5, 6],
        "period_times": {
            1: "09:00 - 09:50",
            2: "09:50 - 10:40",
            3: "10:40 - 11:30",
            4: "11:30 - 12:20",
            5: "01:10 - 02:00",
            6: "02:00 - 02:50",
        },
        "lunch_break_after": 4,
        "lunch_time": "12:20 - 01:10",
    }
    return render(request, "students/timetable/student_timetable.html", context)


# ---------------- Attendance ----------------
@login_required
def student_attendance(request):
    student = request.user.student
    selected_subject_id = request.GET.get("subject")
    selected_date = request.GET.get("date")

    attendances = Attendance.objects.filter(student=student)
    if selected_subject_id:
        attendances = attendances.filter(subject_id=selected_subject_id)
    if selected_date:
        attendances = attendances.filter(date=selected_date)

    subjects = attendances.values_list("subject__name", flat=True).distinct()
    attendance_data = []
    total_present = total_classes = 0

    for subject_name in subjects:
        subject_attendance = attendances.filter(subject__name=subject_name)
        present = subject_attendance.filter(status="Present").count()
        absent = subject_attendance.filter(status="Absent").count()
        total = present + absent
        percentage = round((present / total) * 100, 2) if total > 0 else 0

        attendance_data.append({
            "subject": subject_name,
            "present": present,
            "absent": absent,
            "total": total,
            "percentage": percentage
        })

        total_present += present
        total_classes += total

    overall_percentage = round((total_present / total_classes) * 100, 2) if total_classes > 0 else 0

    return render(request, "students/attendance/student_attendance.html", {
        "attendance_data": attendance_data,
        "overall_percentage": overall_percentage,
        "total_present": total_present,
        "total_classes": total_classes,
        "selected_date": selected_date,
    })


# ---------------- Announcements ----------------
@login_required
def student_announcements(request):
    student = request.user.student
    student_course = student.course
    student_semester = student.semester

    announcements = CourseAnnouncement.objects.filter(
        course=student_course,
        semester=student_semester
    ).order_by('-created_at')

    category = request.GET.get('category')
    if category in ['Exam', 'Notice']:
        announcements = announcements.filter(category=category)

    return render(request, "students/announcements/student_announcement.html", {
        "announcements": announcements,
        "active_category": category,
    })


@login_required
def student_announcement_detail(request, pk):
    student = request.user.student
    announcement = get_object_or_404(
        CourseAnnouncement,
        pk=pk,
        course=student.course,
        semester=student.semester
    )

    return render(request, "students/announcements/student_announcement_detail.html", {
        "announcement": announcement,
    })


# ---------------- Assignments ----------------
def student_assignments(request):
    student = request.user.student
    assignments = Assignment.objects.filter(
        course=student.course,
        semester=student.semester
    ).order_by('-uploaded_at')
    
    return render(request, "students/assignments/student_assignments.html", {
        "assignments": assignments
    })
    
@login_required
def my_marksheet(request):
    student = request.user.student  # logged-in student
    course_id = student.course.id if student.course else None
    semester = student.semester

    # --- Student's results ---
    results = Result.objects.filter(
        student=student,
        subject__course_id=course_id,
        subject__semester=semester
    ).select_related('subject')

    total = sum(r.total for r in results)
    max_total = sum(r.max_total for r in results)
    percentage = round((total / max_total) * 100, 2) if max_total > 0 else 0

    # --- Ranking: all students in same course & semester ---
    all_students = Student.objects.filter(course_id=course_id, semester=semester)
    ranking_list = []

    for s in all_students:
        s_results = Result.objects.filter(student=s, subject__course_id=course_id, subject__semester=semester)
        s_total = sum(r.total for r in s_results)
        s_max_total = sum(r.max_total for r in s_results)
        s_percentage = round((s_total / s_max_total) * 100, 2) if s_max_total > 0 else 0
        ranking_list.append({
            'student': s,
            'total': s_total,
            'max_total': s_max_total,
            'percentage': s_percentage
        })

    # sort descending by total marks
    ranking_list.sort(key=lambda x: x['total'], reverse=True)

    return render(request, 'students/marks/student_marksheet.html', {
        'results': results,
        'total': total,
        'max_total': max_total,
        'percentage': percentage,
        'ranking_list': ranking_list,
        'student': student
    })
    
@login_required
def ticket_list(request):
    student = request.user.student
    tickets = Ticket.objects.filter(student=student).order_by('-created_at')

    context = {
        'tickets': tickets,
    }
    return render(request, 'students/helpdesk/ticket_list.html', context)

@login_required
def ticket_detail(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id, student=request.user)
    messages = ticket.messages.all().order_by('created_at')

    if request.method == 'POST':
        form = TicketMessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.ticket = ticket
            message.sender = request.user
            message.save()
            return redirect('ticket_detail', ticket_id=ticket.id)
    else:
        form = TicketMessageForm()

    return render(request, 'students/helpdesk/ticket_detail.html', {'ticket': ticket, 'messages': messages, 'form': form})

@login_required
def create_ticket(request):
    student_obj = Student.objects.get(user=request.user)

    if request.method == 'POST':
        form = TicketForm(request.POST, student=student_obj)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.student = student_obj
            ticket.save()
            return redirect('students:ticket_list')
    else:
        form = TicketForm(student=student_obj)

    return render(request, 'students/helpdesk/create_ticket.html', {'form': form})

@login_required
def student_verification(request):
    student = get_object_or_404(Student, user=request.user)

    # Current semester ke liye existing request check
    existing_request = VerificationRequest.objects.filter(
        student=student,
        course=student.course,
        semester=student.semester
    ).first()

    return render(request, "students/verify/student_verification.html", {
        "student": student,
        "existing_request": existing_request,
    })


# Verification Request Submit
@login_required
def student_verification(request):
    student = get_object_or_404(Student, user=request.user)

    # latest request
    existing_request = VerificationRequest.objects.filter(student=student).order_by("-id").first()

    if request.method == "POST":
        course_id = request.POST.get("course")
        semester = request.POST.get("semester")

        if not course_id or not semester:
            messages.error(request, "⚠️ Please select course and semester.")
            return redirect("students:student_verification")

        course = get_object_or_404(Course, id=course_id)

        # Faculty assigned
        faculty_assignment = TeacherCourseAssignment.objects.filter(course=course).first()
        assigned_faculty = faculty_assignment.teacher if faculty_assignment else None

        # Check if request already exists for this student+course+semester
        existing = VerificationRequest.objects.filter(
            student=student,
            course=course,
            semester=semester
        ).first()

        if existing:
            if existing.status == "REJECTED":
                # update existing rejected request → back to PENDING
                existing.status = "PENDING"
                existing.faculty = assigned_faculty
                existing.save()
                messages.success(request, "✅ Your request has been re-submitted for verification!")
            else:
                messages.info(request, f"⚠️ You already have a verification request ({existing.status}).")
        else:
            # fresh request
            VerificationRequest.objects.create(
                student=student,
                course=course,
                semester=semester,
                faculty=assigned_faculty
            )
            messages.success(request, "✅ Verification request submitted successfully!")

        return redirect("students:student_verification")

    courses = Course.objects.all()

    return render(request, "students/verify/student_verification.html", {
        "student": student,
        "courses": courses,
        "existing_request": existing_request,
    })
