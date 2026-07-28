from django import forms
from .models import Complaint


class ComplaintForm(forms.ModelForm):
    """
    Public complaint form. No login required.
    Only division, location, description, and contact details are collected
    from the citizen - the complaint category is assigned automatically by
    the system (see complaints.services.get_default_category).
    """

    class Meta:
        model = Complaint
        fields = [
            "division", "location_description",
            "latitude", "longitude", "description",
            "citizen_name", "citizen_phone", "citizen_email",
        ]
        widgets = {
            "division": forms.Select(attrs={"class": "form-select"}),
            "location_description": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Plot 14, Kira Road, near St. Luke's Church",
            }),
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
            "description": forms.Textarea(attrs={
                "class": "form-control", "rows": 5,
                "placeholder": "Describe what you observed \u2013 what is being built, and why you believe "
                               "it is not approved or compliant.",
            }),
            "citizen_name": forms.TextInput(attrs={"class": "form-control"}),
            "citizen_phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 07XXXXXXXX"}),
            "citizen_email": forms.EmailInput(attrs={"class": "form-control"}),
        }
        labels = {
            "location_description": "Location of the issue",
            "description": "Description of the issue",
            "citizen_name": "Your name",
            "citizen_phone": "Phone number",
            "citizen_email": "Email address",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["division"].empty_label = "Select the division"
        self.fields["latitude"].required = False
        self.fields["longitude"].required = False
        # citizen_name/phone/email are required (model fields are non-blank),
        # so no need to override required here.


class ComplaintAttachmentForm(forms.Form):
    """The formal letter reporting the issue - mandatory, not optional."""
    letter = forms.FileField(
        required=True,
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
        label="Upload the formal letter reporting the issue",
        help_text="A scanned copy or photo of the signed letter is required.",
    )


class ComplaintTrackingForm(forms.Form):
    reference_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            "class": "form-control form-control-lg",
            "placeholder": "e.g. PP-2026-00001",
        }),
        label="Enter your complaint reference number",
    )
