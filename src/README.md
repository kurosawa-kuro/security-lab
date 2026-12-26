# 資料管理アプリのローカル起動

Docker Compose v2でNext.js、FastAPI、PostgreSQL、MinIOを起動する。入口はループバックの http://localhost:3300 。学習用の架空データのみを使用する。

## 初回起動

次の例は、このREADMEがある `src/` をカレントディレクトリにしたBash用。WindowsではDockerにアクセスできるWSLから実行できる。

```bash
umask 077
env_file="$(mktemp)"
for name in DB_OWNER_PASSWORD APP_DB_PASSWORD AUTH_DB_PASSWORD OBJECT_PASSWORD LAB_PASSWORD LAB_INVITE_A LAB_INVITE_B; do
  printf '%s=%s\n' "$name" "$(openssl rand -hex 24)" >> "$env_file"
done
docker compose --env-file "$env_file" -p security-lab-local up -d --build
curl --fail http://localhost:3300/api/health
```

再起動・再検証では、同じ環境ファイルとプロジェクト名を使う。DBと画像はComposeの名前付きボリュームに残る。初期データは初回のみ投入する。

企業AのユーザーIDは `a-editor`、`a-viewer`、`a-admin`。企業Bは先頭を `b-` にする。初期パスワードは環境ファイルの `LAB_PASSWORD`。登録画面では企業ごとに `LAB_INVITE_A` または `LAB_INVITE_B` を一度だけ使用でき、登録時の権限はViewerとなる。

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
