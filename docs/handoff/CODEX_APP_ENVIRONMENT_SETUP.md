# Codex app Local Environment 設定

Codex appのProjectとして、次のフォルダを開く。

```text
/Users/tsinfra/Dev/Nexus-Admin-Twin-Lab
```

Codex appのLocal Environmentは、Project rootの`.codex`へ保存でき、Worktree作成時の
Setupと共通Actionを共有できる。設定はCodex appのUIから行い、未知の設定Schemaを
手書きしない。

## 1. Setup script

Setup scriptは各WorktreeのPython依存を整える。ColimaやShared Compose stackは
起動しない。Host共有RuntimeをWorktree Setupから変更すると競合するためである。

```bash
set -euo pipefail

PYTHON_BIN="$(brew --prefix python@3.13)/bin/python3.13"
"$PYTHON_BIN" -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e '.[dev,browser,postgres,nats,valkey,security]'
python -m playwright install chromium

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

python -m compileall -q src tests scripts
```

`.env.colima`やLocal-only secretsをWorktreeへコピーする場合は、Codex appの
Worktree include機能を使う。ただし実Credentialを置かない。

## 2. 推奨Actions

### Native Evaluation

```bash
source .venv/bin/activate
bash scripts/run_evaluation.sh
```

### Contract and S4

```bash
source .venv/bin/activate
PYTHONPATH=src python scripts/validate_contracts.py
PYTHONPATH=src python scripts/evaluate_s4.py
```

### Browser Gate

```bash
source .venv/bin/activate
BASE_URL=http://127.0.0.1:8080 PYTHONPATH=src pytest -m browser -q
```

### Compose Status

```bash
docker context show
docker compose ps
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/readyz
```

### Compose Logs

```bash
docker compose logs --no-color --tail=300
```

### Microcks Status

```bash
curl -fsS http://127.0.0.1:8585/api/services
```

### Diagnostics

引継ぎパッケージの`collect_diagnostics.sh`をRepositoryの`tools/handoff/`等へコピーするか、
絶対PathをActionへ登録する。

```bash
bash /path/to/handoff/scripts/collect_diagnostics.sh
```

## 3. LocalとWorktreeの使い分け

### Local

- Colima profileの所有
- Shared Compose stack
- Migration／Persistence
- Integration／Release
- Worktree差分のMerge

### Worktree

- NATS Outbox Publisher
- Valkey Lock
- Microcks tooling
- Browser runner
- Unit／Component test

Worktree内でShared Runtimeを使う場合は、Supervisorへ明示し、同時に破壊的操作をしない。

## 4. Codex permissions

CodexにはRepository内編集、test、Docker Compose操作を許可する。
次は自動許可しない。

- `docker compose down -v`
- `docker volume rm`
- `colima delete`
- `/Users/tsinfra/Dev`外の削除
- Keychain／Credential Storeの読出し
- 実SaaSへのNetwork access
- Homebrewの大規模Upgrade

## 5. 初回Prompt

`CODEX_APP_START_PROMPT.md`の全文を貼り付ける。Codexは`AGENTS.md`を自動で読むが、
最初のPromptでも目標リリース、Gate順、実Tenant禁止を明示する。
