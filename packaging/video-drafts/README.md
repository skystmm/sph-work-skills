# 三平台视频草稿 · 独立安装包 @VERSION@

把同一份视频和各平台的标题、文案、封面保存到小红书、抖音、微信视频号草稿箱。只存草稿，不发表、不定时。安装过程不会操作账号或上传视频。

## 开始安装

1. **完整解压 ZIP**。保留安装入口、`scripts` 和 `skills` 在同一目录。无需下载仓库、安装 Git 或单独复制 Skill。
2. Windows 双击 `install-drafts.cmd`，macOS 双击 `install-drafts.command`。如 macOS 无法直接打开，核对来源和脚本后在解压目录的终端运行 `bash ./install-drafts.command`。
3. 输入 `1` 选择 WorkBuddy、`2` 选择 Codex、`3` 选择 CodeBuddy Code。四个 Skill 检查通过后，重新加载技能或新建会话。
4. 在 Chrome 安装并启用 [OpenCLI 扩展](https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk)，用下方命令检查浏览器连接。只做离线预检时可以跳过这一步。

首次安装需要联网。安装器检查 Python 3.10+、Pillow、Node.js、npm、FFmpeg、OpenCLI 2.0.3 和 Chrome。缺失工具会按需安装。Windows 需要 WinGet 才能自动安装 Python 或 Chrome，macOS 使用 Homebrew。若系统要求权限或确认安装，请核对后操作。登录、扫码和扩展授权由本人完成。

## 安装后使用

在 [小红书创作服务平台](https://creator.xiaohongshu.com/)、[抖音创作者中心](https://creator.douyin.com/) 和 [微信视频号助手](https://channels.weixin.qq.com/) 核对目标账号。下面是默认目录中的启动命令。将示例目录和视频名换成定稿路径。`plan` 只做离线检查，不上传。含 AI 生成内容的示例使用 `--declaration ai`，确实无需变更声明时使用 `--declaration unchanged`。

**Windows PowerShell**

```powershell
$Drafts = Join-Path $env:LOCALAPPDATA 'sph-drafts\drafts.cmd'
& $Drafts doctor
& $Drafts plan --project "$HOME\Videos\本期工程" --video "成片.mp4" --declaration ai
```

**macOS**

```bash
DRAFTS="$HOME/.local/share/sph-drafts/drafts"
"$DRAFTS" doctor
"$DRAFTS" plan --project "$HOME/Videos/本期工程" --video "成片.mp4" --declaration ai
```

准备一份 MP4、三套 UTF-8 标题和正文、四张封面。小红书话题与正文隔一个空行，最后一行用单空格分隔话题。

```text
本期工程/
├── 成片.mp4
├── 小红书发布/    标题.txt、正文.txt、封面.png（3:4）
├── 抖音发布/      标题.txt、文案.txt、竖封面.png（3:4）、横封面.png（4:3）
└── 视频号发布/    标题.txt、文案.txt、封面.jpg（3:4）
```

可以直接告诉助手「用 video-draft-orchestrator 核对这个工程的三端素材，先不要上传」。核对后再明确要求存入三个平台草稿箱并重开验证。已有草稿或换设备时先查原稿，小红书网页草稿依赖原浏览器配置。

## 更新与排查

在解压目录运行 `.\install-drafts.cmd --check` 或 `bash ./install-drafts.command --check` 检查安装。手动安装的旧版本与本包不同或发现本地改动时，安装器会停止。先核对差异，确认要备份并替换后才加 `--backup`。只做离线预检可加 `--skip-chrome`。运行目录自定义时，请沿用安装时的 `--home`。

[完整使用说明](https://github.com/skystmm/sph-work-skills#一键安装) · [获取新版本](https://github.com/skystmm/sph-work-skills/releases)
