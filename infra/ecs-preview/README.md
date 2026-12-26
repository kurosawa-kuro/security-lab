# ECSのHTTP動作確認環境

初回は公開DNSや証明書の変更を行わず、ECSのFargateタスクをSession Managerのポート転送で利用する。ownerのブラウザでは http://localhost:3317 を開く。タスクのセキュリティグループに外部からの受信許可を設定しない。独自ドメインとHTTPSの設定はownerの動作確認OKを記録した後に進める。

## 配備順

1. AWSのアカウントとリージョンを確認する。Terraform 1.12系でまず `registry/` のplanを取り、ECRの3リポジトリを整備する。その後、HTTP環境の構成を別stateで適用する。stateと保存したplanはアクセスを制限した作業領域に置く。
2. 正式preflightとmain到達を確認し、固定SHAからLinux amd64のAPIとWebイメージを作る。Webでは `--build-arg API_INTERNAL_ORIGIN=http://127.0.0.1:8000` を指定する。PostgreSQLは `infra/ecs-preview/postgres/` のDockerfileから同じプラットフォームでビルドし、ECRへ置く。3イメージのdigestを確認する。
3. 同じリージョンでStandardのSSM SecureStringを用意する。 `DB_OWNER_PASSWORD`、`APP_DB_PASSWORD`、`AUTH_DB_PASSWORD` は別々に生成する。 `PREVIEW_USERS` は `tenant`、`username`、`role`、`password` を持つJSON配列とし、企業AのEditorとViewer、企業BのAdminを明示的に指定する。各アカウントに個別パスワードを割り当てる。確認用アカウントは架空データだけを扱う。Terraformには値を渡さず4つのパラメータARNを渡す。
4. `release_sha`、digest付きの `images`、`ecr_repository_arns`、`secret_parameter_arns` を設定して `terraform plan` を取る。作成対象と費用を確認し、承認後に適用する。 `terraform output -json preview` で起動に使う値を取得する。
5. 同じタスクファミリーに稼働・起動中タスクがないことを確認し、出力されたクラスター・タスク定義・サブネット・セキュリティグループを使いFargateを1タスクだけ起動する。 `--enable-execute-command` と `assignPublicIp=ENABLED` を指定する。PostgreSQLは単一ライターとし、入れ替え時は旧タスクが停止してから次を起動する。タイマー用コンテナが24時間で終了するとタスク全体が停止する。EFSとS3のデータは次回起動後も参照できる。
6. 実行タスクで十分な権限を持つAWSセッションとSession Managerプラグインを用意する。 `describe-tasks` のクラスター名、タスクID、webコンテナのruntimeIdを下記に入れる。

```bash
aws ssm start-session --region ap-northeast-1 \
  --target "ecs:<cluster-name>_<task-id>_<web-runtime-id>" \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["3000"],"localPortNumber":["3317"]}'
```

ローカル版と同時に開けるよう確認用のローカルポートは3317を使う。ポート転送が接続中の状態で `curl --fail http://localhost:3317/api/health` を実行し、 `release` とmainの固定SHAを照合する。ownerの確認手順・結果は[ECS一般公開タスク](../../docs/tasks/03_active/既存ドメインを使った資料管理アプリのECS一般公開.md)に記録する。

## 運用上の前提

一時環境用のタスクを同時に起動しない。ECSタスク実行ロールにはイメージ・ログ・起動時のSSM読み取り、タスクロールには単一バケット、EFSへの接続、ECS Execの通信を割り当てる。前の版へ戻すときは、前回のタスク定義リビジョンとイメージdigestを指定する。DBスキーマ変更後は先に互換性と復旧手順を確認する。

## 公開ドメインと証明書

`https-dns/` は公開名 `security-lab.tk-k8s.com` のDNS検証、ACM証明書、API Gatewayのリージョンカスタムドメイン、Route 53のAエイリアスを管理する。登録の更新はRoute 53 Domainsで別途確認する。ACMの検証レコードは自動更新に使うため保持する。

HTTP環境とは別に `terraform -chdir=https-dns init` を実行し、`terraform -chdir=https-dns plan` で公開名と証明書検証用レコードだけが対象であることを確認する。stateは `https-dns/terraform.tfstate` に保管し、Gitでは追跡しない。API Gatewayのマッピングを作成して、ECSまでのHTTP動作を確認した時点でアプリの公開を判定する。
