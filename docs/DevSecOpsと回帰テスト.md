# DevSecOpsと回帰テスト

設計時に決めた権限とデータの境界を、変更のたびに検査する。認可の期待値はアプリの回帰テストに、依存関係や構成の検査はCIに組み込む。

![DevSecOpsの学習図](./image-1.png)

## 工程ごとの検査

| 工程     | セキュリティ対策               | ツール例                 |
| ------ | ---------------------- | -------------------- |
| 設計     | Threat Modeling        | STRIDE               |
| コーディング | ソースコードの脆弱性検出（SAST）     | Semgrep、CodeQL       |
| 依存関係   | ライブラリの脆弱性検出（SCA）       | Trivy、Dependabot     |
| Git    | 秘密情報・認証情報の混入検出         | Gitleaks             |
| ビルド    | コンテナイメージ検査             | Trivy                |
| インフラ構築 | Terraformの設定不備検出       | Checkov              |
| テスト    | 稼働中のWebアプリへの攻撃検証（DAST） | OWASP ZAP            |
| デプロイ   | イメージ署名・検証              | Cosign               |
| 運用     | 不正アクセス・IAM悪用検知         | GuardDuty、CloudTrail |
| 改善     | 脆弱性修正・回帰テスト            | pytest、Playwright    |

## IAMの変更を検査する

| リスク                   | DevSecOpsによる対策               |
| --------------------- | ---------------------------- |
| AWSアクセスキーをGitにコミット    | Gitleaksで検出・CI停止             |
| Terraformで過剰なIAM権限を付与 | Checkovによる検出・ポリシーテスト         |
| CI/CDの認証情報が漏洩         | OIDCによる短期認証情報への移行            |
| ECS Task Roleが過剰権限    | IAM Access Analyzer・権限テスト    |
| コンテナに脆弱性が存在           | Trivyで検出・重大度に応じデプロイ停止        |
| GKEの権限分離が不十分          | Kubernetesポリシー検証             |
| 本番でIAM認証情報が悪用される      | GuardDuty・CloudTrailによる検知・調査 |

つまり、**人間が毎回注意することに依存せず、危険な変更を仕組みとして検出・阻止する**わけです。

## 回帰テストから運用まで

1. 企業AのEditorによる更新は成功し、同社のViewerと企業BのAdminによる更新は拒否されることをテストデータで確認する。
2. API応答、保存された資料、監査ログを照合する。期待と異なる結果は修正後も同じ条件で確認できるテストに残す。
3. プルリクエストでテストと静的検査を実行し、デプロイ対象のイメージを検査・署名する。
4. デプロイ後の権限変更や検知結果は運用監視で追跡する。

## 学習用ツールの優先度

| 優先度 | ツール                 | 対象              |
| --- | ------------------- | --------------- |
| S   | OWASP ZAP           | Webアプリ攻撃検証      |
| S   | Gitleaks            | 認証情報漏洩          |
| S   | Trivy               | コンテナ・依存関係       |
| S   | Checkov             | Terraform・IAM設定 |
| S   | Semgrep             | ソースコード          |
| S   | pytest              | セキュリティ回帰テスト     |
| A   | IAM Access Analyzer | AWS権限分析         |
| A   | GuardDuty           | AWS脅威検知         |
| A   | Kyverno             | Kubernetesポリシー  |
| A   | Falco               | コンテナ実行時の異常検知    |

[学習計画に戻る](./マルチテナント資料管理アプリのセキュリティ学習計画.md)
