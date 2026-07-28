from django.contrib import admin
from .models import InspectionReport


@admin.register(InspectionReport)
class InspectionReportAdmin(admin.ModelAdmin):
    list_display = ("complaint", "officer", "recommendation", "site_visit_date", "submitted_at")
    list_filter = ("recommendation",)
    search_fields = ("complaint__reference_number",)
