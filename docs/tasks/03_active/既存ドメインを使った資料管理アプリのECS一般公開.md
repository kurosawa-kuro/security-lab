# 既存ドメインを使った資料管理アプリのECS一般公開

## 全体の作業順における位置

**2〜4. AWSにHTTP配備し、owner確認後にHTTPS一般公開する。** 配備に使う版は正式preflightを通過してmainに到達した固定SHA。全体の工程2が本書の第1段階、工程3が第2段階、工程4が第3段階に対応する。[全体の作業順](../02_backlog/資料管理アプリのリモート統合と公開.md)

## Goal

TerraformでAWS ECSにHTTP版を配備し、ownerがブラウザで動作確認する。ownerから動作確認OKを受けた後に、独自ドメインとHTTPSを設定して一般公開する。第三者が公開URL・稼働版・検証結果を確認できることを完了条件とする。非公開の動作確認で終了すると、公開サービスを守る技術力を示すという学習目的に対して重大な失敗となる。

## 確認済みの資産（2026-12-26の照会）

| 対象 | 観測した状態 |
| --- | --- |
| ドメイン・DNS | Route 53 Domainsに `tk-k8s.com` が登録済み。同名の公開ホストゾーンにはNS・SOAのみ。公開名の候補は `security-lab.tk-k8s.com`。 |
| 実行基盤 | 東京リージョンのECSにdefaultクラスターが存在。登録コンテナインスタンス、実行中タスク、サービスはいずれも0件。 |
| HTTPS入口 | 東京リージョンで稼働中のEC2、ELBv2ロードバランサー、ACM一覧に表示された証明書はいずれも0件。 |

## 第1段階　TerraformでECSにHTTP版を配備する

1. [ ] 東京リージョンでECSの実行方式、PostgreSQLと画像の永続化方式を選ぶ。稼働時間・IPv4・通信・ログ・バックアップ・既存DNS・ドメイン更新費の月割り・円換算の前提を記録し、有料リソース作成前に月額合計2,000円以内を確認する。
2. [ ] [統合ツール整備タスク](../02_backlog/security-labの統合ツールと公開先の整備.md)の正式preflightでビルド・API・画面検査を通し、main到達済みの固定SHAからNext.jsとFastAPIのイメージを用意する。タスクロールとタスク実行ロール、秘密情報の参照先、ログ、ヘルスチェックを設定する。
3. [ ] Terraformの初回planで証明書、HTTPSリスナー、独自ドメインのDNSレコード変更が含まれないことを確認して適用する。ownerが利用できる一時HTTP接続先を用意し、接続元を制限する。DB・ストレージ管理・運用管理の入口は外部に公開しない。
4. [ ] 一時URLに合わせてOriginとCookieを設定する。ローカル用の共通パスワードと学習用Adminの自動投入を外し、専用の一時アカウントと架空資料を使う。タスク入れ替え後の資料と画像、ヘルスチェック、稼働SHAを確認する。
5. [ ] ownerにHTTP接続先、ログイン方法、確認手順を伝える。SHA、イメージdigest、タスク定義リビジョン、稼働タスクの対応を記録する。

## 第2段階　ownerがHTTP版の動作を確認する

ownerはAWS上のHTTP版にログインし、企業AのEditorで画像を登録、同社のViewerで閲覧、企業BのAdminで非表示を確認してログアウトする。

| 記録項目 | 結果 |
| --- | --- |
| HTTP接続先・確認対象SHA | Session Manager経由の http://localhost:3317 。SHAは `f110708545fbab4dc744232a6625d29e4f9d8cf6`。 |
| ownerの確認日時・回答 | 2026-12-26、ownerからブラウザ確認OK。 |
| 指摘事項・修正後の再確認結果 | 未記入 |

- [x] ownerから対象版の動作確認OKを受け、上表に記録する。

**ここでownerの回答を待つ。** 自動テストの成功やmainへの自動統合だけでは第3段階に進まない。指摘があればHTTP版を修正・再配備し、更新したSHAでownerの再確認を受ける。

## 第3段階　owner確認後に独自ドメインとHTTPSを設定する

1. [ ] HTTPS化後の費用も月額上限内に収まることを確認する。既存ホストゾーンの委任先と同名レコードの有無を再確認し、候補名 `security-lab.tk-k8s.com` の証明書・更新方法・DNS・HTTPS終端をTerraformで構成する。
2. [ ] 第1段階との差分をplanで確認して適用する。公開OriginをHTTPSに切り替え、セッションCookieのSecure属性を確認する。一時HTTP経路を閉じ、一時アカウントを失効させる。
3. [ ] 下記の外部受入を実施し、公開版のSHAと切り戻し手順を記録する。

## AWS構成の管理

IaCはTerraformを使用する。第3段階で既存の公開ホストゾーンを参照する。アプリ用DNSレコードと採用したECS・IAM・ネットワーク・永続化構成をコードで管理する。既存クラスターなどを流用する場合はTerraformで管理する範囲と参照にとどめる範囲を決める。

Terraformの構成、対応バージョン、stateの保管先とアクセス権、初回適用・更新手順を記録する。 `terraform fmt -check`、`terraform validate`、`terraform plan` で確認し、既存ドメインやホストゾーンへの意図しない変更・削除がないことを確認してから適用する。state・planファイル・秘密値はGitに入れない。

## 第3段階の外部受入と引き渡し

| 確認項目 | 合格条件 |
| --- | --- |
| DNS・HTTPS・稼働版 | 外部ネットワークから公開名を解決でき、有効な証明書でログイン画面が表示される。稼働版と配備対象のSHAが一致する。 |
| 認証・企業境界 | 企業AのEditorが登録した画像を同社のViewerが取得できる。未ログインでは取得できず、企業BのAdminにも一覧・詳細・ファイルから取得できない。 |
| 公開証跡 | 確認日時、公開URL、SHA、試験条件、期待値と観測結果を記録する。パスワード、Cookie、署名付きURLや秘密値は掲載しない。 |

受入結果を[リモート統合と公開タスク](../02_backlog/資料管理アプリのリモート統合と公開.md)に引き渡す。

## 進捗と証跡

| 段階 | 状態と残件 |
| --- | --- |
| 1. HTTP版の構成と検査 | ECS Fargate、EFS上のPostgreSQL、非公開S3を選択。HTTPはSession Managerから接続する。TerraformのECR準備planで追加3件・変更0件・削除0件。ローカルのAPI統合テスト5件とPlaywright 1件が成功。本体の参考planは追加22件・変更0件・削除0件。仮のイメージdigestを使った構成確認のため、適用時には実digestと統合済みSHAで再作成する。ownerが承認したplanでECRリポジトリ3件を作成済み。確認用のSSM SecureString 4件も確認済み。mainの固定SHA `2a87ab824a62d07ed9222c176c2b951c425081e9` からAPIとWebをビルドし、PostgreSQLとあわせECRに登録した。実digestに基づく本体plan `C353CDBD` は追加22件・変更0件・削除0件。ECRスキャン後に旧planを失効扱いとした。修正版をECRに登録し、承認を受けてECSにHTTP確認版を配備した。実環境の検証結果は末尾に記録する。 |
| 2. ownerの確認 | 2026-12-26にブラウザ確認OK。 |
| 3. HTTPS一般公開 | ドメイン更新・ACM証明書発行・公開名のHTTPS入口を確認。アプリへの接続と外部受入は未完了。 |

### 第1段階の費用見積もり

東京のLinux x86 FargateはvCPU時 $0.05056、GB時 $0.00553。0.5 vCPU・1 GBとIPv4 $0.005/時で、24時間あたり約 $0.86。タスクは24時間で終了し、自動再起動は構成しない。

| 内訳 | 月の見積もり前提 |
| --- | --- |
| 稼働時間 | 初回確認を含め月48時間の試算で約 $1.72 |
| ドメインとDNS | .com更新 $16/年の月割り約 $1.33、既存公開ゾーン $0.50/月 |
| 永続化とログ | EFS 1 GB $0.36、S3・ECR・転送・ログに合計 $2.00の枠。DBは検証用データ。初回確認では定期バックアップを作成せず、削除防止を設定する |
| 円換算 | 合計約 $5.91。1ドル160円と10%の予備費を仮定して約1,040円/月。稼働時間・データ転送・保存量の変化は見直し対象 |

FargateとEFSはAWS Pricing API、ドメイン更新はRoute 53 Domainsの価格APIで確認した。HTTPS版の見積もりは第3段階で別に行う。

### レビュー記録

my-apps-code-reviewの観点で、ECSの起動順、DBマイグレーション、永続化、アプリと起動用の権限分離、GitHub Actions、元タスクとの対応を照合した。PostgreSQLが同じEFS領域を複数のタスクから同時に開くと破損し得るため、DB起動時に共有領域の排他ロックを取得するよう修正した。Terraformの検証済み。EFS上での実動作は初回配備時に確認する。既存ローカル版とのポート競合を避けるためHTTP確認用は3317とし、AWSのECS向け手順に合わせてSession Managerの転送先を指定する。

security-labには専用の統合ツールや既存の番号付きphase文書がなかったため、本タスクの段階順を使い、GitHub Actionsに正式preflightを追加する。配備手順と記録項目は[ECSのHTTP動作確認環境](../../../infra/ecs-preview/README.md)にまとめた。

ECRが報告した CVE-2026-151128 と CVE-2026-151129 を調べた。APIイメージには対象の Perl Module::Load が含まれず、PostgreSQLイメージには含まれていた。初回配備のDBイメージをAlpine版へ変更し、EFSの実行UID・GIDを対応させる。修正済みイメージの起動と再スキャンを確認してから、実digestで配備計画を作り直す。[Debianの勧告](https://security-tracker.debian.org/tracker/CVE-2026-151129)

Alpine版の初回スキャンで `krb5-libs 1.22.4-r0` に CVE-2026-155441 が報告された。Dockerfileで修正版の `1.22.5-r0` 以上を要求し、DBの起動・排他ロック・ECR再スキャンを確認する。[Alpineの修正情報](https://osv.dev/vulnerability/ALPINE-CVE-2026-155441)


### 修正版の配備証跡

- PostgreSQLの起動と排他ロックをUID 70で再確認した。[PR #3](https://github.com/kurosawa-kuro/security-lab/pull/3)の[正式preflight](https://github.com/kurosawa-kuro/security-lab/actions/runs/51929053069)は成功。統合済みの配備対象SHAは `f110708545fbab4dc744232a6625d29e4f9d8cf6`。
- 3イメージを固定SHAでECRへ登録し、スキャン結果を再確認した。PostgreSQLは重大0件・高3件、Webは重大0件・高0件。APIの重大2件は対象モジュールが実イメージに存在しないことを確認した。高の指摘はHTTPS一般公開前に対象と影響を再評価する。
- 修正版planの照合IDは `5F40C179`。追加22件、既存変更0件、削除0件、DNS・HTTPS変更0件。旧plan `C353CDBD` は修正前のため失効扱い。修正版planの適用承認後にECSを起動し、HTTPでの稼働を確認する。

### 2026-12-26 HTTP版の配備と確認

- 承認されたplan `5F40C179` を適用し、21リソースを作成した。ECSはDBのヘルスチェック再試行12回を上限超過で拒否した。10回に修正し、差分がタスク定義の追加1件のみとなるplan `8583EF9E` を適用した。合計22件を作成し、既存リソースの変更・削除およびDNS・HTTPSの変更は0件だった。
- 東京の `default` クラスターにタスク定義 `security-lab-http-preview:1` を配備した。初回タスクは `edc9b1e8d39a495fa1b45d0f5956d541`。初回タスクが停止してから同じ定義で `99eb2f56de6845b1bde91e9a699b0b12` を起動した。
- 稼働SHAは `f110708545fbab4dc744232a6625d29e4f9d8cf6`。イメージdigestはAPI `sha256:1d159e6a73e1cb017f781c62aca066c8a880ee1c61dc36a26d0778cfed5e6a37`、Web `sha256:662563cd91ff2628408d147ec89994ab15c3f260d00592caadc211603783491d`、PostgreSQL `sha256:0775014ffbe3f14858bc86ba33da6bb7487f1a6132c0cd47dc138c4220412313`。
- Session Managerの `AWS-StartPortForwardingSession` でWebの3000番をローカル3317番へ転送した。Web画面と `/api/health` はHTTP 200を返し、稼働SHAは配備対象と一致した。企業AのEditorが架空画像を登録し、同社Viewerが一覧・詳細・画像を取得した。企業BのAdminは一覧で非表示、詳細・画像はHTTP 404、未ログインの画像取得はHTTP 401だった。各アカウントでログアウトを確認した。
- 入れ替え後のタスクでも `/api/health` のSHAが一致し、初回に登録した資料と画像を取得できた。別企業・未ログインでの拒否を再確認し、検証用画像を削除した。入れ替え後のタスクは21:57 JSTに起動し、24時間で停止する設定。
- HTTP環境のTerraform stateは22件の管理対象を確認し、`infra/ecs-preview/terraform.tfstate` に保存した。このファイルはGitの追跡対象外。
- ownerは転送が有効な間、同じPCで http://localhost:3317 を開く。ログインにはSSMの `PREVIEW_USERS` に設定した検証用アカウントを使用する。ブラウザでのowner確認後にHTTPS一般公開へ進む。

### 2026-12-26 HTTPS公開前の確認

- Route 53 Domainsでは `tk-k8s.com` の有効期限が2026-11-15、自動更新が無効、状態が `clientHold` だった。公開ホストゾーンに登録されたNSは登録情報と一致し、ゾーン内のレコードはNSとSOAのみ。親の `.com` ネームサーバーと外部リゾルバーはいずれも `NXDOMAIN` を返した。公開と証明書検証には登録の復旧が必要。
- Route 53 Domainsの標準価格は更新が16 USD、復元が78 USD。更新の実行はownerの承認待ち。AWSの案内では `.com` の期限後更新は失効から44日後まで。この登録では2026-12-29が目安。[.comの更新期限](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/com.html)
- 第1段階と同じFargate構成を月730時間稼働させる場合、既存の単価と月額費用枠で約5,340円になる。これにはHTTPS入口の費用を含めていない。従量課金のAPI Gateway HTTP APIとCloud Mapの組み合わせを候補とし、ECSを含む総額と稼働条件が月2,000円以内に収まることを確認してから適用する。[ECSの公開入口に関するAWSの方針](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/networking-inbound.html)
- この確認ではドメイン更新、DNS変更、証明書発行、HTTPSリソースの作成は実施していない。

### 2026-12-26 ドメイン更新とHTTPS入口

- ownerが例外として承認した16 USD（税別）の上限を指定して1年更新した。操作は成功し、有効期限は2027-11-15 JST。外部リゾルバーで `tk-k8s.com` の委任が復旧した。
- Terraformのplan `4496F672` でACM証明書とDNS検証用CNAMEを、plan `EE79C174` でカスタムドメインとAエイリアスを追加した。既存リソースの変更・削除は0件。ACMは `ISSUED`、API Gatewayのカスタムドメインは `AVAILABLE`。外部DNSと証明書検証を通過したHTTPSリクエストに入口はHTTP 403を返した。アプリへのAPIマッピングと稼働確認は未実施。
- 月48時間（HTTP確認24時間と公開確認24時間）、既存のEFS・S3・ECR・ログ・転送の費用枠、Cloud Mapと低トラフィックのHTTP APIの費用枠を含めて月約1,200円を見込む。前提は1 USD=160円と10%の予備費で、ドメイン更新は年額を月割り。24時間365日の稼働条件とは別に見積もる。
- ECR再照会ではPostgreSQLに高3件、APIに重大2件と高6件、Webに重大・高0件。APIの重大2件についてはHTTP配備時に該当モジュールが入っていないことを確認済み。残る指摘への対応としてAPIのAlpine版とPostgreSQLのBusyBox更新版を検証してから、固定SHAで再ビルド・再スキャンする。
