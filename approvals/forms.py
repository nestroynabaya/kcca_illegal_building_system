from django import forms
from accounts.models import HierarchyRecipient
from .models import DirectorGoAheadRequest, ApprovalAction


class SendToDirectorForm(forms.Form):
    """Supervisor sends the complaint + Planner's recommendation to the Director for a go-ahead."""
    cc_recipients = forms.ModelMultipleChoiceField(
        queryset=HierarchyRecipient.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Also CC (optional, FYI only \u2013 no action required from them)",
    )
    sent_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Optional note to the Director."}),
        label="Note to the Director (optional)",
    )


class DirectorDecisionForm(forms.ModelForm):
    class Meta:
        model = DirectorGoAheadRequest
        fields = ["decision", "decision_comments"]
        widgets = {
            "decision": forms.Select(attrs={"class": "form-select"}),
            "decision_comments": forms.Textarea(attrs={
                "class": "form-control", "rows": 3,
                "placeholder": "Optional \u2013 required if putting on hold, so the Supervisor knows why.",
            }),
        }
        labels = {"decision": "Your decision", "decision_comments": "Comments"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["decision"].choices = [
            (DirectorGoAheadRequest.Decision.GO_AHEAD, "Give Go-Ahead"),
            (DirectorGoAheadRequest.Decision.HOLD, "Put on Hold"),
        ]
        self.fields["decision_comments"].required = False

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("decision") == DirectorGoAheadRequest.Decision.HOLD and not cleaned_data.get("decision_comments"):
            self.add_error("decision_comments", "Please explain why this is on hold, so the Supervisor knows what to address.")
        return cleaned_data


class ApprovalDecisionForm(forms.ModelForm):
    class Meta:
        model = ApprovalAction
        fields = ["decision", "comments", "citizen_message"]
        widgets = {
            "decision": forms.Select(attrs={"class": "form-select"}),
            "comments": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Optional internal comments."}),
            "citizen_message": forms.Textarea(attrs={
                "class": "form-control", "rows": 3,
                "placeholder": "Optional - shown to the citizen when they track this complaint, e.g. \u201cA stop-work order has been issued and the site will be inspected for compliance.\u201d",
            }),
        }
        labels = {"citizen_message": "Message for the citizen (optional) \u2013 how was this resolved?"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["comments"].required = False
        self.fields["citizen_message"].required = False
