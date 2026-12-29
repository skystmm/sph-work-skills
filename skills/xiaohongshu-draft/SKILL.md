---
name: xiaohongshu-draft
description: 使用 OpenCLI 把用户指定的本地视频、小红书标题、正文、原生话题及 3:4 自定义封面存入小红书创作服务平台的浏览器本地草稿箱，按实际情况标注 AI 内容并重开试播。适用于“上传小红书视频草稿”“把这期推到小红书草稿箱”“小红书只暂存不发布”和上传前预检。仅写文案、制作封面、图文笔记、采集、正式发布或定时发布时不使用。
---

# 小红书视频草稿

只做[小红书创作服务平台](https://creator.xiaohongshu.com/publish/publish?from=menu_left&target=video)的视频草稿。草稿保存在当前浏览器的当前用户配置中，清除浏览器数据会删除草稿。不要承诺手机端同步。禁止发布、定时、删除、放弃、清空草稿或触发工程发布后清理。

## 素材和授权

- 只问可行性、预检、整理流程时只做本地检查。用户已授权本期上传草稿即可做完整流程，不重复询问。执行前按项目约定复核成片、声音、封面、文字、话题、权利、隐私和文件元数据。脚本的哈希及尺寸检查不能替代审看。
- 找到用户确认的当期视频工程。优先按明确指定的版本选视频，不能按修改时间猜。读取 `本期配置.json` 的 `xhs.video/title/body/cover` 和相对路径 `sha256`。缺项时查找根目录唯一 MP4、`小红书发布/标题.txt`、`小红书发布/正文.txt`、该目录下唯一文件名含“封面”的 3:4 PNG/JPEG。可用 `--video --title --body --cover` 单独指定，以工程根目录为基准。缺少校验基准时人工确认，校验不符不上传。
- 使用 UTF-8 纯文本，标题单行。正文如含话题，留一个空行后在末行用单空格隔开，例如 `#插画 #拼贴`。不擅改正文、不截断、不替换同义话题。需要调整排版时先在临时副本核对，保留定稿。
- 依实际内容选择 `--declaration ai`（笔记含AI合成内容）或 `--declaration unchanged`（不修改已有声明）。其他声明需求须核实后在原编辑页处理。用户未指定时结合已确认的内容和披露判断。
- 依赖 Python 3.10+、Pillow、ffmpeg、OpenCLI 和已连接的 Chrome。实测 OpenCLI 2.0.3。登录或验证由用户在官网完成。只复用当前授权会话，不导出凭据、不调整浏览器权限、不直接改写本地草稿数据库。图文命令 `opencli xiaohongshu publish --draft` 不适用于此视频流程。

## 逐项执行

将 `SKILL_DIR` 设为本文件所在目录，`PROJECT` 为工程绝对路径，`VIDEO` 为已确认成片的相对路径。以下示例用于含 AI 内容的视频。动作默认是离线 `plan`。

**一键安装环境**。优先检查本机[安装器](https://github.com/skystmm/sph-work-skills#一键安装)生成的启动器。Windows 使用 `& "$env:LOCALAPPDATA\sph-drafts\drafts.cmd" xhs plan --project $PROJECT --video $VIDEO --declaration ai`，macOS 使用 `"$HOME/.local/share/sph-drafts/drafts" xhs plan --project "$PROJECT" --video "$VIDEO" --declaration ai`。使用实际的工程路径、定稿相对路径和声明。自定义运行目录按安装结果替换。授权后沿用同一入口和参数，按下文替换动作。手动安装见下方命令。

**Windows PowerShell** 按[安装说明](https://github.com/skystmm/sph-work-skills#windows-powershell)设置 `$Python` 和 `PATH`，将 `$SKILL_DIR` 指向本文件所在目录，`$PROJECT` 指向工程绝对路径。将 `$VIDEO` 设为已确认成片的相对路径。文本和 JSON 使用 UTF-8。检查网页时用 `opencli.cmd`，截图存入 `$env:TEMP` 下的私有临时目录。

```powershell
$ScriptPath = Join-Path $SKILL_DIR 'scripts\draft.py'
$DraftArgs = @('--project', $PROJECT, '--video', $VIDEO, '--declaration', 'ai')
& $Python -B $ScriptPath plan @DraftArgs
```

获得上传授权后用 `& $Python -B $ScriptPath open @DraftArgs --execute`，后续将 `open` 换成表中相应动作，逐项核对。只读检查用 `& $Python -B $ScriptPath status @DraftArgs`。

**Bash / Zsh**

```bash
XHS=(python3 -B "$SKILL_DIR/scripts/draft.py" --project "$PROJECT" --video "$VIDEO" --declaration ai)
"${XHS[@]}" plan
```

明确授权后执行 `"${XHS[@]}" open --execute`，再按下表替换 `open`，每项单独运行并检查。保持原会话、账号和素材参数不变，不自动批量重试。只读检查原会话用 `"${XHS[@]}" status`。

| 动作 | 检查与停止条件 |
| --- | --- |
| `open` | 用 `opencli xiaohongshu drafts --type video -f json` 记录原草稿匿名标记，打开空白上传页。核对目标账号、数量及页面提示。页面显示视频草稿超过 100 条会删除最早条目，满额、限额不明确、同名、账号不符、已有相同视频或读取失败时停止。不可用新建动作替换旧稿。 |
| `prepare` | 检查后仅上传指定 MP4。匹配时长和尺寸，写标题，纯文本粘贴正文。逐个选择完全同名的话题候选，按需选择声明，上传自定义封面。等 3:4 预览稳定后与定稿目视比对。 |
| `apply` | 仅点封面编辑器的“完成”。再次查看投稿页缩略图，确认与自定义封面一致、未回落到视频首帧、关键内容完整。核对标题、正文、话题数和声明。 |
| `save` | 核对暂存按钮可用，执行“暂存离开”。必须保留全部原草稿且恰好新增一条同名视频。 |
| `reopen` | 仅对本次新增、标题完全一致且时长匹配的草稿点“编辑”。重新对照缩略图、标题、正文和空行、原生话题及 AI 声明。 |
| `verify` | 在前台静音短播并恢复位置，核对 `played`、尺寸、时长。 |
| `finish` | 再次暂存离开，核对目标标记没有变化、未产生重复稿且原草稿全部保留。可能回到投稿入口或打开的草稿列表。 |

脚本不能判断缩略图画面是否正确。必要时使用打印出的会话名执行 `opencli browser --session "$SESSION" screenshot "$PRIVATE_TMP/preview.png"`，仅在本机私有临时目录检查截图，不外传账号、其他草稿或截图原件。不把用户内容、会话或登录信息写进 Skill。

## 异常与恢复

- 在工程 `work/xhs-draft/` 保存以成片摘要区分的阶段、会话名和摘要。出现错误先 `status` 检查现场，保留原编辑页。若停在 `opening`，登录验证完成且原标签在空白上传页后，用 `resume --execute` 复核原会话，不另开页面。只有确认未发生的动作才可继续。阶段与页面不一致时在同一会话核对补做，先查列表，禁止删记录或换会话重新上传。保存信号不明确时只读核实并报告。
- 标题用可见的“填写标题”输入框。正文按段回读，比较时只去掉平台标签里的隐藏标记并规范不换行空格。话题必须为编辑器内的原生标签，普通井号文本不算。候选不符时停下，不默认点第一项。封面入口是“编辑封面”，不要选择推荐或 PK 封面。
- 脚本将指定文件分块传给当前投稿页面，校验 SHA-256 后交给文件控件。单文件 256 MiB 是脚本内存预算。超过预算使用原生选择文件，保持同样的逐项核对。权限被拒、出现验证或控件改版时保留现场并说明。暂存只使用 OpenCLI 适配器对应的保存动作，不猜测其他提交方法。
- 最终回报实际验证过的字段、短播结果和原稿是否保留，说明本地存储限制、没有发布或定时。网页暂存成功不代表已通过发布审核。
