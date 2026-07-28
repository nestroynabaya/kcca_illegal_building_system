from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Division, HierarchyRecipient


@admin.register(Division)
class DivisionAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(HierarchyRecipient)
class HierarchyRecipientAdmin(admin.ModelAdmin):
    list_display = ("name", "title", "email", "order", "is_active")
    list_editable = ("order", "is_active")


@admin.register(User)
class KsirsUserAdmin(UserAdmin):
    list_display = ("username", "get_full_name", "role", "division", "is_active")
    list_filter = ("role", "division", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("Illegal Building Complaint System role", {"fields": ("role", "division", "phone_number")}),
    )
