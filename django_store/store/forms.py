from pathlib import Path

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from PIL import Image, UnidentifiedImageError

from .models import AccountProfile, ContactMessage, Order, Product


MAX_AVATAR_SIZE = 20 * 1024 * 1024
AVATAR_IMAGE_FORMATS = {
    ".jpg": {"JPEG"},
    ".jpeg": {"JPEG"},
    ".png": {"PNG"},
    ".gif": {"GIF"},
    ".webp": {"WEBP"},
}
AVATAR_VIDEO_EXTENSIONS = {".mp4", ".webm"}


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="Email")

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Username"
        self.fields["username"].help_text = "Gunakan minimal 5 karakter."
        self.fields["password1"].label = "Kata sandi"
        self.fields["password1"].help_text = (
            "Minimal 8 karakter. Hindari kata sandi umum atau yang mirip dengan username."
        )
        self.fields["password2"].label = "Ulangi kata sandi"
        self.fields["password2"].help_text = "Masukkan kata sandi yang sama untuk konfirmasi."

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if len(username) < 5:
            raise forms.ValidationError("Username harus terdiri dari minimal 5 karakter.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Email sudah terdaftar.")
        return email


class CheckoutForm(forms.Form):
    address = forms.CharField(
        label="Alamat lengkap",
        min_length=5,
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    payment_method = forms.ChoiceField(choices=Order.PaymentMethod.choices, label="Metode pembayaran")


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("name", "price", "stock", "category", "description", "image")


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("subject", "message")


class AccountForm(forms.ModelForm):
    avatar = forms.FileField(
        required=False,
        label="Foto atau video profil",
        help_text="JPG, PNG, GIF, WebP, MP4, atau WebM; ukuran maksimal 20 MB.",
        widget=forms.FileInput(
            attrs={
                "accept": "image/jpeg,image/png,image/gif,image/webp,video/mp4,video/webm",
                "data-avatar-crop-input": "",
            }
        ),
    )
    avatar_video_left = forms.DecimalField(
        required=False,
        min_value=-1000,
        max_value=0,
        widget=forms.HiddenInput(),
    )
    avatar_video_top = forms.DecimalField(
        required=False,
        min_value=-1000,
        max_value=0,
        widget=forms.HiddenInput(),
    )
    avatar_video_width = forms.DecimalField(
        required=False,
        min_value=1,
        max_value=2000,
        widget=forms.HiddenInput(),
    )
    avatar_video_height = forms.DecimalField(
        required=False,
        min_value=1,
        max_value=2000,
        widget=forms.HiddenInput(),
    )
    full_name = forms.CharField(required=False, max_length=150, label="Nama lengkap")
    phone_number = forms.CharField(required=False, max_length=32, label="Nomor telepon")
    address = forms.CharField(
        required=False,
        label="Alamat",
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    city = forms.CharField(required=False, max_length=100, label="Kota")
    birth_date = forms.DateField(
        required=False,
        label="Tanggal lahir",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if len(username) < 5:
            raise forms.ValidationError("Username harus terdiri dari minimal 5 karakter.")
        if User.objects.exclude(pk=self.instance.pk).filter(username__iexact=username).exists():
            raise forms.ValidationError("Username sudah digunakan.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.exclude(pk=self.instance.pk).filter(email__iexact=email).exists():
            raise forms.ValidationError("Email sudah terdaftar.")
        return email

    def clean_avatar(self):
        uploaded = self.cleaned_data.get("avatar")
        if not uploaded or not self.files.get(self.add_prefix("avatar")):
            return uploaded
        if uploaded.size > MAX_AVATAR_SIZE:
            raise forms.ValidationError("Ukuran foto atau video profil maksimal 20 MB.")

        extension = Path(uploaded.name).suffix.lower()
        if extension in AVATAR_IMAGE_FORMATS:
            try:
                with Image.open(uploaded) as image:
                    if image.format not in AVATAR_IMAGE_FORMATS[extension]:
                        raise forms.ValidationError("Format file foto tidak sesuai.")
                    image.verify()
            except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
                raise forms.ValidationError("File foto tidak valid.") from error
            uploaded.seek(0)
        elif extension in AVATAR_VIDEO_EXTENSIONS:
            header = uploaded.read(12)
            uploaded.seek(0)
            is_mp4 = extension == ".mp4" and header[4:8] == b"ftyp"
            is_webm = extension == ".webm" and header.startswith(b"\x1a\x45\xdf\xa3")
            if not (is_mp4 or is_webm):
                raise forms.ValidationError("File video MP4 atau WebM tidak valid.")
        else:
            raise forms.ValidationError(
                "Gunakan foto JPG, PNG, GIF, WebP atau video MP4, WebM."
            )
        return uploaded

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile, _ = AccountProfile.objects.get_or_create(user=user)
            profile.full_name = self.cleaned_data["full_name"]
            profile.phone_number = self.cleaned_data["phone_number"]
            profile.address = self.cleaned_data["address"]
            profile.city = self.cleaned_data["city"]
            profile.birth_date = self.cleaned_data["birth_date"]
            avatar = self.cleaned_data.get("avatar")
            if avatar:
                profile.avatar = avatar
            for field_name in (
                "avatar_video_left",
                "avatar_video_top",
                "avatar_video_width",
                "avatar_video_height",
            ):
                value = self.cleaned_data.get(field_name)
                if value is not None:
                    setattr(profile, field_name, value)
            profile.save()
        return user
