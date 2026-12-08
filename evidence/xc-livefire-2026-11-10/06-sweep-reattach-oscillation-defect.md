# m3 live 轮缺陷④：对账红面关卡后重立振荡（#630/#631/#632 实证）

**发现**：2026-11-11 05:05-05:17Z（live 恢复审计收口后第一轮对账）。
**前置**：缺陷③修复（PR #627，merge ac5cea0 04:52:04Z）后审计面首次全链工作：
#620/#621/#622 于 05:05 全部自动关闭（#622 恢复评论 run 42945892168 success，
05:05:05Z——task 上下文重建后自愈达成）。

## 振荡链实拍（两轮 live dispatch）

1. 05:05 轮（run 42962739817，live）：审计关 #620/#621/#622；
   同轮红面（盲区②）用窗内旧红 run **重立** #630（ci-ok@42833677816）、
   #631（quality-gate@42833677816）、#632（xc-livefire-red-01@42944114983）。
2. 05:11 轮（run 42964038802，live）：审计关 #628（BS 旧红）；红面双闸命中
   #628/#629 追帧＋零 diff 空编辑（ride-along）；再立新一代卡……
3. 推演：只要旧红 run 未滑出 24h 窗，**每 tick 关一张立一张**，30 分钟一张
   永续（活跃失败防重放按 signal-set 只挡同 run，新立卡台账户空）。

## 根因（两点叠加）

- **红面无现态守卫（主因）**：盲区②按窗内红 run 逐失败 job 立卡，不判该源
  是否已有更新的主线实例（审计绿判认的最新实例语义红面不知道）——审计判
  「最新实例 success→关卡」与红面判「窗内有旧红→立卡」互相矛盾。
- **双闸写面忽略静默信号（ride-along）**：双闸改写体 `_, new_body =
  frames_next_action(...)` 弃掉 action=None 信号，signal-set 无变化也执行
  gh issue edit（零 diff body 空编辑，#629 实测两次）。

## 修复（本 PR）

- **红面活跃性守卫**：先建 wf_latest（各 workflow 主线面最新 completed
  实例，主线口径同红面：headBranch==default_ref，droid-task 另认
  repository_dispatch）；红 run 仅当 `wf_latest[wf] is r`（自身就是源现态）
  才进立卡/追帧面——新实例存在时旧红失败面不再承接（新实例自身失败由其
  job 集进 best，语义无损；红面与审计面的「最新实例」口径单源化）。
- **双闸静默收口**：`frame_action, new_body = frames_next_action(...)`，
  None → decision={"action":"none"} 不产写动作（对齐模块面 decide() 语义）。
- 回归锁：`test_sweep_red_face_liveness_guard_recent_instance_wins`（锚
  wf_latest 先于 best＋is not r 守卫）、`test_double_gate_silent_on_
  unchanged_signal_set`（锚静默信号消费＋none 分支）。

## 与缺陷③的关系

缺陷③修「审计认不出自己的卡」→ 审计开始真关卡；缺陷④是关卡面激活后暴露
的对面缺口（红面不知道源已转绿）——两缺陷同一语义轴（**最新实例现态**）
的两面，本轮一并单源化。
