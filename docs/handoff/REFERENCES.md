# Official Reference Register

本引継ぎで利用した、実装作業そのものに関する公式資料の種類を示す。
Codexは作業開始時に最新版を再確認し、Version、取得日、重要差分を
`artifacts/colima/<timestamp>/reference-register.md`へ記録する。

## OpenAI Codex

- Codex app overview
- Codex app local environments
- Codex app worktrees
- AGENTS.md instruction discovery
- Codex best practices

適用：

- ルート`AGENTS.md`を自動指示の正本とする
- Local ProjectがShared Runtimeを所有する
- Worktreeは独立実装へ限定する
- Setup／test commandをProject内に固定する

## Colima

- Colima README／installation
- Apple Silicon、VZ、VirtioFS、Rosetta options
- Named profiles
- Docker context integration

適用：

- Named profile `nexus-admin-twin-lab`
- `--arch aarch64 --vm-type vz --mount-type virtiofs`
- Native arm64を第一選択
- Rosettaは限定例外

## Microcks

- Microcks 1.14.0 release notes
- OpenAPI Webhooks
- OpenAPI Callbacks
- CLI／Import documentation
- Contract testing documentation

適用：

- Runtime 1.14.0固定
- CLI `latest`禁止
- Import／test resultをEvidence化
- MicrocksはContract Plane、PostgreSQLはCanonical State

## Container Images

各Imageについて、作業時点でRegistry ManifestとLicenseを確認する。

- Python official image
- PostgreSQL official image
- Valkey official image
- NATS official image
- Microcks Quay image

Manifestの推測は禁止。Hostで取得した実結果を保存する。
