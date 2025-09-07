from django import forms
from .models import Student, Ticket, TicketCategory, TicketMessage, Faculty
from academics.models import Course

class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'full_name',
            'email',
            'phone',
            'gender',
            'date_of_birth',
            'address',
            'profile_image',
            'course',
            'enrollment_number',
            'year',
            'section',
            'semester'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['title', 'description', 'category', 'target_student', 'faculty', 'course', 'semester']

    def __init__(self, *args, **kwargs):
        student = kwargs.pop('student', None)
        super().__init__(*args, **kwargs)

        # Category
        self.fields['category'].queryset = TicketCategory.objects.all()

        # Target Student dropdown
        self.fields['target_student'].queryset = Student.objects.exclude(id=student.id) if student else Student.objects.all()
        self.fields['target_student'].required = False

        # Faculty dropdown
        self.fields['faculty'].queryset = Faculty.objects.all()
        self.fields['faculty'].required = False

        # Course and semester prefill
        if student:
            if student.course:
                self.fields['course'].queryset = Course.objects.filter(id=student.course.id)
                self.fields['course'].initial = student.course
            else:
                self.fields['course'].queryset = Course.objects.all()
            self.fields['semester'].initial = student.semester
        else:
            self.fields['course'].queryset = Course.objects.all()

class TicketMessageForm(forms.ModelForm):
    class Meta:
        model = TicketMessage
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Type your reply here...'}),
        }
