"""Issue #52 専用。引数なしで差分を表示し、--apply の場合のみ書き込む。"""

import argparse
import difflib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = "templates/schedule/"
JS = "static/schedule/js/"
CSS = "static/schedule/css/"

# (旧表記, 新表記, 出現数, 作業途中の表記)。URLやPOSTキーの一括置換を避ける。
RULES = {
    HTML + "permission/edit.html": [
        ('id="calendar_permission"', 'id="calendar-permission-button"'),
        ('name="calendar-permission-button"', 'name="calendar_permission"'),
        ('id="permissionBackdrop"', 'id="calendar-permission-modal"'),
        ('data-bs-target="#permissionBackdrop"', 'data-bs-target="#calendar-permission-modal"'),
        ('id="permission_edit"', 'id="calendar-permission-form"'),
        ('form="permission_edit"', 'form="calendar-permission-form"'),
        ('id="permission_form_edit_add"', 'id="calendar-permission-add-button"'),
        ('id="permission_form_edit_area"', 'id="calendar-permission-list"'),
        ('class="row row-cols-md-3 permission_form mb-2"',
         'class="calendar-permission-row row row-cols-md-3 mb-2"'),
    ],
    HTML + "permission/form.html": [
        ('id="permission_form_init_area"', 'id="calendar-permission-template"'),
    ],
    JS + "permission/common.js": [
        ('"#permission_form_init_area"', '"#calendar-permission-template"'),
        ('".permission_form"', '".calendar-permission-row"'),
        # セレクタ以外の識別子は元のJavaScript変数名に戻す。
        ("setupForm(calendar-permission-row,", "setupForm(permission_form,", 2),
        ("calendar-permission-row.querySelector", "permission_form.querySelector", 5),
        ("const calendar-permission-row =", "const permission_form ="),
    ],
    JS + "permission/edit.js": [
        ('"#permission_form_edit_add"', '"#calendar-permission-add-button"'),
        ('"#permission_form_edit_area"', '"#calendar-permission-list"'),
        ('".permission_form"', '".calendar-permission-row"'),
        ("const calendar-permission-add-button =", "const permission_form_edit_add ="),
        ("calendar-permission-add-button.addEventListener", "permission_form_edit_add.addEventListener"),
        ("(calendar-permission-row) =>", "(permission_form) =>"),
        ("setupForm(calendar-permission-row,", "setupForm(permission_form,"),
    ],
    CSS + "calendar.css": [
        (".permission_form ", ".calendar-permission-row ", 2),
    ],
    HTML + "calendar.html": [
        ('class="chat_container ', 'class="chat-container '),
    ],
    HTML + "chat.html": [
        ('id="chat_content_{{ chat.id }}"', 'id="chat-content-{{ chat.id }}"'),
    ],
    HTML + "chat_content.html": [
        ('id="chat_{{ chat.id }}"', 'id="chat-{{ chat.id }}"'),
        ('class="d-flex chat_content"', 'class="d-flex chat-header"', 1, 'class="d-flex chat-content"'),
        ('class="btn settings_button ', 'class="btn chat-settings-button '),
        ('class="settings_menu ', 'class="chat-settings-menu '),
        ('class="delete_link"', 'class="chat-delete-link"'),
        ('class="update_link"', 'class="chat-edit-link"'),
        ('class="update_form"', 'class="chat-edit-form"'),
        ('id="update_chat_{{ chat.id }}"', 'id="chat-edit-form-{{ chat.id }}"', 1,
         'id="update_chat-{{ chat.id }}"'),
        ('id="delete_chat_{{ chat.id }}"', 'id="chat-delete-form-{{ chat.id }}"', 1,
         'id="delete_chat-{{ chat.id }}"'),
    ],
    JS + "chat.js": [
        ('".chat_container"', '".chat-container"', 2),
        ('".settings_button"', '".chat-settings-button"'),
        (".settings_menu[data-id=", ".chat-settings-menu[data-id=", 2),
        ('".update_link"', '".chat-edit-link"'),
        ('".delete_link"', '".chat-delete-link"'),
        ('".update_form"', '".chat-edit-form"'),
        ('"#chat_content_"', '"#chat-content-"', 2),
        ('"#update_chat_"', '"#chat-edit-form-"', 2),
        ('"#delete_chat_"', '"#chat-delete-form-"'),
    ],
    CSS + "chat.css": [
        (".chat_content {", ".chat-header {"),
        (".settings_button {", ".chat-settings-button {"),
        (".settings_menu {", ".chat-settings-menu {"),
        (".chat_container {", ".chat-container {"),
    ],
}


def replace(text, old, new, expected=1, partial=None):
    variants = [old, new] if partial is None else [old, new, partial]
    count = sum(text.count(value) for value in variants)
    if count != expected:
        raise ValueError(f"{new!r}: expected {expected} matches, found {count}")
    if partial is not None:
        text = text.replace(partial, new)
    return text.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="差分を表示する（既定）")
    mode.add_argument("--apply", action="store_true", help="差分を適用する")
    mode.add_argument("--check", action="store_true", help="未適用なら終了コード1を返す")
    args = parser.parse_args()

    changes = {}
    for filename, rules in RULES.items():
        path = ROOT / filename
        try:
            # バイト列経由で各ファイルの改行コードと末尾改行を維持する。
            before = after = path.read_bytes().decode("utf-8")
            for rule in rules:
                after = replace(after, *rule)
        except (OSError, ValueError) as error:
            parser.error(f"{filename}: {error}")
        if before != after:
            changes[path] = after
            if not args.check:
                print("\n".join(difflib.unified_diff(
                    before.splitlines(), after.splitlines(),
                    "a/" + filename, "b/" + filename, lineterm="",
                )))
            else:
                print(filename)

    if args.apply:
        for path, content in changes.items():
            path.write_bytes(content.encode("utf-8"))
    print(f"{len(changes)} file(s) {'updated' if args.apply else 'pending'}")
    return 1 if args.check and changes else 0


if __name__ == "__main__":
    raise SystemExit(main())
