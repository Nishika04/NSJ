import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import EmailValidator
from django.db import models


class CustomUserManager(BaseUserManager):
    """Manager for custom user model"""

    def create_user(self, email, username, password=None, **extra_fields):
        """Create and save a regular user with given email and password"""
        if not email:
            raise ValueError("The Email field must be set")
        if not username:
            raise ValueError("The Username field must be set")

        self._ensure_company(extra_fields)

        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        """Create and save a superuser"""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, username, password, **extra_fields)

    def _ensure_company(self, extra_fields):
        if extra_fields.get("company"):
            return

        from core.models import Company

        company = Company.objects.first()
        if company is None:
            company = Company.objects.create(name="NSJ Main", display_name="NSJ Main")

        extra_fields["company"] = company


class User(AbstractBaseUser, PermissionsMixin):
    """Employee login record - User model"""

    ROLE_CHOICES = [
        ("SUPER_ADMIN", "Super Admin"),
        ("ADMIN", "Admin"),
        ("EMPLOYEE", "Employee"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Tenant scoping - using string references to avoid circular imports
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="users")
    branch = models.ForeignKey(
        "core.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="users"
    )

    # User details
    name = models.TextField()  # Employee full name
    email = models.TextField(unique=True, validators=[EmailValidator()])  # Login email
    username = models.TextField(unique=True)  # Unique username
    role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default="EMPLOYEE"
    )  # Fixed to EMPLOYEE for profiles

    # Status flags
    is_active = models.BooleanField(default=True, help_text="Whether user can sign in")
    is_staff = models.BooleanField(default=False)  # Django admin access
    is_superuser = models.BooleanField(default=False)  # Django superuser

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login = models.DateTimeField(null=True, blank=True)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"  # Login with email
    REQUIRED_FIELDS = ["username", "name"]

    class Meta:
        db_table = "users"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.email})"

    def get_full_name(self):
        return self.name

    def get_short_name(self):
        return self.name.split()[0] if self.name else self.username
