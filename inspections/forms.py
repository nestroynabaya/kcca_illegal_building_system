from django import forms
from .models import InspectionReport


class InspectionReportForm(forms.ModelForm):
    class Meta:
        model = InspectionReport
        fields = ["findings", "recommendation", "recommendation_notes", "site_visit_date"]
        widgets = {
            "findings": forms.Textarea(attrs={
                "class": "form-control", "rows": 4,
                "placeholder": "What did you find? Is the development approved, non-compliant, or something else?",
            }),
            "recommendation": forms.Select(attrs={"class": "form-select"}),
            "recommendation_notes": forms.Textarea(attrs={
                "class": "form-control", "rows": 3,
                "placeholder": "Any further detail to support your recommendation.",
            }),
            "site_visit_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }
        labels = {
            "findings": "Your findings",
            "recommendation": "Suggested way forward",
            "recommendation_notes": "Additional notes",
            "site_visit_date": "Site visit date (optional)",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["site_visit_date"].required = False
        self.fields["recommendation_notes"].required = False
