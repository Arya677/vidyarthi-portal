from django import forms  
from django.db.models import Q
from academics.models import Course, Subject, Assignment, TeacherCourseAssignment
from .models import Faculty, FacultyCourseAssignment, TimeTableEntry, StudentMessage, CourseAnnouncement


class AttendanceSelectionForm(forms.Form):
    course = forms.ChoiceField(choices=[])    
    semester = forms.ChoiceField(choices=[])

    def __init__(self, *args, **kwargs):
        faculty = kwargs.pop('faculty')
        super().__init__(*args, **kwargs)

        todays_classes = TimeTableEntry.objects.filter(assigned_teacher=faculty)
        courses = todays_classes.values_list('course__id', 'course__name').distinct()
        semesters = todays_classes.values_list('semester', 'semester').distinct()

        self.fields['course'].choices = [(c[0], c[1]) for c in courses]
        self.fields['semester'].choices = [(s[0], s[0]) for s in semesters]



class TimeTableEntryForm(forms.ModelForm):
    class Meta:
        model = TimeTableEntry
        fields = [
            'course',
            'semester',
            'subject',
            'day',
            'period_number',
            'assigned_teacher'
        ]
        widgets = {
            'course': forms.Select(attrs={'class': 'form-select'}),
            'semester': forms.NumberInput(attrs={'class': 'form-control'}),
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'day': forms.Select(attrs={'class': 'form-select'}),
            'period_number': forms.NumberInput(attrs={'class': 'form-control'}),
            'assigned_teacher': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        faculty = kwargs.pop('faculty', None)   # 👈 faculty pop karo
        super().__init__(*args, **kwargs)

        course = None
        semester = None

        # agar instance already hai (edit mode)
        if self.instance and self.instance.pk:
            course = self.instance.course
            semester = self.instance.semester
        else:
            course = kwargs.get('initial', {}).get('course')
            semester = kwargs.get('initial', {}).get('semester')

        # ✅ Subject filter: sirf course + semester ke hi subjects dikhao
        if course and semester:
            self.fields['subject'].queryset = Subject.objects.filter(
                course=course,
                semester=semester
            ).distinct()

        # ✅ Faculty filter
        if course and semester:
            allowed_faculties = Faculty.objects.filter(
                course_faculties__course=course,
                course_faculties__semester=semester
            ).distinct()

            if self.instance and self.instance.pk and self.instance.assigned_teacher:
                # Edit mode me already assigned teacher bhi allow
                allowed_faculties = Faculty.objects.filter(
                    Q(pk=self.instance.assigned_teacher.pk) |
                    Q(id__in=allowed_faculties.values_list("id", flat=True))
                ).distinct()

            self.fields['assigned_teacher'].queryset = allowed_faculties
        else:
            self.fields['assigned_teacher'].queryset = Faculty.objects.all()

    # ✅ Conflict validation
    def clean(self):
        cleaned_data = super().clean()
        teacher = cleaned_data.get("assigned_teacher")
        day = cleaned_data.get("day")
        period = cleaned_data.get("period_number")

        if teacher and day and period:
            conflict = TimeTableEntry.objects.filter(
                assigned_teacher=teacher,
                day=day,
                period_number=period
            )
            # agar edit mode hai to apna hi record ignore karna
            if self.instance.pk:
                conflict = conflict.exclude(pk=self.instance.pk)

            if conflict.exists():
                raise forms.ValidationError(
                    f"{teacher} is already assigned on {day}, period {period}. "
                    f"Please choose another period."
                )

        return cleaned_data
    
class StudentMessageForm(forms.ModelForm):
    class Meta:
        model = StudentMessage
        fields = ['subject', 'message', 'attachment']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'subject': forms.Select(attrs={'class': 'form-select'}),
        }
        
        
class CourseAnnouncementForm(forms.ModelForm):
    class Meta:
        model = CourseAnnouncement
        fields = ['course', 'semester', 'title', 'content', 'pdf_file', 'category']

    def __init__(self, *args, **kwargs):
        faculty = kwargs.pop('faculty', None)
        super().__init__(*args, **kwargs)

        if faculty:
            # yaha TeacherCourseAssignment use karo (jo aapke view me hai)
            assigned_courses = TeacherCourseAssignment.objects.filter(
                teacher=faculty
            ).values_list('course', flat=True)

            self.fields['course'].queryset = Course.objects.filter(id__in=assigned_courses)

            if self.fields['course'].queryset.count() == 1:
                self.fields['course'].initial = self.fields['course'].queryset.first()
                self.fields['course'].disabled = True


            
class AssignmentUploadForm(forms.ModelForm):
    course = forms.ModelChoiceField(queryset=Course.objects.none(), required=True, label="Course")
    semester = forms.ChoiceField(choices=[], required=True, label="Semester")

    class Meta:
        model = Assignment
        fields = ['course', 'semester', 'subject', 'title', 'description', 'pdf', 'due_date']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, faculty=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.faculty = faculty

        # Faculty ke timetable se courses
        course_ids = (
            TimeTableEntry.objects
            .filter(assigned_teacher=faculty)
            .values_list('course_id', flat=True)
            .distinct()
        )
        self.fields['course'].queryset = Course.objects.filter(id__in=course_ids)

        # Semesters list (distinct)
        semesters = (
            TimeTableEntry.objects
            .filter(assigned_teacher=faculty)
            .values_list('semester', flat=True)
            .distinct()
        )
        self.fields['semester'].choices = [('', 'Select semester')] + [
            (s, f"Semester {s}") for s in sorted(set(semesters))
        ]

        # Subject default empty
        self.fields['subject'].queryset = Subject.objects.none()

        # Form data se filter apply
        data = self.data or self.initial
        course_id = data.get('course') or data.get('course_id')
        semester = data.get('semester')

        try:
            if course_id and semester:
                course_id = int(course_id)
                semester = int(semester)
                subjects = Subject.objects.filter(
                    timetableentry__assigned_teacher=faculty,
                    timetableentry__course_id=course_id,
                    timetableentry__semester=semester
                ).distinct()
                self.fields['subject'].queryset = subjects

                print("DEBUG -> Subjects Found:", list(subjects.values_list("id", "name")))
            else:
                print("DEBUG -> No course/semester selected, so subject empty")
        except (ValueError, TypeError):
            print("DEBUG -> Invalid course/semester provided")

    def save(self, commit=True):
        """
        assignment_no backend-se assign karo: 1,2,3... per (uploaded_by, course, semester, subject)
        """
        obj = super().save(commit=False)

        if self.faculty and not obj.uploaded_by_id:
            obj.uploaded_by = self.faculty

        last_no = Assignment.objects.filter(
            uploaded_by=obj.uploaded_by,
            course=obj.course,
            semester=obj.semester,
            subject=obj.subject
        ).count()
        obj.assignment_no = last_no + 1

        if commit:
            obj.save()
        return obj
