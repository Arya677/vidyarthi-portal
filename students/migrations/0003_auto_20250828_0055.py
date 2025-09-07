from django.db import migrations

def fix_semester_zero(apps, schema_editor):
    Student = apps.get_model("students", "Student")
    # सभी students जिनका semester = 0 है, उन्हें 1 कर देंगे
    Student.objects.filter(semester=0).update(semester=1)

class Migration(migrations.Migration):

    dependencies = [
        ('students', '0002_remove_student_branch_student_is_verified'),
    ]

    operations = [
        migrations.RunPython(fix_semester_zero),
    ]
