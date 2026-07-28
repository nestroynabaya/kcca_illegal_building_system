import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ksirs_config.settings")
django.setup()

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from complaints.models import Complaint
from complaints.services import DEFAULT_CATEGORY_NAME
from accounts.models import Division, HierarchyRecipient
from inspections.models import InspectionReport
from approvals.models import ApprovalAction, DirectorGoAheadRequest

client = Client()
central = Division.objects.get(name="Central")


def make_letter(name="letter.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4 fake letter content", content_type="application/pdf")


print("=== 1. Landing page ===")
resp = client.get("/")
assert resp.status_code == 200
print("OK")

print("\n=== 2. GET complaint form ===")
resp = client.get("/report/")
assert resp.status_code == 200
body = resp.content.decode()
assert "Type of issue" not in body  # category field removed
assert "formal letter" in body.lower()
print("OK - no category field shown; letter upload field present.")

print("\n=== 3. POST with missing description AND missing letter -> both inline errors ===")
resp = client.post("/report/", {
    "division": central.id,
    "location_description": "Plot 14, Kira Road",
    "description": "",
    "citizen_name": "Jane Namuli", "citizen_phone": "0771234567", "citizen_email": "jane@example.com",
})
assert resp.status_code == 200
body = resp.content.decode()
assert "This field is required" in body
print("Inline validation errors correctly shown (missing description + missing letter).")

print("\n=== 3b. POST with missing contact details -> inline errors ===")
resp = client.post("/report/", {
    "division": central.id,
    "location_description": "Plot 14, Kira Road",
    "description": "A 3-storey building with no visible approval notice.",
    "citizen_name": "", "citizen_phone": "", "citizen_email": "",
    "letter": make_letter(),
})
assert resp.status_code == 200
assert "This field is required" in resp.content.decode()
print("OK - contact details are enforced as required, not optional.")

print("\n=== 4. POST a fully valid complaint (with letter + contact info) ===")
resp = client.post("/report/", {
    "division": central.id,
    "location_description": "Plot 14, Kira Road",
    "description": "A 3-storey building is being constructed with no visible KCCA approval notice.",
    "citizen_name": "Jane Namuli", "citizen_phone": "0771234567", "citizen_email": "jane@example.com",
    "letter": make_letter(),
}, follow=True)
assert resp.status_code == 200

complaint = Complaint.objects.latest("created_at")
print("Created:", complaint.reference_number, "| status:", complaint.status, "| assigned to:", complaint.assigned_officer)
assert complaint.status == Complaint.Status.ASSIGNED
assert complaint.assigned_officer.username == "planner_central"
assert complaint.category.name == DEFAULT_CATEGORY_NAME
print("Auto-assignment confirmed; category auto-assigned behind the scenes (not asked of citizen).")

assert complaint.attachments.filter(attachment_type="formal_letter").exists()
print("OK - formal letter attachment stored.")

print("\n=== 5. Confirmation page shows reference number ===")
assert complaint.reference_number in resp.content.decode()
print("OK")

print("\n=== 6. Physical Planner logs in, sees full details including the letter, submits a recommendation ===")
assert client.login(username="planner_central", password="ksirs-demo-2026")
resp = client.get(f"/staff/inspections/review/{complaint.pk}/")
assert "Formal Letter" in resp.content.decode()
print("OK - Planner can see the letter attachment.")

resp = client.post(f"/staff/inspections/review/{complaint.pk}/", {
    "findings": "Site visited. No approval signage; foundation already at 2nd floor level.",
    "recommendation": InspectionReport.Recommendation.INITIATE_ENFORCEMENT,
    "recommendation_notes": "Recommend a stop-work order.",
    "site_visit_date": "2026-07-20",
})
assert resp.status_code == 302
complaint.refresh_from_db()
assert complaint.status == Complaint.Status.RECOMMENDATION_SUBMITTED
client.logout()

print("\n=== 7. Supervisor sees full complaint details (incl. letter) before sending to Director ===")
assert client.login(username="supervisor1", password="ksirs-demo-2026")
resp = client.get(f"/staff/approvals/supervisor/send-to-director/{complaint.pk}/")
assert "Formal Letter" in resp.content.decode()
assert "Jane Namuli" in resp.content.decode()
print("OK - Supervisor sees the letter and citizen's contact details.")

recipients = list(HierarchyRecipient.objects.filter(is_active=True))
resp = client.post(f"/staff/approvals/supervisor/send-to-director/{complaint.pk}/", {
    "cc_recipients": [r.pk for r in recipients], "sent_notes": "Please review.",
})
assert resp.status_code == 302
complaint.refresh_from_db()
assert complaint.status == Complaint.Status.AWAITING_DIRECTOR_GO_AHEAD
go_ahead_req = complaint.go_ahead_requests.first()
client.logout()

print("\n=== 8. Director sees full complaint details (incl. letter) and gives Go-Ahead ===")
assert client.login(username="director1", password="ksirs-demo-2026")
resp = client.get(f"/staff/approvals/director/decide/{go_ahead_req.pk}/")
assert "Formal Letter" in resp.content.decode()
print("OK - Director sees the letter too.")

resp = client.post(f"/staff/approvals/director/decide/{go_ahead_req.pk}/", {
    "decision": DirectorGoAheadRequest.Decision.GO_AHEAD,
    "decision_comments": "Agreed, proceed.",
})
assert resp.status_code == 302
complaint.refresh_from_db()
assert complaint.status == Complaint.Status.GO_AHEAD_GIVEN
client.logout()

print("\n=== 9. Supervisor gives final approval WITH an optional citizen-facing resolution message ===")
assert client.login(username="supervisor1", password="ksirs-demo-2026")
resolution_text = "A stop-work order has been issued and the site will be re-inspected for compliance."
resp = client.post(f"/staff/approvals/supervisor/approve/{complaint.pk}/", {
    "decision": ApprovalAction.Decision.APPROVED,
    "comments": "Internal note: escalate if construction continues.",
    "citizen_message": resolution_text,
})
assert resp.status_code == 302
complaint.refresh_from_db()
assert complaint.status == Complaint.Status.RESOLVED
action = complaint.approval_actions.first()
assert action.citizen_message == resolution_text
print("OK - resolved, citizen-facing message stored:", action.citizen_message)

sms_notifications = complaint.notifications.filter(channel="sms")
assert any(resolution_text in n.message for n in sms_notifications)
print("OK - resolution message included in the citizen SMS notification.")

print("\n=== 10. Citizen tracks the resolved complaint and sees the resolution message ===")
resp = client.get("/track/", {"reference_number": complaint.reference_number})
body = resp.content.decode()
assert "Resolved" in body
assert resolution_text in body
print("OK - citizen sees 'Resolved' status plus how it was solved.")

print("\n=== 11. Full audit trail recorded ===")
history = list(complaint.status_history.values_list("new_status", flat=True))
print("Status history:", history)
assert history == [
    "submitted", "assigned", "under_review", "recommendation_submitted",
    "awaiting_go_ahead", "go_ahead_given", "approved", "resolved",
]
print("OK - full accountability trail present.")

print("\n\nALL SMOKE TESTS PASSED (reduced citizen form + required letter/contact + full staff visibility + resolution message)")
