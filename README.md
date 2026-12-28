# 共有カレンダー

Python と Django の学習用に作成した、予定を複数人で共有する Web アプリです。
カレンダーごとの編集権限、繰り返し予定、チャット、メール通知を扱います。

[共有カレンダーの権限仕様](docs/permissions.md) と [DB変更の影響調査・移行手順](docs/permission-migration.md) に、実装予定の認可ルールと検証項目をまとめています。

## ローカル起動

Windows の PowerShell、Python 3.13、uv で確認しています。開発用 DB は SQLite です。
既存の db.sqlite3 を使う場合は migrate の前にバックアップしてください。

```powershell
uv venv --python 3.13
uv pip sync requirements.txt
$env:SECRET_KEY = .venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py runserver
```

http://127.0.0.1:8000/accounts/signup/ で登録し、ターミナルに出力される確認リンクを開いてください。
確認後はメールアドレスでログインできます。秘密鍵を保持する場合はルートの .env に SECRET_KEY を設定し、Git に含めないでください。

## 依存関係とテスト

直接使うライブラリは requirements.in に記載し、間接依存も含めたバージョンを requirements.txt に固定しています。
更新時は上記の秘密鍵を設定した状態で次を実行します。

```powershell
uv pip compile requirements.in --upgrade -o requirements.txt
uv pip sync requirements.txt
uv pip check
.venv\Scripts\python manage.py check
.venv\Scripts\python manage.py makemigrations --check --dry-run
.venv\Scripts\python manage.py test
```

本番設定は PostgreSQL と SendGrid を想定しています。開発用の依存関係には本番用ドライバーとメールバックエンドを含めていません。公開前にドメイン、接続情報、メール送信設定を見直してください。
