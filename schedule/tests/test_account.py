from django.core import mail
from django.contrib.auth import get_user_model
from django.test import TestCase


class AccountTests(TestCase):
    def test_home_requires_login(self):
        self.assertRedirects(self.client.get("/"), "/accounts/login/?next=/")

    def test_signup_sends_confirmation(self):
        self.assertEqual(self.client.get("/accounts/signup/").status_code, 200)
        response = self.client.post(
            "/accounts/signup/",
            {
                "username": "sample",
                "email": "sample@example.com",
                "password1": "a-test-Password-9137",
                "password2": "a-test-Password-9137",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_home_after_login(self):
        user = get_user_model().objects.create_user("sample", "sample@example.com")
        self.client.force_login(user)
        self.assertTemplateUsed(self.client.get("/"), "schedule/index.html")
