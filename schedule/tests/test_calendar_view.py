from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from schedule.models import Calendar, CalendarPermission


class CalendarDetailViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
        )

        cls.member = User.objects.create_user(
            username="member",
            email="member@example.com",
        )

        cls.outsider = User.objects.create_user(
            username="outsider",
            email="outsider@example.com",
        )

        cls.calendar = Calendar.objects.create(
            user=cls.owner,
            name="テストカレンダー",
        )

        cls.url = reverse(
            "schedule:calendar",
            kwargs={"pk": cls.calendar.pk},
        )

    def test_owner_can_view_calendar(self):
        """所有者はカレンダー詳細画面を閲覧できる。"""
        self.client.force_login(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "schedule/calendar.html")
        self.assertEqual(response.context["calendar"], self.calendar)
        self.assertIs(response.context["is_owner"], True)
        self.assertIs(response.context["can_edit_event"], True)
        self.assertIs(response.context["can_post_chat"], True)
        self.assertIn("calendar_permissions", response.context)

    def test_outsider_cannot_view_calendar(self):
        """非共有ユーザーには404を返す。"""
        self.client.force_login(self.outsider)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_nonexistent_calendar_returns_404(self):
        """存在しないカレンダーには404を返す。"""
        self.client.force_login(self.owner)

        url = reverse(
            "schedule:calendar",
            kwargs={"pk": self.calendar.pk + 1},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_anonymous_user_redirects_to_login(self):
        """未ログインユーザーはログイン画面にリダイレクトされる。"""
        response = self.client.get(self.url)

        login_url = reverse("account_login")
        expected_url = f"{login_url}?next={self.url}"

        self.assertRedirects(response, expected_url)

    def test_member_calendar_permissions(self):
        """共有権限に応じた操作権限がcontextに設定される。"""
        cases = [
            # 権限名, 予定編集権限, チャット投稿権限
            ("編集者", True, True),
            ("編集のみ", True, False),
            ("閲覧＋チャット", False, True),
            ("閲覧のみ", False, False),
        ]

        self.client.force_login(self.member)

        permission = CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
        )

        for role, write, chat in cases:
            with self.subTest(role=role):
                # 共有権限を更新
                permission.write = write
                permission.chat = chat
                permission.save()

                response = self.client.get(self.url)

                self.assertEqual(response.status_code, 200)
                self.assertIs(response.context["is_owner"], False)
                self.assertIs(response.context["can_edit_event"], write)
                self.assertIs(response.context["can_post_chat"], chat)

                # 共有権限情報は所有者のみ取得可能
                self.assertNotIn("calendar_permissions", response.context)
