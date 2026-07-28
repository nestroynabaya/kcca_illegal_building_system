from django.contrib import admin
from .models import ComplaintCategory, Complaint, Attachment, ComplaintStatusHistory


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


class StatusHistoryInline(admin.TabularInline):
    model = ComplaintStatusHistory
    extra = 0
    readonly_fields = ("old_status", "new_status", "changed_by", "changed_at", "notes")
    can_delete = False


@admin.register(ComplaintCategory)
class ComplaintCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("reference_number", "category", "division", "status", "assigned_officer", "created_at")
    list_filter = ("status", "division", "category")
    search_fields = ("reference_number", "citizen_phone", "citizen_email", "location_description")
    readonly_fields = ("reference_number", "created_at", "updated_at")
    inlines = [AttachmentInline, StatusHistoryInline]
