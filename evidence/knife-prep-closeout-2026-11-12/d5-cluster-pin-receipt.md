# D5 集群侧镜像钉版 · 施工回执（件1，d5-image-pin-cluster）

施工时点：2026-11-12 11:17–11:25（Asia/Shanghai）；apply 时间戳 2026-11-12T03:19:07Z（UTC，kubectl managedFields 记录）。
执行人：Droid mission worker（mission b26a685d · d5-image-pin-cluster）。

## 1. 指纹实取（VAL-D5-001）

- 施工时点在跑 pod：`arc-pve-02-runner-zsk7m`（[REDACTED-HOST]，13m age，1/1 Running）
- imageID 实取命令：`kubectl -n arc-runners get pod <pod> -o jsonpath='{.status.containerStatuses[0].imageID}'`
- **钉版指纹（pod 为准）**：`sha256:0c00f0f3e34334498aecd83a7fba29294219e63edba635d166a39f6a15ef357f`
- registry `:latest` 解析（node11 docker 凭证通道，`docker manifest inspect -v`）：Descriptor digest = `sha256:0c00f0f3…`（application/vnd.docker.distribution.manifest.v2+json，amd64/linux 单架构 manifest）

**勘误（重要，覆盖勘察口径）**：勘察所称不一致指纹 `sha256:8c882e43…` 经结构核验为该镜像的 **config blob digest**（mediaType `application/vnd.docker.container.image.v1+json`，出现在 SchemaV2Manifest.config 路径），**不是 manifest digest**。施工时点 pod imageID == `:latest` manifest digest，两者一致，不存在待升级差。登记册已备注勘误。skopeo/buildx 在 node11 不可用（docker 版不支持 buildx），用 docker manifest inspect 替代，属工具降级非结论降级。

## 2. 施工宿主自证（回应 Notion D5 包「同名异机」补正）

`ssh node11` = `~/.ssh/config` → `root@[REDACTED-IP]:22`（1Password SSH Agent）。远端实证：
- hostname `VM-0-8-ubuntu`；Tailscale 名 `[REDACTED-HOST]`（[REDACTED-IP]）；wg-hub [REDACTED-IP]
- `kubectl get nodes`：`[REDACTED-HOST]`（control-plane）Internal-IP=[REDACTED-IP] == 本机 wg-hub 地址；`[REDACTED-HOST]`（worker，[REDACTED-IP]）＝ runner pod 落点
- 本机 `k3s` systemd 服务 active；kubectl 为 k3s symlink（自动 /etc/rancher/k3s/k3s.yaml）

结论：**ssh 别名 node11 就是 k3s control-plane [REDACTED-HOST] 本尊**，非同名异机；两处声明文件确在该机 `/root/` 下在位（路径清单见下）。Notion「node11 只有 Kong」之说不适用于此别名。

## 3. 备份（VAL-D5-002 前置）

`TS=20261112-1117`，`cp -a` 副本 + sha256 双向核验（副本==原件）：
- `/root/dr-staging/manifests/04-ars.yaml.bak-20261112-1117`（sha256 改前 `51ea2366…05971`）
- `/root/arc/values-infraro.yaml.bak-20261112-1117`（sha256 改前 `73a46645…d548c`）

## 4. 改钉（两处同步，diff 预览确认只动目标行）

`/root/dr-staging/manifests/04-ars.yaml`（真源）L60-61：
- `image: ccr.ccs.tencentyun.com/k8s-runner/my-runner:latest` → `…my-runner@sha256:0c00f0f3e34334498aecd83a7fba29294219e63edba635d166a39f6a15ef357f`
- `imagePullPolicy: Always` → `imagePullPolicy: IfNotPresent`

`/root/arc/values-infraro.yaml`（参考面）L17/L19 同改；另将 L56 对齐基准注释行中的 `:latest+Always` 陈述同步更新为钉版事实（注释行，防漂移口径一致）。改后文件 sha256：04-ars=`76703bff…4e38f`、values=`b108aaa0…5bcf3`。

## 5. 应用（VAL-D5-002，禁 patch）

1. 预检：`kubectl apply --server-side --dry-run=server -f /root/dr-staging/manifests/04-ars.yaml` → `serverside-applied (server dry run)`
2. 实作：`kubectl apply --server-side -f /root/dr-staging/manifests/04-ars.yaml` → `autoscalingrunnerset.actions.github.com/arc-pve-02 serverside-applied`
3. 落地核验：live ARS `spec.template.spec.containers[0].image` == 钉版指纹、`imagePullPolicy` == IfNotPresent
4. **无 patch 痕迹**：managedFields 全景（apply 前=Apply(kubectl)/Update(manager)/Update(kubectl-patch)/Update(manager) 四条历史；apply 后 kubectl 条目 op=Apply time=2026-11-12T03:19:07Z，本次施工全程零 `kubectl patch`）
5. helm release `arc`（arc-systems，gha-runner-scale-set-controller 0.15.0，revision 1）施工前后对照未动

## 6. 验活（VAL-D5-003）

- apply（03:19:07Z）后旧 pod 被 controller 依新模板换代：`arc-pve-02-runner-tmznk`（03:19:21Z，过渡瞬间）→ 稳态 `arc-pve-02-runner-mqwlg`（03:19:39Z 起，[REDACTED-HOST]）
- **新 pod imageID == 钉版指纹**：`kubectl get pod arc-pve-02-runner-mqwlg … imageID` → `…my-runner@sha256:0c00f0f3e34334498aecd83a7fba29294219e63edba635d166a39f6a15ef357f` ✓
- 正常接单（真活 run 指针）：dispatch 真工作流 **run 43147439386**（Gate 2 - Cross-repository Inspection，workflow_dispatch，03:19:36Z 创建，job 于 03:19:40–03:20:09 在新 pod 时代执行）→ `conclusion=success`。https://github.com/hdot123/infraro-core/actions/runs/43147439386
- 稳态：单 pod Running，ARS phase=Running，ImagePullBackOff 零

## 7. 回退路径（回执写明，未执行）

需回退时（例如钉版指纹镜像在 CCR 被清理导致 ImagePullBackOff）：
1. `ssh node11`，两处恢复 `:latest`＋Always：`cp -a /root/dr-staging/manifests/04-ars.yaml.bak-20261112-1117 /root/dr-staging/manifests/04-ars.yaml && cp -a /root/arc/values-infraro.yaml.bak-20261112-1117 /root/arc/values-infraro.yaml`（备份即原样，含注释行旧口径）
2. `kubectl apply --server-side -f /root/dr-staging/manifests/04-ars.yaml`（仍走 server-side，禁 patch）
3. 新 pod 回到 `:latest` 拉取；恢复预期一分钟级；回退后核验 pod imageID 与 ARS template
（注：当前 `:latest`==钉版指纹，回退暂无实质差；未来 `:latest` 领先时的正规更新通道是 canary 仪式，不是本回退。）

## 8. 登记面（VAL-D5-006 集群侧半件）

- Notion 抽屉《基础层》→「k3s ARC 多仓维护定稿（2026-10-24）」页追加 **「11. 镜像钉版登记册」**（本册为首次创建；该页原为 10 节政策定稿，无既有登记册）。行内容：日期／旧引用（:latest+Always，注明原为浮动标签）／新引用（@sha256 全文）／验活 run 43147439386／执行人。备注行含指纹勘误＋宿主自证。页面 URL：https://app.notion.com/p/k3s-ARC-2026-10-24-403f9797e33381889b71c288683313e6
- SUMMARY（muse-vm `~/workspace/design-gap-hunt-2026-11-10/SUMMARY.md`）销账要素已备齐（本回执第 1/4/6/8 节即要素）：D5 处置包集群侧钉版落地＝2026-11-12，钉版指纹 `0c00f0f3…`，验活 run 43147439386，登记册行已落 Notion ARC 页第 11 节。**待 muse-vm 回写**（本机无 muse-vm 通道）。

## 9. 交接要点（给比对件 worker d5-pin-sentinel-workflow）

- repo variable `ARC_RUNNER_PINNED_DIGEST` 应设值 `0c00f0f3e34334498aecd83a7fba29294219e63edba635d166a39f6a15ef357f`
- **首轮预期修正**：勘察「`:latest` 领先」基于 config-blob 误读，实证当前 `:latest` manifest digest == 钉版 → 比对件首轮应为「一致静默绿」形态；《镜像新版待验》卡的「不一致开卡」形态只能等真实新版事件（或构造测试）自然验证
- CCR 解析通道（node11 实证）：`docker manifest inspect -v ccr.ccs.tencentyun.com/k8s-runner/my-runner:latest` 的 Descriptor.digest；CI 侧用 CCR_READER_TOKEN 走 registry API 时注意单架构 manifest.v2（非 index）
