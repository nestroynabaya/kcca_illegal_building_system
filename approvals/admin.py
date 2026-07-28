from django.contrib import admin
from .models import DirectorGoAheadRequest, ApprovalAction


@admin.register(DirectorGoAheadRequest)
class DirectorGoAheadRequestAdmin(admin.ModelAdmin):
    list_display = ("complaint", "sent_by", "sent_at", "decision", "decided_by", "decided_at")
    list_filter = ("decision",)
    filter_horizontal = ("cc_recipients",)
    readonly_fields = ("sent_at",)


@admin.register(ApprovalAction)
class ApprovalActionAdmin(admin.ModelAdmin):
    list_display = ("complaint", "approver", "decision", "decided_at")
    list_filter = ("decision",)
