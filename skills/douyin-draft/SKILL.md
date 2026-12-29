---
name: douyin-draft
description: 把用户指定的本地视频、标题、文案、话题和横竖封面通过 OpenCLI 暂存到抖音创作者中心，按实际内容设置 AI 声明并重新打开核验。适用于“上传抖音草稿箱”“把这期推到抖音草稿”“只暂存不发布”和上传前离线检查。仅制作封面、写文案、获取他人作品、正式发布或定时发布时不使用。
---

# 抖音视频草稿

目标是[抖音创作者中心](https://creator.douyin.com/creator-micro/content/upload)网页端的「暂存离开 → 继续编辑」。不承诺同步手机草稿箱。全程不点发布、定时、放弃、删除，也不执行发布后清理。

## 选择素材与权限

- 先看当前工程约定及用户确认的版本。只询问确实无法从上下文判断的事项。询问可行性、要求写 Skill 或预检时仅做离线检查。用户已明确要求本期上传草稿即可执行，无需再次确认。涉及账号不明确、已有其他暂存或可能覆盖时先停。
- 按工程要求检查对外内容、脱敏、权利与文件元数据，人工核对画面、声音和两张封面。脚本只检查部分技术项。检查标题、正文、话题来自本期抖音定稿。不要把内部记录、置顶评论、其他平台的文案一起上传。按实际内容和已确认的披露选择 `ai`（内容由AI生成）或 `unchanged`（保留当前设置，不取消已有声明）。需要其他声明时单独核实。
- 已验证的本机组合为 Python 3.10+、Pillow、ffmpeg、OpenCLI 2.0.3、Chrome 和已连接的扩展。登录或验证由用户在官方页面完成。不导出 Cookie，不改扩展权限，不读取私有接口。浏览器操作用当前环境规定的授权方式。
- 使用对话里明确指定的目录和素材，不按最新文件时间选。相对路径以工程目录为基准。自动读取 `本期配置.json` 的 `douyin.video/title/body/portrait/landscape`，缺项查找根目录唯一 MP4、`抖音发布/标题.txt`、`文案.txt` 和文件名含“竖封面”“横封面”的图片。可用 `--video --title --body --portrait --landscape` 分别指定。多版视频必须明确选择。若有配置中的相对路径 SHA-256 则核对，缺少基准时人工确认，不自动更新定稿。

## 执行

把 `SKILL_DIR` 换成此文件所在目录。每次执行单个动作，所有动作沿用同一组路径和声明。标题和正文用 UTF-8 纯文本，话题保留在正文里。默认仅本地预检，不会联网。

**一键安装环境**。优先检查本机[安装器](https://github.com/skystmm/sph-work-skills#一键安装)生成的启动器。Windows 使用 `& "$env:LOCALAPPDATA\sph-drafts\drafts.cmd" douyin plan --project $PROJECT --video $VIDEO --declaration ai`，macOS 使用 `"$HOME/.local/share/sph-drafts/drafts" douyin plan --project "$PROJECT" --video "$VIDEO" --declaration ai`。使用实际的工程路径、定稿相对路径和声明。自定义运行目录按安装结果替换。授权后沿用同一入口和参数，按下文替换动作。手动安装见下方命令。

**Windows PowerShell** 按[安装说明](https://github.com/skystmm/sph-work-skills#windows-powershell)设置 `$Python` 和 `PATH`，将 `$SKILL_DIR` 指向本文件所在目录，`$PROJECT` 指向工程绝对路径。将 `$VIDEO` 设为已确认成片的相对路径。文本和 JSON 使用 UTF-8。检查网页时用 `opencli.cmd`，截图存入 `$env:TEMP` 下的私有临时目录。

```powershell
$ScriptPath = Join-Path $SKILL_DIR 'scripts\draft.py'
$DraftArgs = @('--project', $PROJECT, '--video', $VIDEO, '--declaration', 'ai')
& $Python -B $ScriptPath plan @DraftArgs
```

获得上传授权后用 `& $Python -B $ScriptPath open @DraftArgs --execute`，后续将 `open` 换成表中相应动作，逐项核对。只读检查用 `& $Python -B $ScriptPath status @DraftArgs`。

**Bash / Zsh**

```bash
DRAFT=(python3 "$SKILL_DIR/scripts/draft.py" --project "$PROJECT" --video "$VIDEO" --declaration ai)
"${DRAFT[@]}" plan
```

只有授权上传后才运行 `"${DRAFT[@]}" open --execute`。后续把 `open` 换为下表对应动作。检查状态用 `"${DRAFT[@]}" status`，只读当前会话。每次核对返回值，失败即保留现场，禁止批量串联或自动从头重跑。

| 动作 | 核对后再继续 |
| --- | --- |
| `open` | 只检查登录并打开上传页。在本机核对目标账号和空白上传区，不输出账号信息。确认无其他暂存且当前上传已获授权，再运行下一项。 |
| `prepare` | 上传视频、写标题、纯文本粘贴正文、按需设置声明并载入 3:4 竖封面。检查上传进度、文案及竖封面预览。 |
| `horizontal` | 确认竖图正常后切换横封面，载入 4:3 横图。等图像稳定，确认无裁切、错图、低清或上传报错。 |
| `apply` | 在封面编辑器点“完成”。核对两个缩略图以及页面检测提示，不把平台检测进度当成审核结果。 |
| `save` | 仅点“暂存离开”。必须在上传页看到“继续编辑”。 |
| `reopen` | 在同一会话紧接上一步，只重开本次刚保存的草稿。若中途切换账号或其他人操作过，先核对页面。核对标题、正文含换行和话题、双封面缩略图及声明。脚本校验比例，画面是否与本地定稿一致需目视检查。 |
| `verify` | 在前台静音短播并复位，比较实际时长和尺寸。关注 `played`、`body`、`dual` 和声明。 |
| `finish` | 核验通过后再次“暂存离开”，停在“继续编辑”的入口。 |

从脚本返回读取会话名，检查预览可用 `opencli browser --session "$SESSION" screenshot "$PRIVATE_TMP/preview.png"`。截图仅留本机私有临时目录，审看封面区域，勿对外展示含头像或账号的页面。查看后按需清理本次临时截图。不要把截图、网页内容或账号写进 Skill。

## 异常与恢复

- 网页提示“上次未发布”“继续编辑”时，不能新建覆盖或放弃旧稿。草稿列表命令报错也不能证明没有草稿。脚本在工程 `work/douyin-draft/` 以视频摘要保存操作阶段、会话标识和素材摘要。同一视频有记录时禁止重新上传。中断后用 `status` 和原页面核对，动作结果不明时先查页面，不删记录强行重试。若阶段与实际页面不一致，核实后只在原会话人工续做缺少的动作。
- 本流程通过指定文件的分块传输和网页拖放区上传，提交前校验内容。脚本的内存预算为单文件 256 MiB。较大文件改用网页原生选择，保持相同检查。权限被拒、页面改版、出现验证码或提示错误时停在当前页面，说明具体阻碍。不要靠修改权限、绕过验证或重复提交来推进。
- 富文本直接填充可能丢掉末字，空行重开后可能变成星号。先逐字核对。仅当 `reopen` 返回 `stars=true` 且前台播放信息、双封面内容及声明与本期一致，才执行一次 `repair --execute`，再依次 `save`、`reopen` 检查。其他差异或修复后仍异常时保留现场，告知用户差异，禁止盲改。
- 播放器黑屏、时长为空且 `visible=false` 时，仅激活这次的标签页，等待加载再运行 `verify`。不要重新上传。转码尺寸变化时先核对视频身份及播放效果，再如实报告。
- 回报网页端是否已经暂存、是否完成重开验证、标题正文话题、双封面、声明和试播结果。区分文本保留与平台话题识别、封面检测与发布审核。提供创作者中心入口，说明未发布、未定时及未验证项。
