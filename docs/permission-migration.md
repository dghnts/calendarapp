# 共有権限のDB変更に伴う影響調査

[権限仕様](permissions.md) を実装するための作業メモ。調査対象は fix/authorization の作業ツリー（未コミットの permissions.py を含む）。以下は静的調査に基づく対応案。DB変更・移行テストは未実施。

## 最初に確認すること

- 旧データの整理前に共有行の存在だけで閲覧を許可すると、旧 read=False の相手に予定を公開してしまう。移行完了までは共有先の判定に read=True を含める。
- 所有者行を削除する前に、一覧・詳細・通知で所有者を独立して扱う。共有先ゼロのカレンダーを基準に検証する。
- 調査環境の db.sqlite3 は空で、既存DBの重複数や削除対象件数は未確認。移行先のバックアップと、データのある検証用DBでの試行が必要。

## 変更箇所

### 1. スキーマと入力経路

| 対象 | 現状と必要な対応 |
|---|---|
| [schedule/models.py](../schedule/models.py) CalendarPermission | read を削除し、calendar と user の複合一意制約を追加。Calendar.user と中間モデルを使う Calendar.permission は維持する。後者の意味は共有先だけに限定する。 |
| [schedule/forms.py](../schedule/forms.py) | CalendarPermissionForm.fields の read が残るとフォーム定義時に失敗する。CalendarForm.fields の permission も外し、共有の書き込み経路を一本化する。所有者はログインユーザーから決める。 |
| [schedule/admin.py](../schedule/admin.py) | CalendarPermissionAdmin.list_display から read を除く。管理画面での直接追加でも所有者の共有行を作れないよう検証する。Calendar.user の変更による自己共有も防ぐため、移譲対象外の間は作成後の所有者変更を制限する。 |
| [schedule/views.py](../schedule/views.py) CreateCalendarView | owner_form の作成・保存を廃止。共有相手の登録が現在その成功分岐内にあるため、処理を残して分離する。カレンダー本体と共有先を一括で確定する。 |
| 同 CalendarPermissionView | read の取得と代入を廃止。所有者のみ許可。送信IDの型を揃え、対象内の行か、重複・未確認メール・所有者宛てがないか検証する。現状の先行削除と zip による余剰入力の切り捨てを避け、検証後に差分を一括反映する。 |

モデル、フォーム、管理画面の定義は同じ作業単位で直し、システムチェックを通す。通常の複合一意制約だけでは、別テーブルの所有者との一致を禁止できない。

### 2. 参照・認可・通知

| 対象 | 現状と必要な対応 |
|---|---|
| [schedule/permissions.py](../schedule/permissions.py) | is_calendar_owner は維持。移行後の can_view_calendar は所有者または対象の共有行あり。can_edit_event と can_post_chat は所有者以外にそれぞれ write、chat を要求。未実装の投稿編集・削除は仕様表を参照。 |
| [config/custom_context.py](../config/custom_context.py)・[account/customadapter.py](../account/customadapter.py) | permission 経由だけで抽出している。所有分と共有分の和集合を重複なく取得し、一覧と遷移先に同じ条件を使う。共有相手が複数でも所有分は1件。両方ゼロならトップへ。表示先は [トップ](../templates/schedule/index.html) と [ナビ](../templates/common/navbar.html)。 |
| [schedule/views.py](../schedule/views.py) CalendarView.get | read=True の直書きと permission.read による選択値計算を廃止。選択値は write が1、chat が2の合計。所有者の user_permissions は空になるため、画面へは判定済みの操作可否を渡す。共有先一覧は所有者にだけ渡す。 |
| 同 CalendarView.post・DeleteEventView・EventRepeatCancelView・EventRepeatCancelDeleteView | GET の pk はカレンダー、予定編集の pk は予定、解除の pk はキャンセル行。各対象から所属先を確定し、編集権限で判定。新規作成は登録先を確認。表示・解除後の CancelRepeatEvent 全件取得も対象内に絞る。 |
| 同 DeleteCalendarView・CreateChatView・UpdateChatView・DeleteChatView | カレンダー削除は所有者限定。投稿の chat=True 直接検索では所有者を拒否する。投稿は共通判定、編集・削除は投稿者と現在の権限を確認する。投稿・削除後の Chat 全件取得をやめ、再描画にも操作可否を渡す。 |
| [通知コマンド](../schedule/management/commands/testcommand.py) | 共有行だけから宛先を作っている。所有者と共有相手を合わせ、送信直前に有効性・確認済みアドレスを確認し重複を除く。受信者ごとに他の宛先を隠す。 |

### 3. 画面と送信形式

- [新規共有行](../templates/schedule/permission/form.html) と [編集行](../templates/schedule/permission/edit.html) の read 欄、[add.js](../static/schedule/js/permission/add.js)・[edit.js](../static/schedule/js/permission/edit.js) の read 定義、[common.js](../static/schedule/js/permission/common.js) の read 要素参照を一緒に削除する。
- 現行の authority は選択値ではなく行番号。新規行の select に name がなく、未選択と「閲覧のみ」は read 削除後に区別できない。さらに行数から番号を採番すると途中削除後の追加で衝突し得る。各行のID・メール・選択値を対応付けて送り、サーバーで 0〜3 を検証して write と chat を決める。[作成画面](../templates/schedule/create_calendar.html) と編集画面の双方で確認する。
- [共通レイアウト](../templates/common/base.html) はナビと共有用の複製元を読み込む。[ナビ](../templates/common/navbar.html) と [詳細画面](../templates/schedule/calendar.html) にある共有編集の include を確認し、所有者にだけ一度表示する。削除ボタンも所有者限定。予定・投稿フォームは実効権限で出し分ける。
- [チャット表示](../templates/schedule/chat_content.html) は編集と削除の条件を分離する。所有者による他人の投稿の操作は削除だけ。フォームが存在しない画面でも edit.js、[calendar.js](../static/schedule/js/calendar.js)、[chat.js](../static/schedule/js/chat.js) が要素の参照で停止しないことを確認する。

## データ移行の順序

1. 移行先の書き込みと通知を停止し、復元可能なバックアップを取得する。過去の [初期マイグレーション](../schedule/migrations/0001_initial.py) は維持し、0016 の後に追加する。
2. **削除前**に calendar_id と user_id で集計する。所有者以外の同一ペアで (read, write, chat) が異なる場合は全体を停止し、権限を確認する。True と False の混在も含む。権限の合算や先勝ちで処理しない。
3. 旧スキーマのままデータ移行する。所有者行は全削除。非所有者の read=False は削除。read=True は write・chat を維持し、完全に同じ権限の重複だけ最小IDの1件を残す。
4. 所有者行・read=False・重複ペアが各0件で、残存行が移行前の有効な共有先と一致することを確認する。その後、複合一意制約を追加し read を削除する。自動生成された操作順を確認する。
5. 新コードで新規DBと旧DBからの移行を両方検証する。失敗時は旧コードとバックアップをセットで復元する。列を戻すだけでは削除した共有行を復元できない。

## 検証チェックリスト

- [ ] 所有者行、閲覧のみ、旧 read=False かつ write=True、同一権限の重複、権限の異なる重複を含むデータで移行を検証する。競合時は変更前に止まり、解消後に正しい行だけ残る。
- [ ] 空DBからの全移行、システムチェック、未生成のマイグレーションがないこと、既存の [認証テスト](../schedule/tests.py) を確認する。
- [ ] 共有先ゼロ・複数・全解除の各状態で所有者の一覧、ログイン先、投稿、通知を確認する。別カレンダーへの共有で権限が変わらないことも確認する。
- [ ] 共有フォームの中間行を削除後に追加しても権限が混ざらず、未選択は拒否される。非所有者の画面に共有先情報がなく、ブラウザで操作エラーが発生しない。
- [ ] [受け入れ条件 A01〜A12](permissions.md) を確認する。既存の認証テストだけではこの変更を検証できない。
