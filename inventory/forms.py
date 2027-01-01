from django import forms
from django.core.validators import MinValueValidator

from inventory.admin_create import CATEGORIES
from inventory.payloads import EMI_MONTHS


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        if not data:
            return []

        files = data if isinstance(data, (list, tuple)) else [data]

        return [
            super(MultipleFileField, self).clean(file, initial)
            for file in files
        ]


class ProductEditForm(forms.Form):
    category = forms.ChoiceField(choices=[("", "Select category")] + [
        (category, category) for category in CATEGORIES
    ])

    brand = forms.CharField(max_length=150)
    model = forms.CharField(max_length=255)
    description = forms.CharField(required=False, widget=forms.Textarea)

    color = forms.CharField(required=False, max_length=150)
    processor = forms.CharField(required=False, max_length=255)
    rearcamera = forms.CharField(required=False, max_length=255)
    frontcamera = forms.CharField(required=False, max_length=255)
    display = forms.CharField(required=False, max_length=255)
    battery = forms.CharField(required=False, max_length=255)

    ram1 = forms.CharField(required=False, max_length=100)
    ram1mrp = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    ram1khalifa = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    ram2 = forms.CharField(required=False, max_length=100)
    ram2mrp = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    ram2khalifa = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    ram3 = forms.CharField(required=False, max_length=100)
    ram3mrp = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    ram3khalifa = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    simple_mrp = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    simple_price = forms.DecimalField(required=False, max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    instantterms = forms.CharField(required=False, max_length=1000)
    cashbackterms = forms.CharField(required=False, max_length=1000)
    emi = forms.ChoiceField(choices=[("yes", "Yes"), ("no", "No")])

    photo = MultipleFileField(required=False)

    def __init__(self, *args, existing_photo_keys=(), **kwargs):
        super().__init__(*args, **kwargs)

        for months in EMI_MONTHS:
            self.fields[f"{months}mi"] = forms.CharField(required=False, max_length=255)
            self.fields[f"{months}memi"] = forms.DecimalField(
                required=False,
                max_digits=12,
                decimal_places=2,
                validators=[MinValueValidator(0)],
            )

        for photo_key in existing_photo_keys:
            self.fields[f"remove_{photo_key}"] = forms.BooleanField(
                required=False,
            )

    def clean_brand(self):
        brand = self.cleaned_data["brand"].strip()
        if not brand:
            raise forms.ValidationError("Brand is required.")
        return brand

    def clean_model(self):
        model = self.cleaned_data["model"].strip()
        if not model:
            raise forms.ValidationError("Model is required.")
        return model

    def clean(self):
        cleaned_data = super().clean()

        if cleaned_data.get("emi") == "no":
            for months in EMI_MONTHS:
                cleaned_data[f"{months}mi"] = ""
                cleaned_data[f"{months}memi"] = None

        return cleaned_data
