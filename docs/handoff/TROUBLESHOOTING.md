# Troubleshooting — Mac Studio / Colima

## 1. `docker compose`が見つからない

Homebrew版ではDocker CLIとComposeが別Formulaの場合がある。

```bash
brew install docker docker-compose
mkdir -p ~/.docker/cli-plugins
ln -sfn "$(brew --prefix docker-compose)/bin/docker-compose" \
  ~/.docker/cli-plugins/docker-compose

docker compose version
```

## 2. Docker daemonへ接続できない

```bash
colima status nexus-admin-twin-lab
docker context ls
docker context use colima-nexus-admin-twin-lab
docker info
```

Named profileのContext名が異なる場合は、`docker context ls`の実値を使う。
`DOCKER_HOST`を常時exportせず、まずDocker Contextを正す。

## 3. Colima profileを作り直したい

データを失うため、Volume Backupなしに削除しない。

```bash
colima stop nexus-admin-twin-lab
colima delete nexus-admin-twin-lab
```

削除前にPostgreSQL dump、Evidence、NATS dataの保全を確認する。

## 4. Imageが`no matching manifest for linux/arm64`になる

1. `docker buildx imagetools inspect <image>`または`docker manifest inspect <image>`
2. arm64対応Tagが別にないか確認
3. Source build可能か確認
4. 特定Imageだけ`platform: linux/amd64`を検討
5. VZ Rosettaを使う場合は専用ADRとPerformance Test

全stackをamd64へ変更しない。

## 5. Microcksだけ起動しない

確認：

```bash
docker compose -f compose.yaml -f compose.microcks.yaml ps
docker compose -f compose.yaml -f compose.microcks.yaml logs --no-color microcks
curl -fsS http://127.0.0.1:8585/api/services
```

ARM64非対応の場合、Microcksだけ限定Rosettaを検討する。Microcksを除外しても、
Kernel／Provider API／S4評価は維持できるため、原因を隠してPASSにしない。

## 6. `host.docker.internal`でMicrocks Importに失敗

現行Import scriptはCLI ContainerからHost port 8585へ接続する。
Colimaで解決しない場合は、次の順で修正する。

1. `host.docker.internal`の名前解決をContainer内で確認
2. `--add-host=host.docker.internal:host-gateway`の挙動確認
3. CLIをCompose network内のserviceとして実行
4. `http://microcks:8080/api/`を使用

最終形ではImportをCompose network内で完結させる方が再現性が高い。

## 7. PostgreSQL 18 Volume問題

現行Composeは`/var/lib/postgresql`へVolumeを割り当てる。
旧VersionのVolume layoutと混在させない。新規Named Volumeで開始し、
Upgrade試験は別Gateとする。

```bash
docker compose logs --no-color postgres
docker compose exec postgres pg_isready -U atl -d admin_twin_lab
```

## 8. Port競合

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
lsof -nP -iTCP:8585 -sTCP:LISTEN
```

WorktreeごとにComposeを動かす場合は、`COMPOSE_PROJECT_NAME`とPort Overrideを分ける。
Shared stackのPortを勝手に変更しない。

## 9. Playwright browserがない

```bash
source .venv/bin/activate
python -m playwright install chromium
```

初期GateはHost BrowserからContainer Appへ接続する。App container内にBrowserを入れない。

## 10. AppはhealthyだがDBに反映されない

確認：

```bash
docker compose exec app env | grep '^ATL_'
docker compose exec app python -m nexus_admin_twin_lab --help
docker compose logs --no-color app postgres
```

`ATL_DATABASE_URL`がPostgreSQLを指していること、Migrationが実行されたこと、
SQLite fileへfallbackしていないことを確認する。

## 11. NATSはhealthyだがEventが流れない

v0.4.0 baselineでは正常な既知制約である。Outbox Publisherが未実装のため、
ConnectivityだけではEvent integration PASSにしない。

## 12. ValkeyはPONGだが二重実行される

v0.4.0 baselineではDistributed Lockが未実装である。ConnectivityだけではLock Gate PASSにしない。

## 13. RuntimeからInternetへ到達できる

Compose networkが`internal: true`になっているか確認する。Build時のInternet接続と
Runtime egressを分ける。Runtime appから外部Vendor URLへ到達できる場合はSecurity Gate FAIL。

## 14. Colimaが重い

```bash
colima status nexus-admin-twin-lab
docker stats --no-stream
```

初期値12 CPU／24 GiBで不足する証拠がある場合だけ増やす。Mac Studioの全Memoryを
割り当てず、HostのCodex、Browser、Local LLMに余裕を残す。
