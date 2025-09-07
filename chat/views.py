from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from faculty.models import TimeTableEntry
from academics.models import Course
from .models import ChatRoom, Message


def _faculty_class_options(faculty):
    return TimeTableEntry.objects.filter(
        assigned_teacher=faculty
    ).values('course__id', 'course__name', 'semester').distinct()


@login_required
def inbox(request):
    faculty = getattr(request.user, "faculty", None)
    if not faculty:
        return HttpResponseForbidden("Only faculty can access inbox.")

    options = _faculty_class_options(faculty)
    return render(request, "faculty/chat/inbox.html", {"class_options": options})


def _user_can_access_room(user, room: ChatRoom):
    if hasattr(user, "faculty"):
        return TimeTableEntry.objects.filter(
            assigned_teacher=user.faculty,
            course=room.course,
            semester=room.semester
        ).exists()
    if hasattr(user, "student"):
        st = user.student
        return st.course_id == room.course_id and st.semester == room.semester
    return False


@login_required
def chat_home(request):
    context = {
        "mode": None,
        "class_options": [],
        "today": timezone.now().date(),
    }

    if hasattr(request.user, "faculty"):
        context["mode"] = "faculty"
        context["class_options"] = _faculty_class_options(request.user.faculty)
    elif hasattr(request.user, "student"):
        context["mode"] = "student"
        context["student_course"] = request.user.student.course
        context["student_semester"] = request.user.student.semester
    else:
        return HttpResponseForbidden("Not allowed")

    return render(request, "faculty/chat/home.html", context)


@login_required
def chat_room(request, course_id=None, semester=None):
    # Agar URL se mila hai to use karo, warna GET params se lo
    course_id = course_id or request.GET.get("course_id")
    semester = semester or request.GET.get("semester")

    # Agar student hai aur params nahi diye to apne course/sem use kare
    if hasattr(request.user, "student") and not (course_id and semester):
        course_id = request.user.student.course_id
        semester = request.user.student.semester

    if not (course_id and semester):
        return HttpResponseBadRequest("Missing params")

    try:
        course = Course.objects.get(pk=int(course_id))
        sem = int(semester)
    except (Course.DoesNotExist, ValueError):
        return HttpResponseBadRequest("Invalid course/semester")

    room, _ = ChatRoom.objects.get_or_create(
        course=course,
        semester=sem,
        defaults={"created_by": request.user},
    )

    if not _user_can_access_room(request.user, room):
        return HttpResponseForbidden("No access")

    messages = room.messages.select_related("sender_user").order_by("-id")[:50]
    messages = reversed(list(messages))

    # Agar ajax call hai to sirf messages partial bhejo
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return render(request, "faculty/chat/_messages.html", {
            "room": room,
            "messages_initial": messages,
        })

    # Full page render (student aur faculty ke liye alag template)
    if hasattr(request.user, "student"):
        template = "students/chat/room.html"
    else:
        template = "faculty/chat/room.html"

    return render(request, template, {
        "room": room,
        "messages_initial": messages,
        "course": course,
        "semester": sem,
    })



@login_required
def api_messages(request):
    room_id = request.GET.get("room_id")
    after = request.GET.get("after", "0")

    try:
        room = ChatRoom.objects.get(pk=int(room_id))
        last_id = int(after)
    except (ChatRoom.DoesNotExist, ValueError):
        return JsonResponse({"ok": False}, status=400)

    if not _user_can_access_room(request.user, room):
        return JsonResponse({"ok": False}, status=403)

    qs = room.messages.filter(id__gt=last_id).select_related("sender_user").order_by("id")
    data = [
        {
            "id": m.id,
            "text": m.text,
            "sender": m.sender_user.username,
            "created": m.created_at.strftime("%H:%M"),
            "is_self": (m.sender_user_id == request.user.id)
        }
        for m in qs
    ]
    return JsonResponse({"ok": True, "messages": data})


@login_required
def api_send(request):
    if request.method != "POST":
        return JsonResponse({"ok": False}, status=405)

    room_id = request.POST.get("room_id")
    text = (request.POST.get("text") or "").strip()

    try:
        room = ChatRoom.objects.get(pk=int(room_id))
    except (ChatRoom.DoesNotExist, ValueError):
        return JsonResponse({"ok": False}, status=400)

    if not _user_can_access_room(request.user, room):
        return JsonResponse({"ok": False}, status=403)

    msg = Message.objects.create(room=room, sender_user=request.user, text=text)
    return JsonResponse({"ok": True, "id": msg.id})


@login_required
def clear_chat(request, room_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Invalid request"}, status=405)

    try:
        room = ChatRoom.objects.get(id=room_id)
    except ChatRoom.DoesNotExist:
        return JsonResponse({"ok": False, "error": "Room not found"})

    if not hasattr(request.user, "faculty"):
        return JsonResponse({"ok": False, "error": "Only faculty can clear chat"})

    Message.objects.filter(room=room).delete()
    return JsonResponse({"ok": True})
