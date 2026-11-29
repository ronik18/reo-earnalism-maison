"""Affirmative password-purpose gates for Django's staff password forms."""
from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm, AdminPasswordChangeForm
from django.db import transaction
from core.api import DomainError
from .password_consent import PASSWORD_PURPOSE_VERSION, validate_password_purpose_consent, record_password_purpose_consent

PASSWORD_PURPOSE_LABEL = 'I consent to this use of my password for account access and security.'


class PasswordPurposeAdminAuthenticationForm(AdminAuthenticationForm):
    password_purpose_consent = forms.BooleanField(required=True, label=PASSWORD_PURPOSE_LABEL)
    password_purpose_version = forms.CharField(required=True, initial=PASSWORD_PURPOSE_VERSION, widget=forms.HiddenInput)

    def clean(self):
        try:
            evidence = validate_password_purpose_consent(self.cleaned_data)
        except DomainError as error:
            raise forms.ValidationError(error.message, code=error.code)
        email = self._spend_sign_in_budget()
        try:
            result = super().clean()
        except forms.ValidationError:
            if email:
                from .services import record_password_failure
                record_password_failure(email)
            raise
        if email:
            from .services import remember_known_client
            remember_known_client(self.request, email)
        self.request._maison_admin_password_consent = evidence
        return result

    def _spend_sign_in_budget(self):
        """Admin sign-in shares member sign-in's limits (security finding F1):
        30 per client IP per hour, the contract's email+IP budget, and the
        account-wide guess guard. Runs only when Django would call authenticate()."""
        username = self.cleaned_data.get('username')
        if username is None or not self.cleaned_data.get('password'):
            return None
        from core.rate_limits import _client_ip, _operations
        from .models import normalize_email_address
        from .services import check_rate, guard_password_attempt
        email = normalize_email_address(username)
        try:
            ip = _client_ip(self.request)
            if ip is None:
                raise DomainError('client_context_unavailable', 'A validated client network identity is required. Please retry.', 503)
            check_rate('public_authentication_ip', ip, 30, 3600)
            policy = next((p for _, _, name, p in _operations() if name == 'authentication'), {'requests': 5, 'window_seconds': 900})
            check_rate('public_authentication_identity', email + ':ip:' + ip, policy['requests'], policy['window_seconds'])
            guard_password_attempt(self.request, email)
        except DomainError as error:
            raise forms.ValidationError(error.message, code=error.code)
        return email


class PasswordPurposeAdminPasswordChangeForm(AdminPasswordChangeForm):
    password_purpose_consent = forms.BooleanField(required=True, label=PASSWORD_PURPOSE_LABEL)
    password_purpose_version = forms.CharField(required=True, initial=PASSWORD_PURPOSE_VERSION, widget=forms.HiddenInput)

    def clean_old_password(self):
        # Django validates old_password before Form.clean; gate first here so
        # an absent/stale purpose choice never invokes password verification.
        try:
            self.password_purpose_evidence = validate_password_purpose_consent({
                'password_purpose_consent': self.fields['password_purpose_consent'].clean(self.data.get('password_purpose_consent')),
                'password_purpose_version': self.data.get('password_purpose_version'),
            })
        except DomainError as error:
            raise forms.ValidationError(error.message, code=error.code)
        return super().clean_old_password()

    def save(self, commit=True):
        with transaction.atomic():
            user = super().save(commit=commit)
            if commit:
                record_password_purpose_consent(user, 'password_change', self.password_purpose_evidence)
            return user
