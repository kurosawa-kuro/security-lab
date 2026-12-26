# AGENTS.md

## 一般公開の目的と失敗条件

エージェントは、ローカル初期実装の完了とプロジェクト全体の公開完了を別々に報告する。

一般公開に伴うセキュリティ要件を避け、非公開のままプロジェクトを完了扱いにすることは、公開サービスを守る技術力を第三者に示すという目的に対する重大な失敗とする。

AI コーディングエージェント（Claude Code / Codex / GitHub Copilot 等）共通の作業ガイド。
Codex は作業前にこのファイルを読むため、ここには repo 共通方針のみ記す。
ツール固有の指示は各ツールのファイル（例: Claude Code は `CLAUDE.md`）に置く。

## プロジェクト概要と作業の起点

security-labは、企業ごとの資料管理を題材に認可・IAM・監査を学ぶプロジェクト。[READMEの正本一覧](README.md#設計と検証の正本)から担当領域の文書を選ぶ。機能と実装順は実装ロードマップ、許可・拒否の検証方法は検証項目一覧と回帰テストの文書に従う。

- アプリの変更では、所属企業・利用者ロール・対象資料・操作を明記し、架空の資料で許可と拒否を対にして確認する。API応答、保存状態、監査ログを照合する。
- IAMの変更では、対象ワークロードが必要とする操作と拒否する操作を学習用環境で確認する。利用者のViewer・Editor・Adminと、ECSタスクやCI/CDの実行権限を区別する。
- Makefileの各ターゲットは現在ひな形。検証に使うコマンドの実体を確認し、実行した検査と結果を記録する。
## コーディング規約

- 既存のコード・命名・パターンに合わせる。新規導入より既存の再利用を優先する。
- 変更後はテストとフォーマッタを実行してから完了とする。
- 非機密の設定値は `env/config.yaml`、ローカル秘密情報は `env/secret.yaml`、チーム共有・本番クレデンシャルは Doppler (`doppler.yaml`)。秘密情報をコミットしない。

## ドキュメント

アプリの学習計画・設計・検証については、READMEに掲げた7文書を正本とする。
仕様レベルの変更は連動するドキュメントを同一 PR でまとめて直す。

## Codex / Claude Code

- `AGENTS.md` は Codex / 他エージェント共通ガイド。
- `CLAUDE.md` は Claude Code の司令塔。
- `.claude/rules/` と `.claude/skills/` は Claude Code 用。Codex が読む前提にしない。
- Codex 向けに永続させたい recurring な指摘やミス防止は、この `AGENTS.md` または nested `AGENTS.md` に小さく追加する。

## Harness（AI 制御一式）

- このリポジトリの AI 制御の全体像は `.claude/README.md`（Kurosawa Thin Harness Architecture の実装）。
- アーキ本体（tool-agnostic マスター）は `docs/specs/kurosawa-thin-harness-architecture.md`、repo 固有の脅威モデルは `docs/specs/{capability-boundary,change-boundary,runtime-protocol,evidence-policy,judgment-memory}.md`。
- permissions の ask/deny と保護パスは脅威モデルで決める。**他プロジェクトの設定をそのまま移植しない**。

## Task / Skill

- 一回性の作業計画・調査メモ・実装タスクは `docs/tasks/` に置く。
- Claude Code で繰り返し使う作業手順は `.claude/skills/` に置く（classify-task → create-task → scan-decisions → plan-skeleton → execute-task → verify-completion → review-task のライフサイクル）。
- Codex向けの探索手順は `.agents/skills/code-navigation/SKILL.md`。広い参照調査で必要になった時に読む。
- task note を仕様の正本にしない。アプリの確定事項は該当する正本に反映し、判断理由は `docs/adr/`、運用手順は `docs/runbooks/` に昇格する。

## 探索と出力量

GAS / Retoolを使う場合は[プラットフォームの入口](docs/runbooks/platforms.md)と対象ディレクトリのAGENTS.mdを読む。対象kindではgas-workflow / retool-workflowをCodexとClaudeの両方へ配布する。生成・ローカル検査・公開・実機受入を区別する。

小さな修正は`rg`と必要範囲の読取りを使う。RTKが利用可能ならGit status・Cargo test・pytest・ruff checkを明示的に圧縮できる。正確なdiff・全件一覧・診断原文が必要なら通常コマンドを使う。Serenaは既定無効で、参照調査が必要なセッションだけ有効化する。導入・実利用確認・復元・効果測定は[AIツールの運用手順](docs/runbooks/ai-coding.md)を参照する。
