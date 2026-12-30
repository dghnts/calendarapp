from django import forms
from .models import Calendar, Event, CalendarPermission, Chat, CancelRepeatEvent


class CalendarForm(forms.ModelForm):
    class Meta:
        model = Calendar
        fields = ["name"]


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            "calendar",
            "start",
            "end",
            "title",
            "user",
            "repeat",
            "stop",
            "all_day",
        ]

        # エラーメッセージ
        error_messages = {
            "title": {
                "required": "イベントの内容を入力してください",
            },
        }


class CancelRepeatEventForm(forms.ModelForm):
    class Meta:
        model = CancelRepeatEvent
        fields = ["event", "cancel_dt", "user"]


class CalendarPermissionForm(forms.ModelForm):
    class Meta:
        model = CalendarPermission
        fields = ["calendar", "user", "write", "chat"]


class ChatForm(forms.ModelForm):
    class Meta:
        model = Chat
        fields = ["calendar", "user", "content"]
