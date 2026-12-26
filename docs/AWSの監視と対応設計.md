# AWSの監視と対応設計

ECSを使う学習環境では、AWSの標準サービスでIAM・認証情報・設定変更を観測し、独自の判定や通知処理をLambdaで補う。検知から調査・復旧までを1件の変更で追えることを目標にする。

![セキュリティ監視の参考図1](./image-3.png)

![セキュリティ監視の参考図2](./image-4.png)

## 監視対象とサービス

| 監視対象                  | AWS標準サービス           |
| --------------------- | ------------------- |
| IAMの過剰権限              | IAM Access Analyzer |
| IAM認証情報の不審な利用         | GuardDuty           |
| IAM Policyの変更         | CloudTrail          |
| Trust Policyの変更       | CloudTrail          |
| Parameter Storeへのアクセス | CloudTrail          |
| Secrets Managerへのアクセス | CloudTrail          |
| セキュリティ設定の逸脱           | AWS Config          |
| コンテナイメージの脆弱性          | Amazon Inspector    |
| セキュリティ検知結果の集約         | Security Hub        |
| 組織全体の権限制限             | Organizations SCP   |

SCPは組織の権限上限を定める予防策として使う。CloudTrailの操作記録、GuardDutyの検知結果、Configの設定評価を用途に応じて使い分ける。

## 変更を1件追跡する

1. 学習用タスクロールの信頼ポリシーを更新し、対象ARN、変更時刻、変更者を記録する。
2. CloudTrailの対象イベントをEventBridgeで振り分ける。Lambdaで現在の設定を読み、承認済み条件との差分を通知する。
3. 担当者が差分を確認して設定を戻し、通常の資料取得と監査結果を再確認する。検知時間と復旧時間を記録する。

## LambdaとKubernetesの選択

| セキュリティ要件            | Lambda中心 | K8S Operator |
| ------------------- | -------- | ------------ |
| IAM権限変更の検知          | ◎        | ○            |
| IAM認証情報の不正利用検知      | ◎        | ○            |
| Secrets取得の監視        | ◎        | ○            |
| Parameter Store変更監視 | ◎        | ○            |
| S3公開設定の監視           | ◎        | ○            |
| 定期的な権限監査            | ◎        | ◎            |
| イベント駆動型の自動修復        | ◎        | ○            |
| 宣言的な状態の維持           | ○        | ◎            |
| 複数リソースの依存関係管理       | ○        | ◎            |
| マルチクラウドの統一制御        | ○        | ◎            |
| 運用負荷の低さ             | ◎        | △            |
| セキュリティ基盤自体の攻撃面の少なさ  | ◎        | △            |

※Lambda側はEventBridge・AWS Config・Step Functions等との組み合わせを前提としています。評価は今回の案件構成に対する私の設計判断です。

IAM変更の検知と通知はAWS上で開始する。複数クラウドのポリシーを共通化したい場合や、宣言した状態を継続して維持すること自体を学ぶ場合は、[ACKとOperatorの実習](./KubernetesによるAWS設定監査と管理の実習.md)へ進む。既存GKEの活用、専用EKSの新設、Step Functionsの導入は運用体制と対応手順の複雑さを踏まえて判断する。

[学習計画に戻る](./マルチテナント資料管理アプリのセキュリティ学習計画.md)
