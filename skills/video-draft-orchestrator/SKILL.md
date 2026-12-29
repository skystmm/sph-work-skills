---
name: video-draft-orchestrator
description: 一键编排小红书、抖音、微信视频号的多平台视频草稿。用户说“三平台一键存草稿”“把这期视频推到三个平台草稿箱”“三端上传预检”“补跑失败平台”或明确要求多个平台分别保存视频、标题、文案和封面时使用。复用三个本地草稿 Skill，只暂存并重开核验。单平台交给对应 Skill。正式发布、定时、公众号、图文笔记和只写文案不适用。
---

# 三平台视频草稿编排

用户发一次指令，助手负责识别当期成片、运行编排、检查页面和汇总结果。明确要求将本期视频推到三平台草稿箱即已授权存草稿，无需逐项向用户要确认。仅询问能力、编写 Skill 或要求检查时，只执行离线预检。登录验证由用户在官方页面完成。不要触发发表、定时发布、删除、放弃、覆盖已有草稿、原创权益勾选或发布后工程清理。

## 调用关系

按本次涉及的平台读取下列同级 Skill，使用各自已安装的 `scripts/draft.py`。本编排只组织动作，保留各自的账号、素材、隐私、上传、回读和中断处理要求。需要 Python 3.10+、Pillow、ffmpeg、OpenCLI、Chrome 和已连接的扩展。缺少依赖时标明受影响的平台，不临时改走直接发布命令。

| 平台 | 同级 Skill | 工程内默认文件 | 重点 |
| --- | --- | --- | --- |
| 小红书 `xhs` | [xiaohongshu-draft](../xiaohongshu-draft/SKILL.md) | 小红书发布/标题.txt、正文.txt、3:4 封面 | 原生话题逐个匹配。当前浏览器本地草稿，满额停止。清除浏览器数据会删除草稿。 |
| 抖音 `douyin` | [douyin-draft](../douyin-draft/SKILL.md) | 抖音发布/标题.txt、文案.txt、3:4 竖封面、4:3 横封面 | 保护原暂存，核对双封面，重开后检查段首星号、空行和话题末字。 |
| 视频号 `channels` | [wechat-channels-draft](../wechat-channels-draft/SKILL.md) | 视频号发布/标题.txt、文案.txt、3:4 封面 | 关闭位置，核对短标题、个人主页和分享卡片。重开后独立核实 AI 标注。 |

## 选材和预检

- 确认目标工程、成片版本和目标账号。按项目约定复核画面、音轨、标题、文案、话题、封面、元数据和 AI 披露。只用已确认的对外素材，不把置顶评论、内部记录或其他平台的文案拼入正文。
- 优先使用明确指定的 `--video`，再看可选工程文件 `三平台草稿.json` 中的 `video`，或各平台清单一致的成片指针，最后才用工程根目录唯一 MP4。多个候选不按时间猜。核对每个平台的 `files` 和 `missing_hashes`，缺少校验基准时对照定稿。相同视频三端共用，标题、文案和封面按各自路径读取。
- 通常不用建新配置。原工程的 `本期配置.json`、`视频号发布/素材清单.json` 和默认目录均由子 Skill 读取。非标准路径可用工程根目录 `三平台草稿.json` 局部覆盖，键名见下方。路径相对工程根目录。只有用户明确要求共用某项素材时才跨平台引用。不允许在配置中写命令、登录信息、发布或定时选项。
- 含 AI 生成内容用 `--declaration ai`。确实无需变更声明才用 `unchanged`，不会清除已有声明。各平台可在自己的配置内显式指定 `declaration`，优先于全局设置。按实际情况核对，不推断所有视频都含 AI。

```json
{
  "video": "成片.mp4",
  "xhs": {"title": "小红书发布/标题.txt", "body": "小红书发布/正文.txt", "cover": "小红书发布/封面.png"},
  "douyin": {"title": "抖音发布/标题.txt", "body": "抖音发布/文案.txt", "portrait": "抖音发布/竖封面.png", "landscape": "抖音发布/横封面.png"},
  "channels": {"title": "视频号发布/标题.txt", "body": "视频号发布/文案.txt", "cover": "视频号发布/封面.jpg"}
}
```

## 一次启动，由助手核验

把 `SKILL_DIR` 设为本文件所在目录，`PROJECT` 设为工程目录。下例适用于含 AI 的视频。默认仅离线 `plan`。如需指定版本，两条命令使用相同的 `--video`。限定平台或补跑用 `--only xhs douyin` 等参数。

**一键安装环境**。优先检查本机[安装器](https://github.com/skystmm/sph-work-skills#一键安装)生成的启动器。Windows 使用 `& "$env:LOCALAPPDATA\sph-drafts\drafts.cmd" plan --project $PROJECT --video $VIDEO --declaration ai`，macOS 使用 `"$HOME/.local/share/sph-drafts/drafts" plan --project "$PROJECT" --video "$VIDEO" --declaration ai`。使用实际的工程路径、定稿相对路径和声明。自定义运行目录按安装结果替换。授权后沿用同一入口和参数，按下文替换动作。手动安装见下方命令。

**Windows PowerShell** 按[安装说明](https://github.com/skystmm/sph-work-skills#windows-powershell)设置 `$Python` 和 `PATH`，将 `$SKILL_DIR` 指向本文件所在目录，`$PROJECT` 指向工程绝对路径。文本和 JSON 使用 UTF-8。检查网页时用 `opencli.cmd`，截图存入 `$env:TEMP` 下的私有临时目录。

```powershell
$Orch = Join-Path $SKILL_DIR 'scripts\orchestrate.py'
& $Python -B $Orch plan --project $PROJECT --declaration ai
```

预检通过且已获授权后，在同一交互终端执行 `& $Python -B $Orch run --project $PROJECT --declaration ai --execute`。

**Bash / Zsh**

```bash
python3 -B "$SKILL_DIR/scripts/orchestrate.py" plan --project "$PROJECT" --declaration ai
python3 -B "$SKILL_DIR/scripts/orchestrate.py" run --project "$PROJECT" --declaration ai --execute
```

1. 检查预检输出，尤其是共同成片摘要、三套文件路径和 `prior_review_required`。旧回读截图、草稿卡片或旧记录即使没有新状态文件也要核实，不要重传。先解决可自行修复的缺项。单个平台预检失败不影响其他已获授权且无误的平台，公共成片不明确时全局停止。
2. 用户明确授权上传后，**由助手**通过交互终端启动一次 `run`。用 `exec_command` 的 `tty:true`，按环境要求申请浏览器操作权限。用同一终端的 `write_stdin` 接续。按小红书、抖音、视频号顺序处理，不并行争用前台。看到上传日志时等待下一条 `review`，不要提前答复。
3. `review` 是给助手的检查点。按 `inspect` 用返回的 `session` 检查实际页面，可通过 `opencli browser --session "$SESSION" screenshot "$PRIVATE_TMP/preview.png"` 在本机私有临时目录核对。检查正确账号、空白表单和原草稿保护，实际图像与定稿一致、无裁切或首帧回退，标题正文及话题、声明、未定时和上传完成状态。重开后复核并保持播放器前台。只在该项通过后向原终端写入一行 `ok`。**不把这些检查转交给用户，不批量写入或管道自动回答。**
4. 特殊回应只从当前 `allowed` 中选。旧凭证明确属于其他视频才用 `unrelated`。抖音第一次重开后仅当 `stars=true` 且其他字段核对无误时可用一次 `repair`。不确定或本期已上传用 `skip` 保留该端并继续下一端。用户取消、共同成片有问题或涉及未授权操作时用 `stop`。要求扫码时仅告知对应平台，勿展示账号、二维码、令牌或其他草稿。完成登录后按子流程继续。
5. 脚本按视频摘要复用子流程状态。任一平台异常均先查其原会话与草稿列表，禁止清状态从头重试。已完成的平台自动跳过，已暂存但回读未完成的从原阶段继续。写入结果不明时保留现场，视频号 `check` 只查列表，不会再点保存。单端补跑仍需遵守子 Skill 的恢复规则。仅凭成功点击不算保存。

## 交付

汇总三端各自的状态、封面、试播、标注与未完成项。报告存于 `work/video-draft-orchestrator/<视频摘要>.json`，只记阶段和结果，不存正文或登录信息。退出码 0 表示目标流程已完成或此前已完成，2 表示存在待核查项，3 表示视频号 AI 标注待复核，130 表示中断。区分本次实测和历史跳过。若视频号返回 `needs_ai_check`，明确说明重开未见“含AI生成内容”，正式发表前需再次选择并核对，不为此重复提交草稿。不要承诺手机同步或发布审核通过。
