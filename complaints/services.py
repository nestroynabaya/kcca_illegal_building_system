"""Business logic sitting between views and models, kept here so it stays testable and reusable."""
from datetime import timedelta
from django.utils import timezone
from .models import Complaint, ComplaintStatusHistory, ComplaintCategory

DUPLICATE_CHECK_WINDOW_HOURS = 72
DEFAULT_CATEGORY_NAME = "Illegal Building Development (General Report)"


def get_default_category():
    """
    Citizens no longer select a category on the form - every report is
    auto-classified under a single default category. Staff can still see
    and, in a future slice, reclassify it during review if needed.
    """
    category, _ = ComplaintCategory.objects.get_or_create(
        name=DEFAULT_CATEGORY_NAME,
        defaults={"description": "Auto-assigned category for all citizen-submitted reports."},
    )
    return category


def find_possible_duplicate(category, division, location_description):
    """
    Simple duplicate check: same category + division + a location description
    that closely matches an existing open complaint within the time window.
    NOTE: once latitude/longitude capture is reliable, consider switching to
    GeoDjango + PostGIS for a real distance-based check instead.
    """
    cutoff = timezone.now() - timedelta(hours=DUPLICATE_CHECK_WINDOW_HOURS)
    open_statuses = [
        Complaint.Status.SUBMITTED, Complaint.Status.ASSIGNED,
        Complaint.Status.UNDER_REVIEW, Complaint.Status.RECOMMENDATION_SUBMITTED,
        Complaint.Status.AWAITING_DIRECTOR_GO_AHEAD, Complaint.Status.ON_HOLD,
        Complaint.Status.GO_AHEAD_GIVEN, Complaint.Status.APPROVED,
    ]
    candidates = Complaint.objects.filter(
        category=category, division=division, created_at__gte=cutoff, status__in=open_statuses,
    )
    location_key = location_description.strip().lower()
    for candidate in candidates:
        if location_key and location_key in candidate.location_description.strip().lower():
            return candidate
    return None


def record_status_change(complaint, new_status, changed_by=None, notes=""):
    old_status = complaint.status
    complaint.status = new_status
    complaint.save(update_fields=["status", "updated_at"])
    ComplaintStatusHistory.objects.create(
        complaint=complaint, old_status=old_status, new_status=new_status,
        changed_by=changed_by, notes=notes,
    )


def auto_assign_to_division_planner(complaint):
    """
    The complaint is forwarded to Building Control and received by the
    Physical Planner in charge of the division it originated from -
    automatically, with no manual routing/triage step.

    If more than one Physical Planner covers a division, this picks whoever
    currently has the fewest open complaints. If nobody is assigned to that
    division yet, the complaint stays "Submitted" so it doesn't silently
    disappear.
    """
    from accounts.models import User  # local import avoids circular app-loading

    open_statuses = [
        Complaint.Status.ASSIGNED, Complaint.Status.UNDER_REVIEW,
        Complaint.Status.RECOMMENDATION_SUBMITTED, Complaint.Status.AWAITING_DIRECTOR_GO_AHEAD,
        Complaint.Status.ON_HOLD, Complaint.Status.GO_AHEAD_GIVEN, Complaint.Status.APPROVED,
    ]
    planners = User.objects.filter(role=User.Role.PHYSICAL_PLANNER, division=complaint.division, is_active=True)
    if not planners.exists():
        record_status_change(
            complaint, Complaint.Status.SUBMITTED,
            notes=f"No Physical Planner is currently assigned to {complaint.division}; awaiting staff setup."
        )
        return None

    planner = min(
        planners,
        key=lambda p: Complaint.objects.filter(assigned_officer=p, status__in=open_statuses).count(),
    )
    complaint.assigned_officer = planner
    complaint.save(update_fields=["assigned_officer"])
    record_status_change(
        complaint, Complaint.Status.ASSIGNED,
        notes=f"Auto-assigned to {planner} based on division ({complaint.division})."
    )
    return planner
