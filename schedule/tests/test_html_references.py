from itertools import product

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from schedule.models import Calendar, CalendarPermission, Chat
from scripts.check_html_references import HTMLReferences


class ReferenceParserTests(SimpleTestCase):
    def test_forward_and_multiple_references(self):
        page = HTMLReferences("""
            <label for="title">Title</label><input id="title" form="save">
            <a href="#">Menu</a><div aria-labelledby="title save"></div>
            <form id="save"></form>
        """)
        self.assertEqual(page.errors, [])

    def test_broken_references(self):
        for html in (
            '<div id="one"></div><p id="one"></p>',
            '<label for="item"></label><div id="item"></div>',
            '<label for="item"></label><input type="hidden" id="item">',
            '<button form="item"></button><div id="item"></div>',
            '<a href="#missing"></a>',
            '<button data-bs-target="#missing"></button>',
            '<div id="one" aria-controls="one missing"></div>',
            '<label for="missing"></label>',
        ):
            with self.subTest(html=html):
                self.assertTrue(HTMLReferences(html).errors)


class CalendarHTMLTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user = get_user_model()
        cls.owner = user.objects.create_user(
            username="owner", email="owner@example.com"
        )
        cls.member = user.objects.create_user(
            username="member", email="member@example.com"
        )
        calendar = Calendar.objects.create(user=cls.owner, name="HTML検証")
        cls.url = reverse("schedule:calendar", kwargs={"pk": calendar.pk})
        cls.permission = CalendarPermission.objects.create(
            calendar=calendar, user=cls.member
        )
        cls.posts = [
            Chat.objects.create(calendar=calendar, user=author, content="テスト")
            for author in (cls.owner, cls.member)
        ]

    def check_page(self, owner, write, chat):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        page = HTMLReferences(response.content.decode(response.charset))
        self.assertEqual(page.errors, [], "\n".join(page.errors))
        for key in (
            "calendar",
            "event-list",
            "cancellation-list",
            "calendar-permission-template",
        ):
            self.assertIn(key, page.ids)
        for key in (
            "calendar-delete-form",
            "calendar-permission-button",
            "calendar-permission-modal",
            "calendar-permission-form",
            "calendar-permission-add-button",
            "calendar-permission-list",
        ):
            self.assertEqual(key in page.ids, owner, key)
        for key in (
            "event-modal-button",
            "event-modal",
            "event-form",
            "event-delete-form",
        ):
            self.assertEqual(key in page.ids, write, key)
        self.assertEqual("chat-create-form" in page.ids, chat)
        for post in self.posts:
            for prefix in (
                "chat",
                "chat-content",
                "chat-edit-form",
                "chat-delete-form",
            ):
                self.assertIn(f"{prefix}-{post.pk}", page.ids)
        if write:
            for key, name in {
                "title": "title",
                "start-date": "start_day",
                "start-time": "start_time",
                "end-date": "end_day",
                "end-time": "end_time",
                "all-day": "all_day",
                "repeat-interval": "repeat",
                "repeat-end-date": "stop",
            }.items():
                field = f"event-{key}"
                self.assertIn(field, page.ids)
                self.assertEqual(page.ids[field][1].get("name"), name, field)

    def test_owner(self):
        self.client.force_login(self.owner)
        self.check_page(owner=True, write=True, chat=True)

    def test_shared_calendar(self):
        self.client.force_login(self.member)
        for write, chat in product((False, True), repeat=2):
            with self.subTest(write=write, chat=chat):
                self.permission.write = write
                self.permission.chat = chat
                self.permission.save()
                self.check_page(owner=False, write=write, chat=chat)
