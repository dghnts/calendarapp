from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from schedule.models import Calendar, CalendarPermission, Chat
from schedule.permissions import (
    can_delete_chat,
    can_edit_chat,
    can_edit_event,
    can_post_chat,
    can_view_calendar,
    is_calendar_owner,
)


class CalendarPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.owner = User.objects.create_user(
            username="owner", email="owner@example.com"
        )

        cls.member = User.objects.create_user(
            username="member", email="member@example.com"
        )

        cls.outsider = User.objects.create_user(
            username="outsider", email="outsider@example.com"
        )

        cls.calendar = Calendar.objects.create(user=cls.owner, name="テストカレンダー")

        cls.another_calendar = Calendar.objects.create(
            user=cls.owner, name="テストカレンダー2"
        )

    def test_is_calendar_owner_returns_true_for_owner(self):
        """カレンダー所有者は所有者と判定される。"""
        result = is_calendar_owner(self.owner, self.calendar)

        self.assertIs(result, True)

    def test_is_calendar_owner_returns_false_for_non_owner(self):
        """他のユーザーは所有者と判定されない。"""
        result = is_calendar_owner(self.outsider, self.calendar)

        self.assertIs(result, False)

    def test_is_calendar_owner_returns_false_for_anonymous(self):
        """未ログインユーザーは所有者と判定されない。"""
        user = AnonymousUser()

        result = is_calendar_owner(user, self.calendar)

        self.assertIs(result, False)

    def test_owner_can_view_calendar(self):
        """所有者は共有レコードがなくてもカレンダーを閲覧できる。"""
        result = can_view_calendar(self.owner, self.calendar)

        self.assertIs(result, True)

    def test_member_can_view_calendar(self):
        """閲覧のみの共有ユーザーもカレンダーを閲覧できる。"""
        self._create_permission()

        result = can_view_calendar(self.member, self.calendar)

        self.assertIs(result, True)

    def test_outsider_cannot_view_calendar(self):
        """非共有ユーザーはカレンダーを閲覧できない。"""
        result = can_view_calendar(self.outsider, self.calendar)

        self.assertIs(result, False)

    def test_anonymous_cannot_view_calendar(self):
        """未ログインユーザーはカレンダーを閲覧できない。"""
        user = AnonymousUser()

        result = can_view_calendar(user, self.calendar)

        self.assertIs(result, False)

    def test_member_cannot_view_after_permission_removed(self):
        """共有を解除されたユーザーはカレンダーを閲覧できない。"""
        permission = self._create_permission()

        self.assertIs(can_view_calendar(self.member, self.calendar), True)

        permission.delete()

        self.assertIs(can_view_calendar(self.member, self.calendar), False)

    def test_member_cannot_view_unshared_calendar(self):
        """別のカレンダーに共有権限があっても、未共有のカレンダーは閲覧できない。"""
        self._create_permission(calendar=self.another_calendar)

        self.assertIs(can_view_calendar(self.member, self.another_calendar), True)
        self.assertIs(can_view_calendar(self.member, self.calendar), False)

    def test_member_permissions(self):
        """共有権限に応じて予定編集・チャット投稿の可否が決まる。"""
        cases = [
            # 権限名, 予定編集権限, チャット投稿権限
            ("編集者", True, True),
            ("編集のみ", True, False),
            ("閲覧＋チャット", False, True),
            ("閲覧のみ", False, False),
        ]

        permission = self._create_permission()

        for role, write, chat in cases:
            with self.subTest(role=role):
                permission.write = write
                permission.chat = chat
                permission.save()

                edit_result = can_edit_event(self.member, self.calendar)

                chat_result = can_post_chat(self.member, self.calendar)

                self.assertIs(edit_result, write)
                self.assertIs(chat_result, chat)

    def test_owner_can_edit_events_and_post_chat(self):
        """所有者は予定を編集し、チャットに投稿できる。"""
        edit_result = can_edit_event(self.owner, self.calendar)
        chat_result = can_post_chat(self.owner, self.calendar)

        self.assertIs(edit_result, True)
        self.assertIs(chat_result, True)

    def test_outsider_cannot_edit_events_and_post_chat(self):
        """非共有ユーザーは予定の編集もチャットへの投稿もできない。"""
        edit_result = can_edit_event(self.outsider, self.calendar)
        chat_result = can_post_chat(self.outsider, self.calendar)

        self.assertIs(edit_result, False)
        self.assertIs(chat_result, False)

    def test_anonymous_cannot_edit_events_and_post_chat(self):
        """未ログインユーザーは予定の編集もチャットへの投稿もできない。"""
        user = AnonymousUser()

        edit_result = can_edit_event(user, self.calendar)
        chat_result = can_post_chat(user, self.calendar)

        self.assertIs(edit_result, False)
        self.assertIs(chat_result, False)

    def test_member_cannot_edit_events_and_post_chat_after_permission_removed(self):
        """共有解除後は予定の編集もチャットへの投稿もできない。"""
        permission = self._create_permission(write=True, chat=True)

        self.assertIs(can_edit_event(self.member, self.calendar), True)
        self.assertIs(can_post_chat(self.member, self.calendar), True)

        permission.delete()

        self.assertIs(can_edit_event(self.member, self.calendar), False)
        self.assertIs(can_post_chat(self.member, self.calendar), False)

    def test_member_cannot_edit_events_and_post_chat_unshared_calendar(self):
        """別のカレンダーで付与された予定編集・チャット投稿権限は未共有のカレンダーには適用されない。"""
        self._create_permission(calendar=self.another_calendar, write=True, chat=True)

        self.assertIs(can_edit_event(self.member, self.another_calendar), True)
        self.assertIs(can_post_chat(self.member, self.another_calendar), True)

        self.assertIs(can_edit_event(self.member, self.calendar), False)
        self.assertIs(can_post_chat(self.member, self.calendar), False)

    def test_chat_permissions(self):
        """チャットの編集・削除の可否は、操作ユーザーの権限と投稿者との関係で決まる。"""
        self._create_permission(chat=True)
        owner_chat = self._create_chat(user=self.owner, content="所有者の投稿")
        member_chat = self._create_chat(user=self.member, content="共有ユーザーの投稿")

        cases = [
            # ケース名, 操作ユーザー, 対象投稿, 編集可否, 削除可否
            ("所有者・自分の投稿", self.owner, owner_chat, True, True),
            ("所有者・他人の投稿", self.owner, member_chat, False, True),
            ("共有者・自分の投稿", self.member, member_chat, True, True),
            ("共有者・他人の投稿", self.member, owner_chat, False, False),
            ("非共有ユーザー", self.outsider, member_chat, False, False),
            ("未ログイン", AnonymousUser(), member_chat, False, False),
        ]

        for case_name, user, chat, expected_edit, expected_delete in cases:
            with self.subTest(case=case_name):
                edit_result = can_edit_chat(user, chat)
                delete_result = can_delete_chat(user, chat)

                self.assertIs(edit_result, expected_edit)
                self.assertIs(delete_result, expected_delete)

    def test_member_cannot_modify_chat_after_post_permission_revoked(self):
        """投稿権限を失うと、過去の自分の投稿を編集・削除できない。"""
        permission = self._create_permission(write=True, chat=True)
        chat = self._create_chat(user=self.member, content="テスト投稿")

        self.assertIs(can_edit_chat(self.member, chat), True)
        self.assertIs(can_delete_chat(self.member, chat), True)

        # 予定の編集権限を残し、チャットの投稿権限だけを取り消す。
        permission.chat = False
        permission.save()

        self.assertIs(can_edit_chat(self.member, chat), False)
        self.assertIs(can_delete_chat(self.member, chat), False)

    def test_member_cannot_modify_chat_after_permission_removed(self):
        """共有解除後は過去の自分の投稿を編集・削除できない。"""
        permission = self._create_permission(write=True, chat=True)
        chat = self._create_chat(user=self.member, content="テスト投稿")

        self.assertIs(can_edit_chat(self.member, chat), True)
        self.assertIs(can_delete_chat(self.member, chat), True)

        permission.delete()

        self.assertIs(can_edit_chat(self.member, chat), False)
        self.assertIs(can_delete_chat(self.member, chat), False)

    def _create_permission(self, *, calendar=None, write=False, chat=False):
        """共有ユーザーにカレンダーの権限を付与する。"""
        return CalendarPermission.objects.create(
            calendar=self.calendar if calendar is None else calendar,
            user=self.member,
            write=write,
            chat=chat,
        )

    def _create_chat(self, user, content):
        """指定したユーザーのチャット投稿を作成する。"""
        return Chat.objects.create(calendar=self.calendar, user=user, content=content)
