from faculty.models import Faculty
from students.models import Student

def user_profile(request):
    context = {}

    if request.user.is_authenticated:
        try:
            context['faculty'] = Faculty.objects.get(user=request.user)
        except Faculty.DoesNotExist:
            context['faculty'] = None

        try:
            context['student'] = Student.objects.get(user=request.user)
        except Student.DoesNotExist:
            context['student'] = None
    else:
        context['faculty'] = None
        context['student'] = None

    return context


