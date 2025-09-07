from django.db.models import Q, Count 
from django.http import JsonResponse
from academics.models import Assignment, Attendance, Course, Result, Subject
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from students.models import Student, VerificationRequest
from .forms import AssignmentUploadForm, TimeTableEntryForm, CourseAnnouncementForm
from .models import Faculty, CourseAnnouncement
from .models import TimeTableEntry
from django.core.exceptions import PermissionDenied
from django.utils.timezone import localtime
from django.utils.timezone import now
from django.utils import timezone 
from collections import defaultdict
from faculty.models import Faculty
from django.template.loader import render_to_string
from django.urls import reverse
from datetime import datetime
from academics.models import TeacherCourseAssignment

def faculty_dashboard(request):
    if not hasattr(request.user, "faculty"):  
        return redirect("students/student_dashboard")  
    faculty = request.user.faculty
    return render(request, "faculty/faculty_dashboard.html", {"faculty": faculty})

@login_required
def faculty_profile(request):
    faculty, created = Faculty.objects.get_or_create(
        user=request.user,
        defaults={
            'email': request.user.email,
            'name': request.user.first_name or request.user.username
        }
    )

    if request.method == "POST":
        faculty.name = request.POST.get("name")
        faculty.gender = request.POST.get("gender")
        faculty.phone = request.POST.get("phone")
        faculty.date_of_birth = request.POST.get("date_of_birth") or None
        faculty.address = request.POST.get("address")
        faculty.department = request.POST.get("department")
        faculty.qualification = request.POST.get("qualification")

        experience_value = request.POST.get("experience")
        faculty.experience = int(experience_value) if experience_value and experience_value.isdigit() else None

        if "profile_image" in request.FILES:
            faculty.profile_image = request.FILES["profile_image"]

        faculty.save()
        messages.success(request, "Profile updated successfully.")
        return redirect('faculty:faculty_profile')

    # fetch all assigned courses (read-only)
    assigned_courses = TeacherCourseAssignment.objects.filter(teacher=faculty)

    return render(
        request,
        "faculty/profile.html",
        {
            "faculty": faculty,
            "assigned_courses": assigned_courses
        }
    )


# Faculty Timetable --------------------
@login_required
def timetable_dashboard(request):
    faculty = request.user.faculty
    courses = Course.objects.all()

    selected_course_id = request.GET.get("course")
    selected_course = None
    semesters = []

    if selected_course_id:
        selected_course = Course.objects.filter(id=selected_course_id).first()
        if selected_course:
            total_sem = selected_course.duration_years * 2  # har saal = 2 semesters
            semesters = list(range(1, total_sem + 1))

    context = {
        "courses": courses,
        "semesters": semesters,
        "selected_course": selected_course,
        "selected_semester": request.GET.get("semester"),
    }
    return render(request, "faculty/timetable/dashboard.html", context)


@login_required
def faculty_timetable(request):
    faculty = request.user.faculty

    selected_course_id = request.GET.get('course')
    selected_semester = request.GET.get('semester')

    # Courses jo TeacherCourseAssignment me assign hain
    assigned_courses = TeacherCourseAssignment.objects.filter(
        teacher=faculty
    ).values_list("course_id", flat=True)

    courses = Course.objects.filter(id__in=assigned_courses).distinct()

    semesters = []
    selected_course = None

    if selected_course_id:
        selected_course = Course.objects.filter(id=selected_course_id).first()
        if selected_course:
            total_sem = selected_course.duration_years * 2
            semesters = list(range(1, total_sem + 1))

    # Agar semester select nahi hua to default pehla semester le lo
    if selected_course and not selected_semester and semesters:
        selected_semester = semesters[0]

    timetable = {}
    if selected_course and selected_semester:
        entries = TimeTableEntry.objects.filter(
            course=selected_course,
            semester=selected_semester
        ).select_related("subject", "assigned_teacher")

        for entry in entries:
            timetable.setdefault(entry.day, {})[entry.period_number] = entry

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    periods = [1, 2, 3, 4, 5, 6]
    period_times = {
        1: '09:00 - 09:50',
        2: '09:50 - 10:40',
        3: '10:40 - 11:30',
        4: '11:30 - 12:20',
        5: '01:10 - 02:00',
        6: '02:00 - 02:50',
    }

    context = {
        'courses': courses,
        'semesters': semesters,
        'selected_course': selected_course,
        'selected_semester': int(selected_semester) if selected_semester else None,
        'timetable': timetable,
        'days': days,
        'periods': periods,
        'period_times': period_times,
        'lunch_break_after': 4,
        'lunch_time': "12:20 - 01:10",
    }
    return render(request, 'faculty/timetable/faculty_timetable.html', context)


# Add/Edit Timetable Entry --------------------
@login_required
def timetable_entry_form(request, entry_id=None):
    faculty = request.user.faculty

    if entry_id:
        entry = get_object_or_404(
            TimeTableEntry,
            Q(pk=entry_id) & (Q(assigned_teacher=faculty) | Q(created_by=faculty))
        )
    else:
        entry = None

    form = TimeTableEntryForm(request.POST or None, faculty=faculty, instance=entry)
    if not entry and request.method != "POST":
        course_id = request.GET.get('course')
        semester = request.GET.get('semester')
        day = request.GET.get('day')
        period = request.GET.get('period')

        if course_id and semester and day and period:
            form.instance.course_id = course_id
            form.instance.semester = semester
            form.instance.day = day
            form.instance.period_number = period

        if course_id and semester:
            try:
                form.fields['subject'].queryset = Subject.objects.filter(
                    course_id=int(course_id),
                    semester=int(semester)
                ).distinct()
            except ValueError:
                pass

    if request.method == 'POST':
        if form.is_valid():
            timetable_entry = form.save(commit=False)
            timetable_entry.created_by = faculty

            timetable_entry.course_id = request.POST.get("course")
            timetable_entry.semester = request.POST.get("semester")
            timetable_entry.day = request.POST.get("day")
            timetable_entry.period_number = request.POST.get("period_number")

            timetable_entry.save()
            messages.success(request, "Timetable Entry saved successfully ✅")

            return redirect(
                f"{reverse('faculty:faculty_timetable')}?course={timetable_entry.course_id}&semester={timetable_entry.semester}"
            )
        else:
            print("Form Errors:", form.errors)

    return render(request, 'faculty/timetable/timetable_entry_form.html', {
        'form': form,
        'is_edit': bool(entry_id),
    })


# Delete Timetable Entry --------------------
@login_required
def delete_timetable_entry(request, entry_id):
    faculty = request.user.faculty
    entry = get_object_or_404(TimeTableEntry, pk=entry_id)

    if entry.assigned_teacher != faculty and entry.created_by != faculty:
        raise PermissionDenied("You are not allowed to delete this entry.")

    if request.method == 'POST':
        course_id = entry.course_id
        semester = entry.semester
        entry.delete()
        messages.success(request, "Timetable entry deleted successfully.")

        return redirect(
            f"{reverse('faculty:faculty_timetable')}?course={course_id}&semester={semester}"
        )

    return render(request, 'faculty/timetable/confirm_delete.html', {'entry': entry})


# -------------------- Teaching Schedule --------------------
@login_required
def teaching_schedule_view(request):
    faculty = request.user.faculty
    today_day = localtime().strftime('%A')

    today_schedule = TimeTableEntry.objects.filter(
        assigned_teacher=faculty,
        day__iexact=today_day
    ).order_by('period_number')

    all_entries = TimeTableEntry.objects.filter(
        assigned_teacher=faculty
    ).select_related('subject', 'course')

    timetable = {}
    for entry in all_entries:
        timetable.setdefault(entry.day, {})[entry.period_number] = entry

    context = {
        'today_schedule': today_schedule,
        'today': today_day,
        'timetable': timetable,
        'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
        'periods': [1, 2, 3, 4, 5, 6],
        'period_times': {
            1: '09:00 - 09:50',
            2: '09:50 - 10:40',
            3: '10:40 - 11:30',
            4: '11:30 - 12:20',
            5: '01:10 - 02:00',
            6: '02:00 - 02:50',
        },
        'lunch_break_after': 4,
        'lunch_time': '12:20 - 01:10',
    }
    return render(request, 'faculty/timetable/teaching_schedule.html', context)


# Attendance Home
@login_required
def faculty_attendance(request):
    return render(request, 'faculty/attendance/faculty_attendance.html')

@login_required
def take_attendance(request):
    faculty = request.user.faculty
    assigned_entries = TimeTableEntry.objects.filter(assigned_teacher=faculty)

    course_ids = assigned_entries.values_list("course_id", flat=True).distinct()
    courses = Course.objects.filter(id__in=course_ids)
    semesters = sorted(set(assigned_entries.values_list("semester", flat=True)))

    selected_course_id = request.GET.get("course_id")
    selected_semester = request.GET.get("semester")
    selected_date = request.GET.get("date") or timezone.now().date()

    try:
        selected_course_id = int(selected_course_id) if selected_course_id else None
    except ValueError:
        selected_course_id = None

    try:
        selected_semester = int(selected_semester) if selected_semester else None
    except ValueError:
        selected_semester = None

    subject = None
    students = []

    if selected_course_id and selected_semester:

        subject_entry = assigned_entries.filter(
            course_id=selected_course_id,
            semester=selected_semester
        ).first()

        if subject_entry:
            subject = subject_entry.subject
            students = Student.objects.filter(course_id=selected_course_id, semester=selected_semester)

            if request.method == "POST":
                for s in students:
                    status = request.POST.get(f"status_{s.id}")

                    if not status:
                        continue
                    # Check if attendance already exists for this student, subject, and date
                    existing = Attendance.objects.filter(
                        student=s,
                        subject=subject,
                        date=selected_date
                    ).first()

                    if existing:
                        existing.status = status  # update
                        existing.save()
                    else:
                        Attendance.objects.create(
                            student=s,
                            subject=subject,
                            date=selected_date,
                            status=status
                        )

                messages.success(request, f"✅ Attendance saved for {selected_date}")
                return redirect(f"{request.path}?course_id={selected_course_id}&semester={selected_semester}&date={selected_date}")

    return render(request, "faculty/attendance/take_attendance.html", {
        "courses": courses,
        "semesters": semesters,
        "selected_course_id": selected_course_id,
        "selected_semester": selected_semester,
        "subject": subject,
        "students": students,
        "today": timezone.now().date(),
        "selected_date": selected_date,
    })

@login_required
def view_attendance(request):
    faculty = request.user.faculty
    assigned_entries = TimeTableEntry.objects.filter(assigned_teacher=faculty)

    course_ids = assigned_entries.values_list("course_id", flat=True).distinct()
    courses = Course.objects.filter(id__in=course_ids)
    semesters = sorted(set(assigned_entries.values_list("semester", flat=True)))

    selected_course_id = request.GET.get("course_id")
    selected_semester = request.GET.get("semester")
    selected_date = request.GET.get("date") or None   # 👈 Date filter add

    try:
        selected_course_id = int(selected_course_id) if selected_course_id else None
    except ValueError:
        selected_course_id = None

    try:
        selected_semester = int(selected_semester) if selected_semester else None
    except ValueError:
        selected_semester = None

    subject = None
    students_data = []

    if selected_course_id and selected_semester:
        subject_entry = assigned_entries.filter(
            course_id=selected_course_id,
            semester=selected_semester
        ).first()

        if subject_entry:
            subject = subject_entry.subject
            students = Student.objects.filter(course_id=selected_course_id, semester=selected_semester)

            for s in students:
                attendances = Attendance.objects.filter(student=s, subject=subject)

                if selected_date:
                    attendances = attendances.filter(date=selected_date)

                present = attendances.filter(status="Present").count()
                absent = attendances.filter(status="Absent").count()
                total = present + absent
                percentage = round((present / total) * 100, 2) if total > 0 else 0

                students_data.append({
                    "student": s,
                    "present": present,
                    "absent": absent,
                    "percentage": percentage
                })

    return render(request, "faculty/attendance/view_attendance.html", {
        "courses": courses,
        "semesters": semesters,
        "selected_course_id": selected_course_id,
        "selected_semester": selected_semester,
        "subject": subject,
        "students_data": students_data,
        "selected_date": selected_date,
        "today": timezone.now().date(),
    })

@login_required
def faculty_announcement_list(request):
    assigned_courses = TeacherCourseAssignment.objects.filter(teacher=request.user.faculty)
    course_ids = assigned_courses.values_list('course_id', flat=True)

    qs = CourseAnnouncement.objects.filter(course_id__in=course_ids).order_by('-created_at')

    category = request.GET.get('category')
    if category in ('Exam', 'Notice'):
        qs = qs.filter(category=category)

    return render(request, 'faculty/announcements/list.html', {
        'announcements': qs,
        'active_category': category,
    })

@login_required
def faculty_announcement_create(request):
    faculty = request.user.faculty  

    assigned = TeacherCourseAssignment.objects.filter(teacher=faculty).select_related("course")

    courses = []
    semesters_map = {}

    for a in assigned:
        c = a.course
        if c not in courses:
            courses.append(c)
            total_sem = c.duration_years * 2
            semesters_map[c.id] = list(range(1, total_sem + 1))

    if request.method == "POST":
        form = CourseAnnouncementForm(request.POST, request.FILES, faculty=faculty)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.faculty = faculty
            ann.year = now().year  
            ann.save()
            messages.success(request, "✅ Announcement created successfully!")
            return redirect("faculty:faculty_announcement_list")
    else:
        form = CourseAnnouncementForm(faculty=faculty)

    return render(request, "faculty/announcements/create.html", {
        "form": form,
        "courses": courses,
        "semesters_map": semesters_map,
    })

@login_required
def faculty_announcement_edit(request, pk):
    faculty = request.user.faculty
    announcement = get_object_or_404(CourseAnnouncement, pk=pk, faculty=faculty)

    assigned = TeacherCourseAssignment.objects.filter(teacher=faculty).select_related("course")

    courses = []
    semesters_map = {} 

    for a in assigned:
        c = a.course
        if c not in courses:
            courses.append(c)
            total_sem = c.duration_years * 2
            semesters_map[c.id] = list(range(1, total_sem + 1))

    if request.method == "POST":
        form = CourseAnnouncementForm(
            request.POST, request.FILES,
            instance=announcement,
            faculty=faculty
        )
        if form.is_valid():
            ann = form.save(commit=False)
            ann.year = datetime.now().year  
            ann.save()
            messages.success(request, "✅ Announcement updated successfully!")
            return redirect("faculty:faculty_announcement_list")
    else:
        form = CourseAnnouncementForm(
            instance=announcement,
            faculty=faculty
        )

    return render(request, "faculty/announcements/create.html", {
        "form": form,
        "edit": True,
        "courses": courses,
        "semesters_map": semesters_map,
        "selected_course": announcement.course.id,
        "selected_semester": announcement.semester,
    })

@login_required
def faculty_announcement_delete(request, pk):
    announcement = get_object_or_404(
        CourseAnnouncement, pk=pk, faculty=request.user.faculty
    )
    if request.method == "POST":
        announcement.delete()
        messages.success(request, "🗑️ Announcement deleted successfully.")
        return redirect("faculty:faculty_announcement_list")
    return render(request, "faculty/announcements/confirm_delete.html", {
        "announcement": announcement
    })
    
    
@login_required
def assignment_hub(request):
    return render(request, "faculty/assignments/faculty_assignment.html")

@login_required
def assignment_upload(request):
    try:
        faculty = request.user.faculty 
    except Exception:
        messages.error(request, "Your account is not linked to a Faculty profile.")
        return redirect("home")

    if request.method == "POST":
        form = AssignmentUploadForm(request.POST, request.FILES, faculty=faculty)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.uploaded_by = faculty
            assignment.save()
            messages.success(
                request,
                f"Assignment #{assignment.assignment_no} uploaded successfully."
            )
            return redirect('faculty:assignment_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = AssignmentUploadForm(faculty=faculty)

    return render(request, "faculty/assignments/assignment_upload.html", {
        "form": form,
    })

@login_required
def assignment_list(request):
    faculty = request.user.faculty
    assignments = Assignment.objects.filter(uploaded_by=faculty).select_related('course', 'subject').order_by('-uploaded_at')
    return render(request, "faculty/assignments/assignment_list.html", {
        "assignments": assignments,
    })

@login_required
def ajax_subjects_for_course_semester(request):
    faculty = request.user.faculty
    course_id = request.GET.get("course_id")
    semester = request.GET.get("semester")

    if not (course_id and semester):
        return JsonResponse({"ok": False, "error": "Missing parameters"}, status=400)

    try:
        semester = int(semester)
    except ValueError:
        return JsonResponse({"ok": False, "error": "Invalid semester"}, status=400)

    subs = Subject.objects.filter(
        timetableentry__assigned_teacher=faculty, 
        timetableentry__course_id=course_id,
        timetableentry__semester=semester
    ).distinct().values("id", "name")

    return JsonResponse({"ok": True, "subjects": list(subs)})

@login_required
def ajax_next_assignment_no(request):
    course_id = request.GET.get("course_id")
    semester = request.GET.get("semester")
    subject_id = request.GET.get("subject_id")

    if not (course_id and semester and subject_id):
        return JsonResponse({"ok": False, "error": "Missing parameters"})

    last = Assignment.objects.filter(
        course_id=course_id,
        semester=semester,
        subject_id=subject_id
    ).order_by("-assignment_no").first()

    next_no = last.assignment_no + 1 if last else 1
    return JsonResponse({"ok": True, "next_no": next_no})


@login_required
def ajax_recent_assignments(request):
    faculty = request.user.faculty
    course_id = request.GET.get("course_id")
    semester = request.GET.get("semester")

    if not (course_id and semester):
        return JsonResponse({"ok": False, "error": "course_id & semester required"})

    recent = Assignment.objects.filter(
        uploaded_by=faculty,
        course_id=course_id,
        semester=semester
    ).select_related("subject").order_by("-uploaded_at")[:5]

    html = render_to_string(
        "faculty/assignments/_recent_assignments.html",
        {"recent_assignments": recent},
        request=request,
    )
    return JsonResponse({"ok": True, "html": html})

@login_required
def ajax_delete_assignment(request):
    faculty = request.user.faculty
    assignment_id = request.GET.get("id")
    if not assignment_id:
        return JsonResponse({"ok": False, "error": "Missing ID"})
    
    try:
        assignment = Assignment.objects.get(id=assignment_id, uploaded_by=faculty)
        assignment.delete()
        return JsonResponse({"ok": True})
    except Assignment.DoesNotExist:
        return JsonResponse({"ok": False, "error": "Not found or not authorized"})


@login_required
def student_list_view(request):
    faculty = request.user.faculty

    assigned_courses = TeacherCourseAssignment.objects.filter(
        teacher=faculty
    ).values_list("course", flat=True)

    print("Assigned Courses IDs:", list(assigned_courses))
    students = Student.objects.filter(course_id__in=assigned_courses)

    print("Total Students Found:", students.count())  

    grouped_students = defaultdict(list)

    for student in students:
        attendance_summary = (
            Attendance.objects
            .filter(student=student)
            .values('subject__name')
            .annotate(
                total_classes=Count('id'),
                present_count=Count('id', filter=Q(status='Present')),
            )
        )
        # Calculate % for each subject
        total_classes_all = sum(record['total_classes'] for record in attendance_summary)
        total_present_all = sum(record['present_count'] for record in attendance_summary)

        student.overall_percentage = (
            round((total_present_all / total_classes_all) * 100, 2)
            if total_classes_all > 0 else None
        )

        grouped_students[student.semester].append(student)

    for sem in grouped_students:
        grouped_students[sem] = sorted(
            grouped_students[sem],
            key=lambda s: s.full_name.lower() 
        )

    context = {
        'grouped_students': dict(sorted(grouped_students.items())) 
    }
    return render(request, 'faculty/student_list/student_list.html', context)


@login_required
def student_profile_view(request, pk):
    student = get_object_or_404(Student, pk=pk)

    # Subject-wise summary
    attendance_summary = (
        Attendance.objects
        .filter(student=student)
        .values('subject__name')
        .annotate(
            total_classes=Count('id'),
            present_count=Count('id', filter=Q(status='Present')),
            absent_count=Count('id', filter=Q(status='Absent')),
        )
    )

    # Calculate % for each subject
    total_classes_all = 0
    total_present_all = 0
    for record in attendance_summary:
        total = record['total_classes']
        present = record['present_count']

        total_classes_all += total
        total_present_all += present

        record['percentage'] = round((present / total) * 100, 2) if total > 0 else 0

    # Overall %
    overall_percentage = (
        round((total_present_all / total_classes_all) * 100, 2)
        if total_classes_all > 0 else 0
    )

    # Date-wise attendance detail
    attendance_detail = (
        Attendance.objects
        .filter(student=student)
        .order_by('-date')
        .select_related("subject")
    )

    context = {
        'student': student,
        'attendance_summary': attendance_summary,
        'attendance_detail': attendance_detail,
        'overall_percentage': overall_percentage,
    }
    return render(request, 'faculty/student_list/student_profile.html', context)

# Results and Marks Management
@login_required
def faculty_results(request):
    faculty = request.user.faculty
    results = Result.objects.filter(subject__teacher=faculty)

    return render(request, "faculty/results.html", {"results": results})

@login_required
def marks_dashboard(request):
    return render(request, "faculty/marks/marks_dashboard.html")

@login_required
def manage_marks(request):
    faculty = request.user.faculty
    course_id = request.GET.get("course_id")
    semester = request.GET.get("semester")
    subject_id = request.GET.get("subject_id")

    assigned_courses = TeacherCourseAssignment.objects.filter(
        teacher=faculty
    ).values_list("course_id", flat=True)

    assigned_subjects = TimeTableEntry.objects.filter(
        assigned_teacher=faculty
    ).values_list("subject_id", flat=True)

    courses = Course.objects.filter(id__in=assigned_courses).distinct()

    semesters, subjects, students, subject = [], [], [], None
    can_edit = False

    if course_id:
        course = Course.objects.filter(id=course_id).first()
        if course:
            semesters = list(range(1, course.duration_years * 2 + 1))

    if course_id and semester:
        if int(course_id) in assigned_courses:
            subjects = Subject.objects.filter(course_id=course_id, semester=semester).distinct()
        else:
            subjects = Subject.objects.filter(id__in=assigned_subjects, course_id=course_id, semester=semester).distinct()

    if course_id and semester and subject_id:
        subject = Subject.objects.filter(id=subject_id).first()
        students = Student.objects.filter(course_id=course_id, semester=semester)

        if int(course_id) in assigned_courses:
            can_edit = True
        else:
            can_edit = int(subject_id) in assigned_subjects

        for s in students:
            s.existing_result = Result.objects.filter(student=s, subject=subject).first()

        if request.method == "POST" and can_edit:
            # --- Max values from form (fallback defaults if blank) ---
            def to_float(val, default):
                try:
                    return float(val)
                except (TypeError, ValueError):
                    return float(default)

            max_assignment = to_float(request.POST.get("max_assignment"), 10)
            max_midterm   = to_float(request.POST.get("max_midterm"), 20)
            max_final     = to_float(request.POST.get("max_final"), 70)

            # Basic sanity
            max_assignment = max(0.0, max_assignment)
            max_midterm    = max(0.0, max_midterm)
            max_final      = max(0.0, max_final)

            # Save per student
            for s in students:
                assignment = to_float(request.POST.get(f"assignment_{s.id}"), 0)
                midterm    = to_float(request.POST.get(f"midterm_{s.id}"), 0)
                final      = to_float(request.POST.get(f"final_{s.id}"), 0)

                # Clamp to max (optional: you could also raise errors)
                assignment = min(max_assignment, max(0.0, assignment))
                midterm    = min(max_midterm, max(0.0, midterm))
                final      = min(max_final,   max(0.0, final))

                result, created = Result.objects.get_or_create(
                    student=s, subject=subject,
                    defaults={
                        "assignment_marks": assignment,
                        "midterm_marks": midterm,
                        "final_marks": final,
                        "max_assignment": max_assignment,
                        "max_midterm": max_midterm,
                        "max_final": max_final,
                    }
                )
                if not created:
                    result.assignment_marks = assignment
                    result.midterm_marks = midterm
                    result.final_marks = final
                    result.max_assignment = max_assignment
                    result.max_midterm = max_midterm
                    result.max_final = max_final
                    result.save()

            messages.success(request, "✅ Marks saved successfully")
            return redirect(f"{request.path}?course_id={course_id}&semester={semester}&subject_id={subject_id}")

    return render(request, "faculty/marks/manage_marks.html", {
        "courses": courses,
        "semesters": semesters,
        "subjects": subjects,
        "students": students,
        "subject": subject,
        "can_edit": can_edit,
        "selected_course_id": int(course_id) if course_id else None,
        "selected_semester": int(semester) if semester else None,
        "selected_subject_id": int(subject_id) if subject_id else None,
    })

@login_required
def view_results(request):
    faculty = request.user.faculty
    course_id = request.GET.get("course_id")
    semester = request.GET.get("semester")

    assigned_courses = TeacherCourseAssignment.objects.filter(
        teacher=faculty
    ).values_list("course_id", flat=True)

    courses = Course.objects.filter(id__in=assigned_courses).distinct()

    if not course_id and courses.count() == 1:
        course_id = str(courses.first().id)

    students, semesters = [], []

    if course_id:
        course = Course.objects.filter(id=course_id).first()
        if course:
            semesters = list(range(1, course.duration_years * 2 + 1))

    if course_id and semester:
        students = Student.objects.filter(course_id=course_id, semester=semester)

        for s in students:
            subject_results = Result.objects.filter(
                student=s,
                subject__semester=semester,
                subject__course_id=course_id
            )

            total_marks = sum(r.total for r in subject_results if hasattr(r, "total"))
            max_marks = sum(r.max_total for r in subject_results if hasattr(r, "max_total"))

            if max_marks > 0:
                overall_percentage = round((total_marks / max_marks) * 100, 2)
            else:
                overall_percentage = 0

            s.overall_percentage = overall_percentage
            s.status = "Pass" if overall_percentage >= 40 else "Fail"

    return render(request, "faculty/marks/view_results.html", {
        "courses": courses,
        "semesters": semesters,
        "students": students,
        "selected_course_id": int(course_id) if course_id else None,
        "selected_semester": int(semester) if semester else None,
    })

@login_required
def student_marksheet(request, student_id):
    faculty = request.user.faculty
    student = Student.objects.select_related("user").get(id=student_id)

    course_id = request.GET.get("course_id") or student.course_id
    semester = request.GET.get("semester") or student.semester

    results = Result.objects.filter(
        student=student,
        subject__course_id=course_id,
        subject__semester=semester
    ).select_related("subject")

    total = sum(r.total for r in results)
    max_total = sum(r.max_total for r in results)
    percentage = round((total / max_total) * 100, 2) if max_total > 0 else 0

    return render(request, "faculty/marks/student_marksheet.html", {
        "student": student,
        "results": results,
        "total": f"{total} / {max_total}",
        "percentage": percentage,
        "selected_course_id": course_id,
        "selected_semester": semester,
    })
    
    
@login_required
def manage_verifications(request):
    faculty = getattr(request.user, "faculty", None)
    if not faculty:
        messages.error(request, "Faculty profile not found.")
        return redirect("faculty:faculty_dashboard")

    # Faculty ke courses
    assigned_courses = TeacherCourseAssignment.objects.filter(
        teacher=faculty
    ).values_list("course_id", flat=True)

    if not assigned_courses.exists():
        messages.warning(request, "No course assigned to you yet. Please contact admin.")
        return redirect("faculty:faculty_dashboard")

    # Course ke duration_years ke hisaab se semesters nikalna
    courses = Course.objects.filter(id__in=assigned_courses)
    semesters = []
    for course in courses:
        total_semesters = course.duration_years * 2
        semesters.extend(range(1, total_semesters + 1))  # e.g. 1..6
    semesters = sorted(set(semesters))   # duplicates avoid + sorted

    # Filter
    semester = request.GET.get("semester")
    pending_requests = VerificationRequest.objects.filter(
        course_id__in=assigned_courses,
        status="PENDING"
    )
    approved_requests = VerificationRequest.objects.filter(
        course_id__in=assigned_courses
    ).exclude(status="PENDING")

    if semester:
        pending_requests = pending_requests.filter(semester=semester)
        approved_requests = approved_requests.filter(semester=semester)

    return render(request, "faculty/verify/manage_verifications.html", {
        "pending_requests": pending_requests,
        "approved_requests": approved_requests,
        "semesters": semesters,
        "selected_semester": int(semester) if semester else None,
    })


@login_required
def update_verification_status(request, request_id, action):
    faculty = getattr(request.user, "faculty", None)
    if not faculty:
        messages.error(request, "Faculty profile not found.")
        return redirect("faculty:faculty_dashboard")

    vr = get_object_or_404(VerificationRequest, id=request_id)

    # Faculty authorization check
    assigned_courses = TeacherCourseAssignment.objects.filter(
        teacher=faculty
    ).values_list("course_id", flat=True)

    if vr.course_id not in assigned_courses:
        messages.error(request, "You are not authorized to update this request.")
        return redirect("faculty:manage_verifications")

    if action == "approve":
        vr.status = "APPROVED"
        vr.approval_date = timezone.now()
        vr.faculty = faculty
        vr.save()

        # ✅ Update student record
        student = vr.student
        student.is_verified = True
        student.course = vr.course
        student.semester = vr.semester
        student.year = (vr.semester + 1) // 2 
        student.save()

        messages.success(request, f"✅ {student.full_name} verified successfully!")

    elif action == "reject":
        student_name = vr.student.full_name
        vr.delete() 
        messages.warning(request, f"❌ {student_name}'s request rejected and removed.")

    return redirect("faculty:manage_verifications")
