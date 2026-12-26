# security-lab ドキュメント索引

## 一般公開の目的と失敗条件

目的は学習計画、判定条件は要件とテスト戦略、公開先での証跡はリリースRunbookから確認する。

一般公開に伴うセキュリティ要件を避け、非公開のままプロジェクトを完了扱いにすることは、公開サービスを守る技術力を第三者に示すという目的に対する重大な失敗とする。

企業AのEditorが登録した資料を同社のViewerが閲覧し、企業BのAdminによる取得を拒否できることが、最初の到達点。学習の全体像は学習計画、着手する機能と順序は実装ロードマップで確認する。

## 学習・設計の正本

| 文書 | 確認できること |
| --- | --- |
| [マルチテナント資料管理アプリのセキュリティ学習計画](マルチテナント資料管理アプリのセキュリティ学習計画.md) | 目的、時間配分、未確定事項 |
| [資料管理アプリの実装ロードマップ](資料管理アプリの実装ロードマップ.md) | 最初の8機能、ロール別の認可、実装の6段階 |
| [ワークロード別のIAM設計](ワークロード別のIAM設計.md) | API・バッチ・デプロイに割り当てる権限 |
| [セキュリティ検証項目一覧](セキュリティ検証項目一覧.md) | Core 20、機能別の防御と優先度 |
| [DevSecOpsと回帰テスト](DevSecOpsと回帰テスト.md) | 認可の回帰テストとCIで行う検査 |
| [AWSの監視と対応設計](AWSの監視と対応設計.md) | AWSでの変更検知、調査、復旧確認 |
| [KubernetesによるAWS設定監査と管理の実習](KubernetesによるAWS設定監査と管理の実習.md) | 監査Operatorの判定、EKSでのACK実習 |

## 設計を目的別に読む

| 知りたいこと | 入口 |
| --- | --- |
| 誰が何をできれば初期要件を満たすか | [01 要件](01_requirements.md) |
| 登録・閲覧時にどのサービスが認可し、データを渡すか | [02 アーキテクチャ](02_architecture.md) |
| テナント、ロール、資料、セッションはどう関係するか | [03 ドメインモデル](03_domain_model.md) |
| 各段階で何を準備し、何を確認するか | [04 ワークフロー](04_workflows.md) |
| 何をどこに保存し、企業単位で分離するか | [05 データモデル](05_data_model.md) |

学習範囲や設計の変更は該当する正本に反映し、関連する番号付き文書を同期する。実装状況はコード・設定と実行結果で確認する。[タスク台帳](tasks/README.md)には作業計画と検証結果を残す。

運用文書には[エラー方針](06_error_policy.md)、[テスト方針](07_test_strategy.md)、[リリース手順](08_release_runbook.md)がある。エージェントの作業規約は[共通ガイド](../AGENTS.md)と[Claude Codeガイド](../CLAUDE.md)を参照する。

## ハーネス（AI 制御）

AI エージェント制御の全体像は `.claude/README.md`。アーキ本体とその repo 固有 instantiation は `docs/specs/` に置く。

| ドキュメント | 役割 |
|---|---|
| [specs/kurosawa-thin-harness-architecture.md](specs/kurosawa-thin-harness-architecture.md) | Thin Harness アーキ本体（tool-agnostic マスター） |
| [specs/runtime-protocol.md](specs/runtime-protocol.md) | 実行手順と停止条件（repo 固有） |
| [specs/capability-boundary.md](specs/capability-boundary.md) | 保護 capability と permissions 写像（脅威モデル） |
| [specs/change-boundary.md](specs/change-boundary.md) | 保護パスと変更境界 |
| [specs/evidence-policy.md](specs/evidence-policy.md) | Evidence Level と done の下限 |
| [specs/judgment-memory.md](specs/judgment-memory.md) | 判断記憶のパイプライン |
| [templates/](templates) | 各 Layer のテンプレ（contract / weight-class / reality-check 等） |
| [decisions/decision-log.md](decisions/decision-log.md) | 判断日誌（trade journal、append-only） |
| [memory/](memory) | 蒸留済み判断記憶 |
