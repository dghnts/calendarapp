from django.contrib.auth.models import AnonymousUser

from users.models import CustomUser

from .models import (
    Calendar,
    CalendarPermission,
    Chat,
)


def is_calendar_owner(user: CustomUser | AnonymousUser, calendar: Calendar) -> bool:
    """カレンダーの所有者か判定する。"""
    return user.is_authenticated and user.pk == calendar.user_id


def can_view_calendar(user: CustomUser | AnonymousUser, calendar: Calendar) -> bool:
    """カレンダーを閲覧できるか判定する。"""
    return _has_calendar_permission(user, calendar)


def can_edit_event(user: CustomUser | AnonymousUser, calendar: Calendar) -> bool:
    """予定を登録・編集・削除できるか判定する。"""
    return _has_calendar_permission(user, calendar, require_write=True)


def can_post_chat(user: CustomUser | AnonymousUser, calendar: Calendar) -> bool:
    """チャットを投稿できるか判定する。"""
    return _has_calendar_permission(user, calendar, require_chat=True)


def can_edit_chat(
    user: CustomUser | AnonymousUser,
    chat: Chat,
) -> bool:
    """チャットを編集できるか判定する。"""
    if not user.is_authenticated or user.pk != chat.user_id:
        return False

    return can_post_chat(user, chat.calendar)


def can_delete_chat(user, chat) -> bool:
    """チャットを削除できるか判定する。"""
    return is_calendar_owner(user, chat.calendar) or can_edit_chat(user, chat)


def _has_calendar_permission(
    user: CustomUser | AnonymousUser,
    calendar: Calendar,
    *,
    require_write: bool = False,
    require_chat: bool = False,
) -> bool:
    """カレンダーに対する操作権限を判定する。"""
    if not user.is_authenticated:
        return False

    if is_calendar_owner(user, calendar):
        return True

    permissions = CalendarPermission.objects.filter(
        calendar=calendar,
        user=user,
    )

    if require_write:
        permissions = permissions.filter(write=True)

    if require_chat:
        permissions = permissions.filter(chat=True)

    return permissions.exists()
