---
name: wechat-channels-draft
description: 使用 OpenCLI 将本地视频、短标题、文案、话题和 3:4 自定义封面保存到微信视频号助手草稿箱，重开核对并静音试播，单独报告 AI 标注是否保留。适用于“上传视频号草稿”“微信视频号只存草稿”“视频号上传前预检”。不用于公众号草稿、下载、写文案、正式发表或定时发表。
---

# 微信视频号草稿

只操作[视频号助手草稿箱](https://channels.weixin.qq.com/platform/post/draftListManager)和本次视频编辑页。不要点发表、手机预览、定时、删除、放弃，或自动勾选原创和其他权益。保存草稿不触发发布后清理。不要直接运行默认会发表的 publish 命令。

## 权限和准备

- 询问可行性、整理流程或预检只执行离线 `plan`。明确要求将指定视频存入视频号草稿即可按授权完成，不重复询问。涉及不同账号、其他稿件或歧义版本时先核实。登录由用户在官网扫码，禁止输出二维码、账号、Cookie、令牌或私有链接。
- 使用 Python 3.10+、Pillow、ffmpeg、OpenCLI 与连接 Chrome 的扩展。已在 OpenCLI 2.0.3 实测。遵守当前环境的浏览器和权限要求，不修改浏览器权限。网页控件、比例和登录状态以当前账号为准。
- 按工程约定复核画面、音轨、标题、正文、话题、封面、来源权利和元数据。技术预检不能替代人工审看。保持不定时，默认关闭自动带入的位置。正文需要 AI 披露时保留文字说明，同时选 `--declaration ai`。确实无需变更标注时可用 `--declaration unchanged`。
- 实测两次保存“含AI生成内容”后，重开均回到“选择视频标注”。**每次回读单独核实**。若 `needs_ai_check`，告知用户在最终发表前重新选择并确认此标注，禁止宣称标注已保存或所有检查已通过。保留原稿，不为此重复提交或清除标注。文字说明与平台标注分别检查。

## 输入

工程根目录可提供 `本期配置.json` 或 `视频号发布/素材清单.json`，后者优先。使用 `channels` 下的 `video`、`title`、`body`、`cover` 相对路径和可选的顶层 `sha256` 路径映射。也可用四个同名参数分别指定路径。未指定时匹配根目录唯一 MP4 和 `视频号发布/` 下的 `标题.txt`、`文案.txt`、唯一名称含“封面”的 3:4 JPEG/PNG。多版成片按用户确认的版本明确指定，不按时间猜。缺少校验基准时人工核对，冲突时停止。

短标题通常 6–16 字。文案是完整 UTF-8 纯文本，话题如 `#插画 #教程` 用空格分隔。封面为个人主页和分享卡片使用的 3:4 设计。不要把视频首帧当成已应用的自定义封面。

## 执行

设 `SKILL_DIR` 为本文件所在目录、`PROJECT` 为工程绝对路径。下例适用于含 AI 内容的视频。每次单独执行一个动作，参数保持一致。

**一键安装环境**。优先检查本机[安装器](https://github.com/skystmm/sph-work-skills#一键安装)生成的启动器。Windows 使用 `& "$env:LOCALAPPDATA\sph-drafts\drafts.cmd" channels plan --project $PROJECT --video $VIDEO --declaration ai`，macOS 使用 `"$HOME/.local/share/sph-drafts/drafts" channels plan --project "$PROJECT" --video "$VIDEO" --declaration ai`。使用实际的工程路径、定稿相对路径和声明。自定义运行目录按安装结果替换。授权后沿用同一入口和参数，按下文替换动作。手动安装见下方命令。

**Windows PowerShell** 按[安装说明](https://github.com/skystmm/sph-work-skills#windows-powershell)设置 `$Python` 和 `PATH`，将 `$SKILL_DIR` 指向本文件所在目录，`$PROJECT` 指向工程绝对路径。将 `$VIDEO` 设为已确认成片的相对路径。文本和 JSON 使用 UTF-8。检查网页时用 `opencli.cmd`，截图存入 `$env:TEMP` 下的私有临时目录。

```powershell
$ScriptPath = Join-Path $SKILL_DIR 'scripts\draft.py'
$DraftArgs = @('--project', $PROJECT, '--video', $VIDEO, '--declaration', 'ai')
& $Python -B $ScriptPath plan @DraftArgs
```

获得上传授权后用 `& $Python -B $ScriptPath open @DraftArgs --execute`，后续将 `open` 换成表中相应动作，逐项核对。只读检查用 `& $Python -B $ScriptPath status @DraftArgs`。

**Bash / Zsh**

```bash
WX=(python3 -B "$SKILL_DIR/scripts/draft.py" --project "$PROJECT" --declaration ai)
"${WX[@]}" plan
```

明确授权后执行 `"${WX[@]}" open --execute`。再把 `open` 换成表中动作，逐项核对。只读查看已记录会话用 `"${WX[@]}" status`。脚本输出主会话 `session` 和核验会话 `review`，两者需同一账号。

| 动作 | 操作和检查 |
| --- | --- |
| `open` | 先从草稿箱检查原数量及是否已有相同文案，再打开空白页。核对账号无误。需扫码时等用户登录，再用 `resume --execute` 复核原会话。如果登录后跳至首页，在同一会话重新打开对应的官方草稿箱或投稿页。 |
| `prepare` | 选“不显示位置”，上传并核对时长与尺寸，写短标题、描述和话题，按需选“含AI生成内容”。加载定制封面。必须目视对照主图、个人主页和分享卡片两处预览。 |
| `apply` | 仅点击封面弹窗“确认”。检查编辑页缩略图确实与定稿一致，无错图、首帧回退或重要区域裁切。核实所有字段和网页上传、转码状态。可播放也可能只是本地预览，不单凭播放成功认定上传完成。 |
| `save` | 在独立会话复核原数量和无同文案，再在原页面只点一次“保存草稿”。核对列表恰好新增一项且文案唯一匹配。即使仍停留在编辑页，也禁止重复点击保存。若回执不明，用 `check --execute` 仅重查列表。 |
| `reopen` | 在核验会话只点唯一匹配稿的“编辑”。检查短标题、正文含换行、话题、位置和视频尺寸。目视对照草稿卡及重开缩略图。图片重采样后分辨率可能不同。 |
| `verify` | 保持核验页在前台，静音短播并恢复位置。分别回报试播结果、封面及字段、标注、草稿数量和未发表状态。重开已保存的稿件后无需再点保存。 |

用 `opencli browser --session "$SESSION" screenshot "$PRIVATE_TMP/preview.png"` 在本机私有临时目录检查预览。截图仅供本地核验。交付凭证时仅截取目标稿件，避开头像、账号、位置等，勿将用户数据写入 Skill。

## 中断和故障

- 在工程 `work/wechat-channels-draft/` 记录视频摘要、会话名、阶段和校验字段。用 `status` 核对现场。遇到已有同文案、分页不完整、容量警告、账号变化、写入结果不明确时立即停止自动写入，只读核实。如已有草稿回读凭证，即使脚本没有状态记录也要先确认草稿箱。禁止删除状态强行重试。不同文案的相同视频仍需人工核查。
- 确保使用原会话和官方页面。脚本对指定素材分块并校验 SHA-256，单文件内存预算 256 MiB。超出预算可用原生文件选择，沿用相同检查。遇到权限拒绝或验证码保留现场并说明。
- 常见问题是文件已选中但封面仍为首帧。封面控件位于微前端内，使用文件控件所属窗口的 File、DataTransfer 和 Event。脚本检查上传缩略图和两处预览，不能仅凭文件名或预览尺寸确认成功。失败只在当前编辑器排查该字段，勿重传视频。
- `save` 后若有弹窗，先确认仅涉及存草稿。不可改用模糊的“提交”按钮。未看到新增草稿或回读有差异时，报告实际状态和缺失项，不假定失败或成功。
