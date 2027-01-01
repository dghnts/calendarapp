"""カレンダー詳細のHTML検証を実行する。引数には描画済みHTMLファイルも指定可能。"""

import argparse
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path


class HTMLReferences(HTMLParser):
    """前方参照も検証できるよう、HTML全体を読み込んだ後で参照先を調べる。"""

    def __init__(self, html):
        super().__init__()
        self.ids = {}
        self.references = []
        self.errors = []
        self.feed(html)
        self.close()
        for line, attribute, target in self.references:
            if target not in self.ids:
                self.errors.append(
                    f"{line}: {attribute}={target!r} の参照先がありません"
                )
                continue
            tag, attrs, _ = self.ids[target]
            if attribute == "form" and tag != "form":
                self.errors.append(f"{line}: #{target} は form 要素ではありません")
            if attribute == "for":
                labelable = {
                    "button",
                    "input",
                    "meter",
                    "output",
                    "progress",
                    "select",
                    "textarea",
                }
                if tag not in labelable or (
                    tag == "input" and attrs.get("type", "").lower() == "hidden"
                ):
                    self.errors.append(f"{line}: #{target} はラベルの対象にできません")

    def handle_starttag(self, tag, attributes):
        line = self.getpos()[0]
        attrs = {key: value or "" for key, value in attributes}
        if "id" in attrs:
            key = attrs["id"]
            if not key or any(char.isspace() for char in key):
                self.errors.append(f"{line}: 不正な id={key!r}")
            elif key in self.ids:
                self.errors.append(
                    f"{line}: id={key!r} が {self.ids[key][2]} 行目と重複"
                )
            else:
                self.ids[key] = (tag, attrs, line)

        if tag == "label" and "for" in attrs:
            self.references.append((line, "for", attrs["for"]))
        if "form" in attrs:
            self.references.append((line, "form", attrs["form"]))
        for key in ("href", "data-bs-target"):
            value = attrs.get(key, "")
            if value.startswith("#") and value != "#":
                self.references.append((line, key, value[1:]))
        for key in ("aria-controls", "aria-labelledby", "aria-describedby"):
            for target in attrs.get(key, "").split():
                self.references.append((line, key, target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "files",
        type=Path,
        nargs="*",
        help="描画済みのUTF-8 HTML（各ファイルを個別に検証）",
    )
    files = parser.parse_args().files
    if not files:
        root = Path(__file__).resolve().parents[1]
        return subprocess.call(
            [
                sys.executable,
                "manage.py",
                "test",
                "schedule.tests.test_html_references",
            ],
            cwd=root,
        )

    failed = False
    for path in files:
        try:
            html = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            parser.error(str(error))
        if "{%" in html or "{{" in html:
            parser.error(f"{path}: Djangoテンプレートは引数なしで検証してください")
        errors = HTMLReferences(html).errors
        for error in errors:
            print(f"{path}:{error}")
        if not errors:
            print(f"{path}: OK")
        failed |= bool(errors)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
