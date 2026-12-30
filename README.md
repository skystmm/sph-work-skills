# sph-work-skills

面向 WorkBuddy、CodeBuddy 和 Codex 的短视频工作流，覆盖口播改写、合规审查、注音、配音、字幕排版和三平台视频草稿。

已有成片？**[一键安装三平台草稿 Skill](#一键安装)**，支持 Windows 和 macOS。安装后[准备素材](#准备素材)，[预检并存草稿](#先预检再存草稿)。也可选择[让助手安装](#让助手安装)或[手动安装](#手动安装)。

## 技能清单

| Skill | 作用 | 核心能力 |
|-------|------|----------|
| [book-video-script-rewrite](skills/book-video-script-rewrite/) | 图书类短视频文案深度二创与原创生成 | 掐头去尾（黄金钩子 + 转化闭环一字不动）、重塑中段（六策略工具箱组合深度重写，相似度 <20%）→ 多模式交付（二创 / 原创 / 口吻适配 / 标题简介 / 购买引导评论 / 框架对照补强） |
| [short-video-compliance-judge](skills/short-video-compliance-judge/) | 短视频口播文案合规判定与改写 | 七类违规扫描（诱导互动 / 恐吓诅咒 / 道德绑架 / 悬念强迫 / 承诺诱导 / 无法验证的承诺 / 健康功效绝对化）→ 严重程度标注（🔴致命 / 🟡风险 / 🟢安全）→ 合规改写方案 → 账号处理建议（删 / 改 / 重发） |
| [pronunciation-annotation](skills/pronunciation-annotation/) | 口播稿注音标注（照读优化） | 多音字 + 生僻字注音（`[字=pinyin+声调]` 格式，如 `[长=chang2]`、顾[恺=kai3]之）→ 注音版口播稿（含一键复制）→ 阿拉伯数字年份转中文（1948 年 → 一九四八年） |
| [local-tts](skills/local-tts/) | 本地中文 TTS 语音生成 | Apple Silicon 本地 VoxCPM2、授权音色、实验性注音、停顿和长文分块；模型与推理依赖需另行准备（[安装指南](skills/local-tts/install-guide.md)） |
| [subtitle-typesetting](skills/subtitle-typesetting/) | 短视频字幕排版 | 按语义与口语节奏拆分每行 ≤8 字的无标点纯文本短句（可直接导入剪映 / PR / 必剪字幕轨道）→ 程序化校验脚本终检（每行字数 / 标点 / "的"不顶行 / 词组完整） |
| [video-draft-orchestrator](skills/video-draft-orchestrator/) | 三平台草稿总入口 | 选择同一版成片，分配各端素材，串行上传、回读试播、汇总结果 |
| [xiaohongshu-draft](skills/xiaohongshu-draft/) | 小红书视频草稿 | 匹配原生话题、设置 3:4 封面、保护已有本地草稿 |
| [douyin-draft](skills/douyin-draft/) | 抖音视频草稿 | 设置 3:4 竖封面和 4:3 横封面，重开核对文案、话题及声明 |
| [wechat-channels-draft](skills/wechat-channels-draft/) | 微信视频号草稿 | 填短标题、隐藏位置、检查主页和分享卡片封面，单独核对 AI 标注 |

## 典型工作流

```
图书素材 / 对标文案
  │
  ├─→ book-video-script-rewrite       ① 二创生成：掐头去尾、重塑中段，产出口播文案
  │        │
  │        └─→ 口播文案
  │
  ├─→ short-video-compliance-judge    ② 合规审查：定位触发句、标严重程度
  │        │
  │        └─→ ③ 合规改写：降施压感、去诱导指令
  │
  ├─→ pronunciation-annotation        ④ 照读优化：多音字/生僻字注音 + 年份转中文
  │        │
  │        └─→ 注音版口播稿（可直接照读、一键复制）
  │
  └─→ subtitle-typesetting            ⑤ 字幕排版：每行≤8字无标点短句 → 导入剪映/PR/必剪
```

成片完成后，将同一份视频、三套标题和文案、四张封面交给 `video-draft-orchestrator`。它会依次调用三个平台 Skill，保存草稿并重开核对。

## 三平台视频草稿

已有成片时，可以只安装这四个 Skill。**三个平台各存一条草稿，不发表、不定时。** 总入口负责调度，三个子 Skill 负责实际操作。整套使用时，四个目录必须放在同一层。只用一个平台时，也可以单独安装并调用对应的子 Skill。

### 一键安装

<!-- video-drafts:download -->
**[直接下载 Windows 和 macOS 独立安装包 v1.0.1（约 69 KB）](https://github.com/skystmm/sph-work-skills/releases/download/video-drafts-v1.0.1/video-drafts-v1.0.1.zip)** · [SHA-256 校验文件](https://github.com/skystmm/sph-work-skills/releases/download/video-drafts-v1.0.1/video-drafts-v1.0.1.zip.sha256) · [版本说明](https://github.com/skystmm/sph-work-skills/releases/tag/video-drafts-v1.0.1)
<!-- /video-drafts:download -->

完整解压 ZIP，在解压目录双击对应入口。包内仅含四个草稿 Skill、安装和启动脚本、中文使用说明。无需 Git，也无需下载 GitHub 自动生成的 Source code。

| 系统 | 双击入口 | 在解压目录打开终端，直接安装到 Codex |
| --- | --- | --- |
| Windows | [install-drafts.cmd](install-drafts.cmd) | `.\install-drafts.cmd --target codex` |
| macOS | [install-drafts.command](install-drafts.command) | `bash ./install-drafts.command --target codex` |

首次双击后输入 `1` 选择 WorkBuddy、`2` 选择 Codex、`3` 选择 CodeBuddy Code。看到四个「通过」后，重新加载技能或新建会话。macOS 若无法直接打开，核对脚本来源和内容后在解压目录使用上表的 Bash 命令。首次安装需要网络，系统可能要求确认软件安装。

| 检查项 | 自动处理方式 |
| --- | --- |
| Python 3.10+、venv 和 pip | 复用合适的解释器。缺少时 Windows 通过 [WinGet](https://learn.microsoft.com/windows/package-manager/winget/install) 安装 Python 3.12，macOS 用 [Homebrew](https://brew.sh/) 安装。需要 Homebrew 且本机没有时，会先询问是否调用官方安装器。 |
| Pillow、OpenCLI | Pillow 装入专用 Python 虚拟环境，OpenCLI 固定为 2.0.3，按需在运行目录通过 npm 安装。 |
| Node.js 与 npm、FFmpeg | 优先使用本机 Node.js ≥ 20.18.1、npm 和 FFmpeg。缺少时在独立环境中用 [nodejs-wheel-binaries](https://pypi.org/project/nodejs-wheel-binaries/) 提供 Node.js 22 与 npm，用 [imageio-ffmpeg](https://pypi.org/project/imageio-ffmpeg/) 提供 FFmpeg。 |
| Chrome | 检查标准安装路径，缺少时通过 WinGet 或 Homebrew 安装。仅做离线预检可加 `--skip-chrome`。 |
| 四个 Skill | 检查源文件、已有版本和本地改动，逐个验证命令入口及 OpenCLI 版本。安装过程不会登录、读取平台草稿或上传视频。 |

Windows 如果缺少 WinGet，先安装「应用安装程序」，或先装好 Python 和 Chrome。没有适合当前架构的二进制包时，先安装对应的原生工具再重试。安装器不修改全局 `PATH`。系统级的 Python 和 Chrome 可能需要管理员授权。

#### 安装完成后

安装或启用 [OpenCLI 浏览器扩展](https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk)，按[连接浏览器](#连接浏览器)登录。浏览器权限、扫码和账号验证由本人完成。下列启动器会自动加载本次安装的环境，可在新终端直接使用。离线预检可跳过 `doctor`。将示例路径和成片名替换为自己的文件。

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

准备好[三端素材](#准备素材)后，也可以直接[让助手预检并存草稿](#先预检再存草稿)。只检查一个平台时，在 `plan` 前加 `xhs`、`douyin` 或 `channels`。已有多份成片时始终用 `--video` 指定定稿。需要实际暂存时，核对素材和账号后将 `plan` 换成 `run`，末尾增加 `--execute`，按交互提示核验。单平台入口按各自的 `SKILL.md` 逐项执行。

#### 检查更新与一键升级

**旧设备首次迁移**。v1.0.0 和 v1.0.1 还没有升级入口。先下载上面的新版 ZIP，解压并运行一次安装器。已有安装记录时按回车沿用原位置。自定义运行目录请沿用原来的 `--home`。以后可以删除解压目录。

**日常升级**。在运行目录双击下方升级入口，就会检查 GitHub 上的三平台草稿正式版，有新版才下载、校验并安装。升级完成后重新加载 Skill 或新建会话。每台设备各自执行，不传输账号、浏览器会话或视频草稿。

| 系统 | 双击升级入口 | 仅查版本 | 立即升级 |
| --- | --- | --- | --- |
| Windows PowerShell | `%LOCALAPPDATA%\sph-drafts\upgrade-drafts.cmd` | `& "$env:LOCALAPPDATA\sph-drafts\drafts.cmd" check-update` | `& "$env:LOCALAPPDATA\sph-drafts\drafts.cmd" upgrade` |
| macOS | `~/.local/share/sph-drafts/upgrade-drafts.command` | `"$HOME/.local/share/sph-drafts/drafts" check-update` | `"$HOME/.local/share/sph-drafts/drafts" upgrade` |

- 打开新版安装器会自动检查更新。发现有比手上安装包更新的正式版时，按回车确认下载。普通安装遇到网络不可用时会继续使用本地包。日常草稿操作和离线预检不查版本。
- 在解压目录也可以给安装命令加 `--check-update` 只查版本，或加 `--upgrade` 按原位置升级。用 `--no-update-check` 跳过本次版本查询。该选项不会阻止安装缺失依赖时联网。
- 升级前核对 GitHub 附件摘要和同名 SHA-256 文件。校验失败、发现本地修改或安装包版本过旧时停止。修改过的 Skill 先自行核对差异，确需备份再替换时由安装器执行 `--upgrade --backup`。已安装相同或更高版本时升级命令直接返回。

#### 复查与安装选项

在独立安装包的解压目录用 `.\install-drafts.cmd --check` 或 `bash ./install-drafts.command --check` 复查。请使用与安装版本一致的包做本地复查。相同文件会跳过，受管理且没有本地更改的旧版会备份后更新。发现不同的手动安装版本或本地改动时默认停止，先检查差异。

| 参数 | 用途 |
| --- | --- |
| `--target workbuddy` / `codex` / `codebuddy` | 选择用户级目录，依次对应 `.workbuddy/skills`、`.agents/skills`、`.codebuddy/skills`。已有 Codex 草稿 Skill 仅在 `$CODEX_HOME/skills`（默认 `$HOME/.codex/skills`）时沿用该目录。 |
| `--skills-dir "目录"` | 指定其他技能目录，和 `--target` 二选一。 |
| `--home "目录"` | 更改独立运行目录，启动器放在该目录内。默认启动器指向最近安装的目标。多套安装要各自保留入口时，为每套指定不同的运行目录。复查时沿用相同参数。 |
| `--backup` | 核对本地修改后，允许将冲突目录完整移至技能目录旁的 `sph-drafts-backup-*`，再安装仓库版本。不会合并本地修改。 |
| `--local-tools` | 在独立环境中准备 Node.js、npm 和 FFmpeg，适合系统工具不兼容时使用。 |
| `--skip-chrome` | 跳过 Chrome 检查和安装，离线复查时也可使用。 |

[双系统安装测试](https://github.com/skystmm/sph-work-skills/actions/workflows/install-drafts.yml) 在临时目录验证依赖安装、重复运行、启动器、冲突保护和备份。测试使用预装 Python 并跳过 Chrome，不操作真实账号。

#### 自动发布

合并到主分支的四个草稿 Skill、安装入口、安装和启动脚本、独立包内的中文说明有变动时，[发布流程](https://github.com/skystmm/sph-work-skills/actions/workflows/install-drafts.yml)会递增版本号末位，生成 ZIP 和 SHA-256 校验文件。Windows 和 macOS 会分别解压同一个 ZIP，验证安装、升级、重复运行、本地修改保护与回滚。三端离线预检通过后才发布。GitHub 附件校验通过后，机器人只更新上面的三个链接和包大小。

维护者可在 Actions 的 **Draft installers and release** 页面选择主分支并点击 **Run workflow** 重新检查。默认使用 Intel Mac（macOS 15），手动运行时也可选择 Apple 芯片的 macOS 环境。安装包内容没变时复用已发布版本，补齐缺失的 README 更新。单独修改仓库 README 或其他 Skill 不会发布。新增文件类型时，请同时核对[打包清单](packaging/video-drafts/release.py)。

### 让助手安装

把下面这段话发给能操作本地文件和终端的助手。仓库中的 Skill 负责上传和核验，标题、文案和封面需要预先准备好。

> 请按 https://github.com/skystmm/sph-work-skills 的 README，检查本机系统和当前助手的技能目录，使用仓库根目录的一键安装脚本，为当前助手安装 video-draft-orchestrator、xiaohongshu-draft、douyin-draft、wechat-channels-draft。将四个完整目录放在同一技能目录下，先检查已有版本，保留本地改动。检查 Python、Pillow、FFmpeg、Node.js 和 OpenCLI，告诉我如何连接 Chrome。只安装和检查，不上传任何视频。

### 手动安装

根据系统选择 [Windows PowerShell](#windows-powershell) 或 [macOS Bash / Zsh](#macos-bash-或-zsh)。Linux 需另行验证本机 Chrome 与扩展的连接。只存草稿无需安装配音模型或渲染环境。

| 用途 | 依赖 |
| --- | --- |
| 取代码和离线预检 | Git、Python 3.10+（含 venv 和 pip）、Pillow、可从终端运行的 FFmpeg |
| 网页操作 | Node.js ≥ 20.18.1、npm、[OpenCLI 2.0.3](https://github.com/jackwener/OpenCLI/blob/v2.0.3/README.md)（本流程验证过的版本）、Chrome、OpenCLI 浏览器扩展 |
| 助手执行 | 能读写本地工程、运行交互终端、查看浏览器预览并在检查点继续操作的助手 |

#### Windows PowerShell

使用原生 Windows 终端和 Windows 版 Chrome，无需 WSL。先安装 Git、Python 3.10+（含 `py` 启动器）、Node.js 和 FFmpeg，将命令加入 `PATH`，重新打开 PowerShell。下例用 Python 3.12 和 Node.js 22。可先用 `git --version`、`py -3 --version`、`node.exe --version` 和 `ffmpeg.exe -version` 核对。

**1. 安装草稿工具。** 在用户目录中创建独立环境。直接调用虚拟环境里的解释器和 npm 的 `.cmd` 入口，无需激活脚本或修改执行策略。

```powershell
$DraftHome = Join-Path $env:LOCALAPPDATA 'sph-drafts'
$Venv = Join-Path $DraftHome 'venv'
py -3 -m venv $Venv
if ($LASTEXITCODE) { throw '创建 Python 环境失败' }
$Python = Join-Path $Venv 'Scripts\python.exe'
& $Python -m pip install Pillow
if ($LASTEXITCODE) { throw '安装 Pillow 失败' }
npm.cmd install --prefix $DraftHome '@jackwener/opencli@2.0.3'
if ($LASTEXITCODE) { throw '安装 OpenCLI 失败' }
```

**2. 复制四个 Skill。** 从空目录开始。已有仓库时直接进入仓库根目录，跳过克隆和切换目录的命令。示例安装到 WorkBuddy，使用其他助手时替换 `.workbuddy\skills`，例如 Codex 的 `.agents\skills` 或 CodeBuddy Code 的 `.codebuddy\skills`。已有同名目录时先核对和备份，更新时一起替换四个完整目录，保留工程中的 `work`。

```powershell
git clone --depth 1 https://github.com/skystmm/sph-work-skills.git sph-work-skills
if ($LASTEXITCODE) { throw '克隆失败' }
Set-Location -LiteralPath .\sph-work-skills
$SkillsDir = Join-Path $HOME '.workbuddy\skills'
$Names = 'video-draft-orchestrator','xiaohongshu-draft','douyin-draft','wechat-channels-draft'
& {
    $ErrorActionPreference = 'Stop'
    foreach ($Name in $Names) {
        if (!(Test-Path -LiteralPath "skills\$Name\SKILL.md" -PathType Leaf)) { throw "缺少 $Name" }
        if (Test-Path -LiteralPath (Join-Path $SkillsDir $Name)) { throw "已存在 $Name，请先核对本机版本" }
    }
    New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null
    foreach ($Name in $Names) {
        Copy-Item -LiteralPath "skills\$Name" -Destination $SkillsDir -Recurse
    }
}
```

**3. 设置当前终端并检查依赖。** 新开终端或从桌面启动助手后，在实际执行草稿命令的环境中重新运行这段，保持 `$SkillsDir` 与安装位置一致。重新加载 Skill 或新建会话。

```powershell
$DraftHome = Join-Path $env:LOCALAPPDATA 'sph-drafts'
$SkillsDir = Join-Path $HOME '.workbuddy\skills'
$Python = Join-Path $DraftHome 'venv\Scripts\python.exe'
$Orch = Join-Path $SkillsDir 'video-draft-orchestrator\scripts\orchestrate.py'
$env:Path = "$DraftHome\node_modules\.bin;$env:Path"
$env:PYTHONUTF8 = '1'
& $Python -c 'import sys, msvcrt, PIL; assert sys.version_info >= (3, 10); print(sys.version.split()[0], PIL.__version__)'
ffmpeg.exe -version | Select-Object -First 1
node.exe --version
opencli.cmd --version
& $Python -B $Orch --help
```

在仓库根目录可运行 `& $Python -B .\tests\test_video_drafts.py` 做离线自检。它用临时生成的短片、封面和模拟入口检查三端预检、中文路径、工程锁与长参数传输。测试不登录账号、不写入平台草稿。[Windows 自动检查](https://github.com/skystmm/sph-work-skills/actions/workflows/windows-drafts.yml) 还会调用已安装的 OpenCLI 查询版本。实机登录、上传、封面和重开试播仍需在目标账号核验。

接下来按[连接浏览器](#连接浏览器)和[准备素材](#准备素材)继续。

#### macOS Bash 或 Zsh

**1. 安装运行环境。** macOS 已有 Homebrew 时，缺少基础工具可用 `brew install git python ffmpeg node`。以下命令把草稿工具安装在独立目录中。

```bash
DRAFT_HOME="$HOME/.local/share/sph-drafts"
mkdir -p "$DRAFT_HOME"
python3 -m venv "$DRAFT_HOME/venv"
"$DRAFT_HOME/venv/bin/python" -m pip install Pillow
npm install --prefix "$DRAFT_HOME" @jackwener/opencli@2.0.3
```

**2. 复制四个目录。** 在空的工作目录中执行。已经克隆仓库的用户直接进入仓库根目录。下例默认安装到 WorkBuddy，使用其他助手时只需替换 `SKILLS_DIR`。任一同名目录已存在时，整组复制会在写入之前停止，更新前先备份本地改动，再一起更新四个目录。

| 助手 | 用户级目录 |
| --- | --- |
| WorkBuddy | `$HOME/.workbuddy/skills` |
| [CodeBuddy Code](https://www.codebuddy.ai/docs/zh/cli/skills) | `$HOME/.codebuddy/skills` |
| [Codex](https://developers.openai.com/codex/skills/) | `$HOME/.agents/skills` |

```bash
git clone --depth 1 https://github.com/skystmm/sph-work-skills.git sph-work-skills
cd sph-work-skills
SKILLS_DIR="$HOME/.workbuddy/skills"
(
  set -e
  mkdir -p "$SKILLS_DIR"
  set -- video-draft-orchestrator xiaohongshu-draft douyin-draft wechat-channels-draft
  for name in "$@"
  do
    test -f "skills/$name/SKILL.md" || { echo "缺少源文件 $name"; exit 1; }
    if test -e "$SKILLS_DIR/$name" || test -L "$SKILLS_DIR/$name"; then
      echo "已存在 $name，请先核对本机版本"; exit 1
    fi
  done
  for name in "$@"
  do
    cp -R "skills/$name" "$SKILLS_DIR/"
  done
)
```

**3. 检查环境。** 在运行助手或脚本的终端中设置 `PATH`。新终端要重新设置 `DRAFT_HOME`、`PATH` 和上一步的 `SKILLS_DIR`。图形界面启动的助手可能不继承终端环境，可让助手在每次执行命令时先设置这些变量。安装后重新加载技能或新建会话。

```bash
DRAFT_HOME="$HOME/.local/share/sph-drafts"
export PATH="$DRAFT_HOME/venv/bin:$DRAFT_HOME/node_modules/.bin:$PATH"
python3 -c 'import sys, fcntl, PIL; assert sys.version_info >= (3, 10); print(sys.version.split()[0], PIL.__version__)'
ffmpeg -version | head -n 1
node --version
opencli --version
python3 -B "$SKILLS_DIR/video-draft-orchestrator/scripts/orchestrate.py" --help
```

### 连接浏览器

在 Chrome 中安装并启用 [OpenCLI 扩展](https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk)，保持 Chrome 打开，然后在 PowerShell 运行 `opencli.cmd doctor`，在 macOS 运行 `opencli doctor` 检查连接。在以下官网分别登录并核对目标账号。需要扫码或验证时本人操作，不向助手发送二维码、密码或 Cookie。

[小红书创作服务平台](https://creator.xiaohongshu.com/) · [抖音创作者中心](https://creator.douyin.com/) · [微信视频号助手](https://channels.weixin.qq.com/)

### 准备素材

同一份 MP4 配三套文案和四张封面。以下目录是可直接识别的最小示例。Windows 下将文本和 JSON 保存为 UTF-8（可带 BOM），支持 CRLF 换行。JSON 中建议统一用 `/` 分隔相对路径。标题单行，文案包含需要展示的话题。小红书正文和话题之间留一个空行，末行用单空格分隔话题，例如 `#插画 #教程`。

```text
本期工程/
├── 成片.mp4
├── 小红书发布/
│   ├── 标题.txt
│   ├── 正文.txt
│   └── 封面.png          # 3:4
├── 抖音发布/
│   ├── 标题.txt
│   ├── 文案.txt
│   ├── 竖封面.png        # 3:4
│   └── 横封面.png        # 4:3
└── 视频号发布/
    ├── 标题.txt          # 短标题，建议 6–16 字
    ├── 文案.txt
    └── 封面.jpg          # 3:4
```

示例目录没有历史校验清单，首次预检出现 `missing_hashes` 是正常现象，请按文件逐项核对。文件名不同或有多版成片时，可按[编排 Skill 的配置示例](skills/video-draft-orchestrator/SKILL.md#选材和预检)在工程根目录写 `三平台草稿.json`。各平台脚本的单文件内存预算为 256 MiB，超过时改用官方页面原生文件选择并逐项核对。

### 先预检，再存草稿

**推荐直接对助手说。** 把本期工程目录提供给助手，先核对素材，再授权推送。确认推送后，助手会在各检查点核对页面，遇到登录验证再请你操作。

| 场景 | 可复制的指令 |
| --- | --- |
| 离线预检 | 使用 `$video-draft-orchestrator` 检查本期成片和三端素材，列出对应文件。不要上传。 |
| 三端推送 | 确认这版素材。使用 `$video-draft-orchestrator` 将本期视频分别存入小红书、抖音和微信视频号草稿箱，重开核验，只存草稿。 |
| 只用小红书 | 使用 `$xiaohongshu-draft` 保存本期视频草稿，核对话题和封面。 |
| 只用抖音 | 使用 `$douyin-draft` 保存本期视频草稿，检查横竖双封面。 |
| 只用视频号 | 使用 `$wechat-channels-draft` 保存本期视频草稿，隐藏位置并报告 AI 标注是否保留。 |
| 补跑 | 只核查和继续上次未完成的抖音草稿，保留其他平台的结果，不重复上传。 |

**命令行预检。** 一键安装请使用[自带启动器](#安装完成后)，以下命令供手动安装使用。 把示例中的工程目录和成片名换成实际值。示例适用于含 AI 生成内容的作品，确实无需更改平台声明时才使用 `--declaration unchanged`。预检不登录、不上传。逐项检查 `files`、`missing_hashes`、`errors` 和 `prior_review_required`。没有历史校验值时对照定稿，有旧凭证时先查草稿箱。

Windows PowerShell 请沿用安装时的 `$Python` 和 `$Orch`。

```powershell
$Project = Join-Path $HOME 'Videos\本期工程'
$DraftArgs = @('--project', $Project, '--video', '成片.mp4', '--declaration', 'ai')
& $Python -B $Orch plan @DraftArgs
```

macOS Bash / Zsh

```bash
PROJECT="$HOME/Videos/本期工程"
ORCH="$SKILLS_DIR/video-draft-orchestrator/scripts/orchestrate.py"
python3 -B "$ORCH" plan --project "$PROJECT" --video "成片.mp4" --declaration ai
```

**实际保存。** 仅在素材和账号确认后，在同一交互终端执行下列命令。它会上传文件。每次看到 `review` 时，由助手或终端操作者查看对应账号、封面、文字和草稿页面，根据 `inspect` 和 `allowed` 逐项回应。通过后输入 `ok`，跳过当前平台用 `skip`，停止整批用 `stop`，以当前 `allowed` 列表为准。不要用管道自动确认。只处理部分平台时在末尾加 `--only xhs douyin`，视频号的代码是 `channels`。

Windows PowerShell

```powershell
& $Python -B $Orch run @DraftArgs --execute
```

仅补跑抖音时，先用 `& $Python -B $Orch plan @DraftArgs --only douyin` 核查原稿。确认要继续后，使用 `& $Python -B $Orch run @DraftArgs --only douyin --execute`。

macOS Bash / Zsh

```bash
python3 -B "$ORCH" run --project "$PROJECT" --video "成片.mp4" --declaration ai --execute
```

### 结果与故障处理

- **查看结果**。报告位于工程的 `work/video-draft-orchestrator/<视频摘要>.json`。退出码 `0` 表示已完成或此前已完成，`2` 表示需要核查，`3` 表示视频号 AI 标注待复核，`130` 表示中断。查看各平台的单独结果，勿把历史跳过当成本次上传。
- **中断或换设备**。先核对原账号和草稿箱，再按需补跑。保留原工程的 `work/` 状态文件，浏览器会话不能靠复制 Skill 迁移。小红书网页草稿保存在当前浏览器本地，清除浏览器数据会删除草稿。抖音出现“继续编辑”时先确认原稿归属。
- **视频号标注**。实测保存后重开，视频号可能不保留“含AI生成内容”。看到 `needs_ai_check` 时，正式发表前重新选择并核对。不要为此重复上传。
- **Windows 找不到工具**。按 [PowerShell 环境检查](#windows-powershell) 重设变量，用 `Get-Command node.exe,opencli.cmd,ffmpeg.exe` 查看实际路径。保留 npm 安装目录中完整的 `node_modules`。三个平台脚本通过 Node.js 从标准输入读取视频分块，不要把分块内容拼进终端命令。
- **macOS 命令找不到或浏览器未连接**。在助手实际使用的终端重新检查 `PATH`、`python3 -m pip show Pillow`、`opencli --version` 和 `opencli doctor`，确认扩展与登录账号使用同一 Chrome 用户配置。

## 安装方式

上面四个草稿 Skill 推荐[一键安装](#一键安装)。以下是其他创作技能的安装方式。

`local-tts` 需要单独准备本地后端、推理依赖和模型，请参阅 [local-tts 安装指南](skills/local-tts/install-guide.md)。也可以将以下提示发送给支持本地技能和命令的 Agent：

> 请按照 `https://github.com/skystmm/sph-work-skills` 仓库的 `skills/local-tts/install-guide.md` 安装 `local-tts` 技能，并在下载 VoxCPM2 模型前先征得我的同意。

其他技能可将所需 skill 目录（如 `skills/short-video-compliance-judge/`）复制到本机 WorkBuddy 技能目录：

```bash
# 用户级技能（推荐，所有项目可用）
cp -R skills/<skill-name> ~/.workbuddy/skills/

# 或项目级技能（仅当前项目可用）
cp -R skills/<skill-name> <workspace>/.workbuddy/skills/
```

## 目录结构

```
sph-work-skills/
├── README.md
└── skills/
    ├── book-video-script-rewrite/
    │   └── SKILL.md                      # 二创 + 原创生成主流程（六策略工具箱）
    ├── short-video-compliance-judge/
    │   ├── SKILL.md                      # 合规判定 + 改写主流程
    │   └── references/
    │       └── violation-rules.md        # 七类违规规则库与改写范式
    ├── pronunciation-annotation/
    │   ├── SKILL.md                      # 注音标注主流程
    │   └── references/
    │       ├── polyphone-words.md        # 口播高频易错多音字库
    │       └── rare-words.md             # 口播易错生僻字库（人名/地名/书名/器物/雅词）
    ├── local-tts/                        # 本地配音
    ├── video-draft-orchestrator/         # 三平台草稿总入口
    ├── xiaohongshu-draft/                # 小红书视频草稿
    ├── douyin-draft/                     # 抖音视频草稿
    ├── wechat-channels-draft/            # 微信视频号草稿
    └── subtitle-typesetting/
        ├── SKILL.md                      # 字幕排版主流程（每行≤8字、无标点）
        └── scripts/
            └── check_subtitles.py        # 字幕规则程序化校验脚本
```

## Skill 协作关系

下列四个文案与字幕 Skill 可以单独或组合使用。

- **book-video-script-rewrite** 管「怎么产出」：深度二创 / 原创生成口播文案，输出标题、简介、购买引导评论等全套交付物。
- **short-video-compliance-judge** 管「能不能发」：判定是否踩线、给出合规改写与账号处理建议。
- **pronunciation-annotation** 管「怎么读顺」：只做注音与年份转汉字，不含违规判定。
- **subtitle-typesetting** 管「怎么上字幕」：将定稿口播稿拆成每行 ≤8 字的无标点短句，供剪辑软件直接导入。
- 组合用法：二创生成文案 → 合规审查与改写 → 注音 skill 产出可照读的注音版口播稿 → 字幕排版 skill 产出可导入剪映的字幕文本。

## 安全说明

- 草稿上传使用本机浏览器的登录状态。只在确认平台、账号和素材后执行实际上传，登录验证由本人完成。
- 不要将登录凭据、浏览器数据、工程中的 `work/` 目录或含个人信息的截图提交到仓库。
