# カレンダー詳細画面のHTML命名規則と変更対象

[Issue #52](https://github.com/dghnts/calendarapp/issues/52) の実装計画。対象は詳細画面とその共通部品。表の新名称は変更後の仕様であり、HTMLへの反映はStep5以降に行う。

## 命名規則

- 自作の `id` と `class` は英小文字の kebab-case に統一する。機能名、対象や操作、役割の順に並べる。例は `calendar-delete-form`、`event-modal-button`。
- 画面上で一意の対象には `id`、同じ役割の繰り返し要素や共通スタイルには `class` を使う。投稿単位のIDには末尾に投稿IDを付ける。複製する共有行には固定IDを付けない。
- フォームは `-form`、ボタンは `-button`、モーダルは `-modal`、一覧は `-list`。入力欄は項目名で識別し、周囲の領域には `-fields` などを付ける。
- `name`、POSTキー、URL名、context・JSONのキー、`data-id`、`data-can-edit-event` は維持する。JavaScript変数、Bootstrap・FullCalendarのクラスは置換しない。
- 表の `#` はID、`.` はクラスを表す。HTMLの属性値や `getElementById()` には記号を含めない。新規欄の括弧内は要素を特定する手掛かり。

## HTML属性の記述順

カレンダー詳細画面と共通部品では、使用する属性だけを次の順に記述する。同じ行では表の左から右の順に並べる。複数の `data-*` 同士、`aria-*` 同士の順序は問わない。

| 順位 | 属性 |
|---|---|
| 1 | `type` |
| 2 | `id` |
| 3 | `name` |
| 4 | `class` |
| 5 | `for`、`form` |
| 6 | `action`、`method`、`href`、`src` |
| 7 | `value` |
| 8 | `placeholder`、`min`、`max` |
| 9 | `data-*` |
| 10 | `role`、`aria-*`、`tabindex` |
| 11 | `readonly`、`required`、`disabled`、`hidden` |

```html
<label class="form-label" for="event-title">タイトル</label>
<input type="text"
       id="event-title"
       name="title"
       class="form-control"
       placeholder="イベントの内容">
```

表にない属性の位置は自由とする。並べ替えで属性名や値を変更しない。Djangoの条件分岐で属性を出力する場合は、属性を分岐の外に移さない。

改行とインデントは djLint に合わせる。`--sort-attributes` は `id`、`class` を先頭に置くため、この規則では使用しない。

## 変更対象一覧

以下のテンプレートは `templates/schedule/`、JSとCSSはそれぞれ `static/schedule/js/`、`static/schedule/css/` を基準とする。

## カレンダー詳細（calendar.html）

| 現在 | 変更後 | 役割・参照先 |
|---|---|---|
| `#event_list_calendar` | `#event-list` | 予定一覧。calendar.js |
| `#event_cancel_calendar` | `#cancellation-list` | キャンセル一覧。calendar.js |
| 新規（カレンダー削除） | `#calendar-delete-form` | 所有者用の削除フォーム。予定削除と区別 |
| `#create_chat_form` | `#chat-create-form` | 投稿フォーム。chat.js |
| `.chat_container` | `.chat-container` | 投稿・削除後の一覧更新。chat.js、chat.css |

メインの `#calendar` は維持する。編集権限は引き続き `dataset.canEditEvent` で取得する。

## 予定の登録・編集（event_register.html）

| 現在 | 変更後 | 役割・参照先 |
|---|---|---|
| `#register` | `#event-modal-button` | calendar.js の新規登録・編集の両経路 |
| `#staticBackdrop` | `#event-modal` | 起動ボタンの `data-bs-target="#event-modal"` |
| `#event_edit` | `#event-form` | 保存ボタンの `form="event-form"` |
| 新規（name=delete_event） | `#event-delete-form` | 予定削除・繰り返しキャンセル |
| `#input_event` | `#event-fields` | calendar.css の本体、子の li と label |
| 新規（name=title） | `#event-title` | `for="content"` を `for="event-title"` に変更 |
| `#start_input` | `#event-start-fields` | calendar.css |
| `#start_day` | `#event-start-date` | calendar.js と開始日の label |
| `#start_time` | `#event-start-time` | calendar.js。入力欄に「開始時刻」のラベルを付ける |
| `#end_input` | `#event-end-fields` | calendar.css |
| `#end_day` | `#event-end-date` | calendar.js と終了日の label |
| `#end_time` | `#event-end-time` | calendar.js。入力欄に「終了時刻」のラベルを付ける |
| 新規（name=all_day） | `#event-all-day` | 終日の label と関連付ける |
| `#repeat` | `#event-repeat-settings` | 折りたたみリンクの `href="#event-repeat-settings"` |
| `#repeat_period` | `#event-repeat-interval-fields` | 期間の入力領域 |
| 新規（name=repeat） | `#event-repeat-interval` | 期間の label を折りたたみ領域から入力欄へ付け替える |
| `#repeat_stop` | `#event-repeat-end-fields` | 終了日の入力領域 |
| 新規（name=stop） | `#event-repeat-end-date` | 繰り返し終了日の label と関連付ける |

各 `label[for]` には対象の新IDを設定する。時刻欄は既存レイアウトを保つため `aria-label` も使用可。calendar.js の `document.event_edit` と `document.delete_event` は新IDで明示的に取得する。フォームがない閲覧専用時のガードを維持する。

## 共有設定（permission/edit.html、permission/form.html）

| 現在 | 変更後 | 役割・参照先 |
|---|---|---|
| `#calendar_permission` | `#calendar-permission-button` | 共有設定を開くボタン |
| `#permissionBackdrop` | `#calendar-permission-modal` | 起動ボタンの `data-bs-target="#calendar-permission-modal"` |
| `#permission_edit` | `#calendar-permission-form` | 保存ボタンの `form="calendar-permission-form"` |
| `#permission_form_edit_add` | `#calendar-permission-add-button` | 共有先追加。permission/edit.js |
| `#permission_form_edit_area` | `#calendar-permission-list` | 共有先一覧。permission/edit.js |
| `.permission_form` | `.calendar-permission-row` | 共有先1行。permission/edit.js、permission/common.js、calendar.css |
| `#permission_form_init_area` | `#calendar-permission-template` | permission/form.html の複製元。permission/common.js |

`common/navbar.html` の所有者判定と `common/base.html` の共通部品読み込みを維持する。`.authorities` も維持する。新規作成画面専用の `#permission_form_add` と `#permission_form_area` は対象外。複製元の子に現状行クラスがない問題は、権限値の採番と合わせて別途対応する。

## チャット（chat_content.html、chat.html）

表の `{id}` は説明用。HTMLでは `{{ chat.id }}`、chat.js では `chatId` を使う。例として投稿42の本文は `id="chat-content-42"` となる。

| 現在 | 変更後 | 役割・参照先 |
|---|---|---|
| `#chat_{id}` | `#chat-{id}` | 投稿全体 |
| `.chat_content` | `.chat-header` | 投稿者・日時・操作メニューの領域。chat.css |
| `#chat_content_{id}` | `#chat-content-{id}` | chat.html の本文。chat.js の編集開始と更新後 |
| `.settings_button` | `.chat-settings-button` | chat.js、chat.css |
| `.settings_menu` | `.chat-settings-menu` | chat.js の data-id 付きセレクタと chat.css |
| `.delete_link` | `.chat-delete-link` | chat.js |
| `.update_link` | `.chat-edit-link` | chat.js |
| `#update_chat_{id}` | `#chat-edit-form-{id}` | chat.js の編集開始と送信 |
| `.update_form` | `.chat-edit-form` | chat.js の送信イベント登録 |
| `#delete_chat_{id}` | `#chat-delete-form-{id}` | chat.js の削除処理 |

`.chat` は維持する。送信ボタンの `name` はそのままにし、削除時の `delete_button_` の参照不一致は別コミットで扱う。

## 実装後の確認

- [ ] 旧セレクタをテンプレート・JS・CSSで検索し、維持する name やURL名と区別する。ID重複と for、form、href、data-bs-target、aria-controls、aria-labelledby の参照切れを確認する。
- [ ] 所有者のみ共有設定・カレンダー削除が出力され、共有ユーザー4種類の予定・投稿フォームが権限に一致する。
- [ ] 新規登録と編集の両方でモーダルの開閉、日時入力、終日切替、繰り返し設定の開閉、保存先を確認する。
- [ ] 共有設定の保存ボタンが正しいフォームを送信する。カレンダー新規作成画面でも共有行の追加・削除を確認する。
- [ ] 複数投稿のメニューが個別に動き、投稿・編集・削除でHTMLを差し替えた後も操作できる。
- [ ] Djangoテストと変更したJSの構文チェックを実行する。#42 の表示テストを復元したら、新IDで所有者と共有ユーザーの出力を検証する。
