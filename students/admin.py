from django.contrib import admin
from .models import Student, Ticket, TicketCategory, TicketMessage

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'enrollment_number', 'course', 'semester', 'year')

@admin.register(TicketCategory)
class TicketCategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)

# Ticket admin
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'category', 'faculty', 'status', 'course', 'semester', 'created_at')
    list_filter = ('category', 'status', 'course', 'semester')
    search_fields = ('title', 'description', 'student__username', 'faculty__name')
    readonly_fields = ('created_at', 'updated_at')

# TicketMessage admin
@admin.register(TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'sender', 'short_message', 'created_at')
    search_fields = ('ticket__title', 'sender__username', 'message')
    readonly_fields = ('created_at',)

    def short_message(self, obj):
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message
    short_message.short_description = 'Message'