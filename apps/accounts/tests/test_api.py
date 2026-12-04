from unittest.mock import patch

from django.core import mail
from django.urls import reverse
from rest_framework.test import APITestCase

from apps.accounts.models import User


PASSWORD = "S0mething-Strong!42"


class SignupEndpointTests(APITestCase):
    def setUp(self):
        patcher = patch("apps.accounts.throttles._check_rate_limit", return_value=(True, 0))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_signup_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "full_name": "Test User",
                "email": "test@example.com",
                "country": "NG",
                "password": PASSWORD,
                "confirm_password": "Different-Password-99",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("confirm_password", response.data)
        self.assertEqual(User.objects.count(), 0)

    @patch("apps.accounts.views.signup_service")
    def test_signup_normalizes_email(self, signup_service):
        signup_service.return_value = {"message": "Check your email.", "magic_link": None}
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "full_name": "Test User",
                "email": " TEST@EXAMPLE.COM ",
                "country": "NG",
                "password": PASSWORD,
                "confirm_password": PASSWORD,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(signup_service.call_args.kwargs["email"], "test@example.com")

    def test_signup_rejects_invalid_country(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "full_name": "Test User",
                "email": "test@example.com",
                "country": "MOON",
                "password": PASSWORD,
                "confirm_password": PASSWORD,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class AuthenticationEndpointTests(APITestCase):
    def setUp(self):
        patcher = patch("apps.accounts.throttles._check_rate_limit", return_value=(True, 0))
        patcher.start()
        self.addCleanup(patcher.stop)

    @patch("apps.accounts.views.login_service")
    def test_login_normalizes_email(self, login_service):
        login_service.return_value = {
            "message": "If an account exists, a magic link has been sent.",
            "magic_link": None,
        }
        response = self.client.post(
            reverse("accounts:login"),
            {"email": " TEST@EXAMPLE.COM "},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(login_service.call_args.kwargs["email"], "test@example.com")

    @patch("apps.accounts.views.verify_service", side_effect=ValueError("Invalid token."))
    def test_verify_rejects_invalid_magic_link(self, verify_service):
        response = self.client.post(
            reverse("accounts:verify"),
            {"token": "invalid-token"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["detail"], "Invalid token.")

    def test_profile_requires_authentication(self):
        self.assertEqual(self.client.get(reverse("accounts:me")).status_code, 401)

    def test_unverified_user_cannot_access_profile(self):
        user = User.objects.create_user(
            email="unverified@example.com",
            full_name="Unverified User",
            password=PASSWORD,
            is_verified=False,
        )
        self.client.force_authenticate(user=user)
        self.assertEqual(self.client.get(reverse("accounts:me")).status_code, 403)

    def test_verified_user_can_access_profile(self):
        user = User.objects.create_user(
            email="verified@example.com",
            full_name="Verified User",
            password=PASSWORD,
            country="NG",
            is_verified=True,
        )
        self.client.force_authenticate(user=user)
        response = self.client.get(reverse("accounts:me"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], user.email)
        self.assertEqual(response.data["country"], "NG")


class ContactEndpointTests(APITestCase):
    def test_contact_requires_required_fields(self):
        response = self.client.post(
            reverse("accounts:contact-message"),
            {"name": "Test", "email": "test@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(len(mail.outbox), 0)

    def test_contact_rejects_malformed_email(self):
        response = self.client.post(
            reverse("accounts:contact-message"),
            {"name": "Test", "email": "not-an-email", "message": "Hello"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_contact_sends_message_with_reply_to(self):
        response = self.client.post(
            reverse("accounts:contact-message"),
            {
                "name": "Test User",
                "email": "customer@example.com",
                "message": "I need help with my campaign.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, ["customer@example.com"])
        self.assertIn("Test User", mail.outbox[0].body)
