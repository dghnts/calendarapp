from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from schedule.models import Calendar, CalendarPermission, Chat
from schedule.permissions import (
    is_calendar_owner,
    can_view_calendar,
    can_edit_event,
    can_post_chat,
    can_edit_chat,
    can_delete_chat,
)


class CalendarPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        # カレンダー所有者
        cls.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
        )

        # 共有ユーザー
        cls.member = User.objects.create_user(
            username="member",
            email="member@example.com",
        )

        # 非共有ユーザー
        cls.outsider = User.objects.create_user(
            username="outsider",
            email="outsider@example.com",
        )

        # カレンダー
        cls.calendar = Calendar.objects.create(
            user=cls.owner,
            name="テストカレンダー",
        )

    def test_is_calendar_owner_returns_true_for_owner(self):
        """所有者の場合はTrueを返す"""
        result = is_calendar_owner(self.owner, self.calendar)

        self.assertIs(result, True)

    def test_is_calendar_owner_returns_false_for_non_owner(self):
        """所有者以外の場合はFalseを返す。"""
        result = is_calendar_owner(self.outsider, self.calendar)

        self.assertIs(result, False)

    def test_is_calendar_owner_returns_false_for_anonymous(self):
        """未ログインの場合はFalseを返す。"""
        user = AnonymousUser()

        result = is_calendar_owner(user, self.calendar)

        self.assertIs(result, False)

    def test_owner_can_view_calendar(self):
        """カレンダー所有者自身はカレンダーを閲覧できる"""
        # Act: 閲覧権限の判定
        result = can_view_calendar(self.owner, self.calendar)

        # Assert: 実行結果の確認
        self.assertIs(result, True)

    def test_member_can_view_calendar(self):
        """共有ユーザーはカレンダーを閲覧できる"""

        # Arrange: 共有レコードの作成
        CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
        )

        # Act: 閲覧権限の判定
        result = can_view_calendar(self.member, self.calendar)

        # Assert: 実行結果の確認
        self.assertIs(result, True)

    def test_outsider_cannot_view_calendar(self):
        """非共有ユーザーはカレンダーを閲覧できない"""
        # Act: 閲覧権限の確認
        result = can_view_calendar(self.outsider, self.calendar)

        # Assert: 実行結果の確認
        self.assertIs(result, False)

    def test_anonymous_cannot_view_calendar(self):
        """未ログインユーザーはカレンダーを閲覧できない"""
        # Act: 閲覧権限の確認
        user = AnonymousUser()

        result = can_view_calendar(user, self.calendar)

        self.assertIs(result, False)

    def test_member_cannot_view_after_permission_removed(self):
        """共有を解除されたユーザーはカレンダーを閲覧できない"""
        # Arrange: 共有カレンダーの準備
        permission = CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
        )

        # 閲覧権限が付与されていることを確認する
        self.assertIs(
            can_view_calendar(self.member, self.calendar),
            True,
        )

        # Act: カレンダーの共有を解除
        permission.delete()

        # Assert: 共有解除後は閲覧不可であることを確認
        self.assertIs(
            can_view_calendar(self.member, self.calendar),
            False,
        )

    def test_member_cannot_view_unshared_calendar(self):
        """別のカレンダーに共有権限があっても、未共有のカレンダーは閲覧できない。"""
        # Arrange: 別のカレンダーを共有する
        another_calendar = Calendar.objects.create(
            user=self.owner,
            name="テストカレンダー2",
        )

        # 別のカレンダーに共有権限を付与
        CalendarPermission.objects.create(
            calendar=another_calendar,
            user=self.member,
        )

        # Assert: 実行結果の確認
        # 共有されているカレンダーは閲覧可能

        self.assertIs(
            can_view_calendar(self.member, another_calendar),
            True,
        )

        # 共有されていないカレンダーは閲覧不可
        self.assertIs(
            can_view_calendar(self.member, self.calendar),
            False,
        )

    def test_member_permissions(self):
        """共有権限に応じて予定編集・チャット投稿の可否が決まる。"""

        cases = [
            # 権限名, 予定編集権限, チャット投稿権限
            ("編集者", True, True),
            ("編集のみ", True, False),
            ("閲覧＋チャット", False, True),
            ("閲覧のみ", False, False),
        ]

        permission = CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
        )

        for role, write, chat in cases:
            with self.subTest(role=role):
                # Arrange
                permission.write = write
                permission.chat = chat
                permission.save()

                # Act
                edit_result = can_edit_event(
                    self.member,
                    self.calendar,
                )

                chat_result = can_post_chat(
                    self.member,
                    self.calendar,
                )

                # Assert
                self.assertIs(edit_result, write)
                self.assertIs(chat_result, chat)

    def test_owner_can_edit_events_and_post_chat(self):
        """カレンダーの所有者はイベントの編集権限とチャットの投稿権限を持っている"""
        # Act: 編集・投稿権限の確認
        edit_result = can_edit_event(self.owner, self.calendar)
        chat_result = can_post_chat(self.owner, self.calendar)

        # Assert
        self.assertIs(edit_result, True)
        self.assertIs(chat_result, True)

    def test_outsider_cannot_edit_events_and_post_chat(self):
        """非共有ユーザーはイベントを編集できずチャットを投稿できない"""
        # Act: 予定の編集権限とチャットの投稿権限を確認
        edit_result = can_edit_event(self.outsider, self.calendar)
        chat_result = can_post_chat(self.outsider, self.calendar)

        # Assert: 実行結果の確認
        self.assertIs(edit_result, False)
        self.assertIs(chat_result, False)

    def test_anonymous_cannot_edit_events_and_post_chat(self):
        """未ログインユーザーはイベントの編集とチャットの投稿ができない"""
        # Act: 予定の編集権限とチャットの投稿権限を確認
        user = AnonymousUser()

        edit_result = can_edit_event(user, self.calendar)
        chat_result = can_post_chat(user, self.calendar)

        self.assertIs(edit_result, False)
        self.assertIs(chat_result, False)

    def test_member_cannot_edit_events_and_post_chat_after_permission_removed(self):
        """共有を解除されたユーザーはイベントの編集とチャットの投稿ができない"""
        # Arrange: 共有カレンダーの準備
        permission = CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
            write=True,
            chat=True,
        )

        # 共有解除前は予定の編集とチャットの投稿ができる
        self.assertIs(
            can_edit_event(self.member, self.calendar),
            True,
        )

        self.assertIs(
            can_post_chat(self.member, self.calendar),
            True,
        )

        # Act: カレンダーの共有を解除
        permission.delete()

        # Assert: 共有解除後は予定の編集もチャットの投稿もできない
        self.assertIs(
            can_edit_event(self.member, self.calendar),
            False,
        )

        self.assertIs(
            can_post_chat(self.member, self.calendar),
            False,
        )

    def test_member_cannot_edit_events_and_post_chat_unshared_calendar(self):
        """別のカレンダーに共有権限があっても、未共有のカレンダーでイベントの編集とチャットの投稿ができない"""
        # Arrange: 別のカレンダーを共有する
        another_calendar = Calendar.objects.create(
            user=self.owner,
            name="テストカレンダー2",
        )

        # 別のカレンダーに共有権限を付与
        CalendarPermission.objects.create(
            calendar=another_calendar,
            user=self.member,
            write=True,
            chat=True,
        )

        # Assert: 実行結果の確認
        # 共有先では予定の編集とチャットの投稿ができる

        self.assertIs(
            can_edit_event(self.member, another_calendar),
            True,
        )

        self.assertIs(
            can_post_chat(self.member, another_calendar),
            True,
        )

        # 未共有のカレンダーでは予定の編集もチャットの投稿もできない
        self.assertIs(
            can_edit_event(self.member, self.calendar),
            False,
        )

        self.assertIs(
            can_post_chat(self.member, self.calendar),
            False,
        )

    def test_chat_permissions(self):
        """共有権限に応じてチャット編集・削除の可否が決まる。"""
        # Arrange
        CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
            chat=True,
        )

        owner_chat = Chat.objects.create(
            calendar=self.calendar,
            user=self.owner,
            content="所有者の投稿",
        )

        member_chat = Chat.objects.create(
            calendar=self.calendar,
            user=self.member,
            content="共有ユーザーの投稿",
        )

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
                # Act
                edit_result = can_edit_chat(user, chat)
                delete_result = can_delete_chat(user, chat)

                # Assert
                self.assertIs(edit_result, expected_edit)
                self.assertIs(delete_result, expected_delete)

    def test_member_cannot_modify_chat_after_post_permission_revoked(self):
        """投稿権限を剥奪されたユーザーは過去の投稿を編集・削除できない。"""
        # Arrange: チャット投稿権限の付与
        permission = CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
            write=True,
            chat=True,
        )

        # 自分の投稿を作成
        chat = Chat.objects.create(
            calendar=self.calendar,
            user=self.member,
            content="テスト投稿",
        )

        # 編集・削除が可能であることを確認
        self.assertIs(can_edit_chat(self.member, chat), True)
        self.assertIs(can_delete_chat(self.member, chat), True)

        # Act: チャット投稿権限のみ剥奪
        permission.chat = False
        permission.save()

        # Assert: 編集・削除が不可能であることを確認
        self.assertIs(can_edit_chat(self.member, chat), False)
        self.assertIs(can_delete_chat(self.member, chat), False)

    def test_member_cannot_modify_chat_after_permission_removed(self):
        """共有解除後は過去の自分の投稿を編集・削除できない。"""
        # Arrange: 共有カレンダーの準備
        permission = CalendarPermission.objects.create(
            calendar=self.calendar,
            user=self.member,
            write=True,
            chat=True,
        )

        chat = Chat.objects.create(
            calendar=self.calendar,
            user=self.member,
            content="テスト投稿",
        )

        self.assertIs(
            can_edit_chat(self.member, chat),
            True,
        )

        self.assertIs(
            can_delete_chat(self.member, chat),
            True,
        )

        # Act: カレンダーの共有を解除
        permission.delete()

        # Assert: チャットの編集・削除権限が剥奪されていることを確認する
        self.assertIs(
            can_edit_chat(self.member, chat),
            False,
        )

        self.assertIs(
            can_delete_chat(self.member, chat),
            False,
        )
