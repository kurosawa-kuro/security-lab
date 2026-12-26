# 資料管理アプリのローカル起動

## 一般公開の目的と失敗条件

この手順が確認するのはローカルの動作まで。公開先でも同じ資料を使い、外部から認可の結果を再確認する。

一般公開に伴うセキュリティ要件を避け、非公開のままプロジェクトを完了扱いにすることは、公開サービスを守る技術力を第三者に示すという目的に対する重大な失敗とする。

Docker Compose v2でNext.js、FastAPI、PostgreSQL、MinIOを起動する。入口はループバックの http://localhost:3300 。学習用の架空データのみを使用する。

## 初回起動

次の例は、このREADMEがある `src/` をカレントディレクトリにしたBash用。WindowsではDockerにアクセスできるWSLから実行できる。Python 3とPyYAMLを使用する。初回は `env/secret.yaml` に `security_lab` を追加し、下記の `required` にある各キーに個別のランダムな英数字32文字以上を設定する。

```bash
umask 077
env_file="$(mktemp)"
trap 'rm -f -- "$env_file"' EXIT
python3 - "$env_file" <<'PY'
import re
import sys
from pathlib import Path

import yaml

settings = yaml.safe_load(Path("../env/secret.yaml").read_text(encoding="utf-8"))["security_lab"]
required = (
    "DB_OWNER_PASSWORD", "APP_DB_PASSWORD", "AUTH_DB_PASSWORD", "OBJECT_PASSWORD",
    "LAB_PASSWORD", "LAB_INVITE_A", "LAB_INVITE_B",
)
values = {key: str(settings[key]) for key in required}
values["LAB_PORT"] = str(settings.get("LAB_PORT", 3300))
if any(not re.fullmatch(r"[A-Za-z0-9_-]+", value) for value in values.values()):
    raise SystemExit("Invalid security_lab settings")
Path(sys.argv[1]).write_text("".join(f"{key}={value}\n" for key, value in values.items()), encoding="utf-8")
PY
docker compose --env-file "$env_file" -p security-lab-local up -d --build
curl --fail http://localhost:3300/api/health
```

再起動・再検証では、同じ `env/secret.yaml` とComposeプロジェクト名を使う。Compose用の一時ファイルはシェル終了時に削除される。DBと画像はComposeの名前付きボリュームに残る。初期データは初回のみ投入する。

企業AのユーザーIDは `a-editor`、`a-viewer`、`a-admin`。企業Bは先頭を `b-` にする。初期パスワードは[env/secret.yaml](../env/secret.yaml) の `security_lab.LAB_PASSWORD`。登録画面では企業ごとに `LAB_INVITE_A` または `LAB_INVITE_B` を一度だけ使用でき、登録時の権限はViewerとなる。

## 受入テスト

同じ環境ファイルを使う。ブラウザ検証はホストのNode.jsとChromiumで走らせる。API統合テストはローカルの既存ボリュームを書き換えるため、この学習アプリの専用Composeプロジェクトを使う。

```bash
docker compose --env-file "$env_file" -p security-lab-local run --rm --no-deps init python -m pytest -q -p no:cacheprovider
set -a
. "$env_file"
set +a
cd web
npm ci
npx playwright install chromium
npx playwright test
```

Composeの初期化サービスを使うテストは、DB所有者で期限・招待の試験データを作り、APIの分離とRLSを検証する。通常のAPIサービスにはDB所有者の資格情報を渡さない。招待と初期パスワードはテスト結果などへ転記しない。
