from django.conf import settings
from django.db import models
from complaints.models import Complaint


class InspectionReport(models.Model):
    """The Physical Planner's review + suggested way forward."""

    class Recommendation(models.TextChoices):
        CLOSE_NO_ACTION = "close_no_action", "Close - No Action Needed"
        ISSUE_WARNING = "issue_warning", "Issue Warning Notice"
        INITIATE_ENFORCEMENT = "initiate_enforcement", "Initiate Enforcement Procedures"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="inspection_reports")
    officer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inspection_reports")

    findings = models.TextField()
    recommendation = models.CharField(max_length=30, choices=Recommendation.choices)
    recommendation_notes = models.TextField(blank=True)

    site_visit_date = models.DateField(null=True, blank=True, help_text="Optional - fill in if a site visit was conducted.")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"Inspection report for {self.complaint.reference_number} by {self.officer}"
