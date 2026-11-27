# 安装与第一次试片

建议先用一句选题试跑口播和导演表。完成这个检查只需本仓库、Python 3.8 及以上，以及你平时使用的 Codex 或 Antigravity。执行安装命令前，请先进入仓库根目录。以下步骤适用于 macOS 和 Linux。

## 在 Codex 注册工作室

```bash
python3 install.py
python3 install.py --check
```

安装器在 `~/.agents/skills/` 为 Studio 主入口和仓库随附的辅助 Skill 建立指向本地检出的符号链接，并将六份岗位 TOML 写入 `~/.codex/agents/`。自定义了 `CODEX_HOME` 时，岗位写入该目录的 `agents/`。同名但内容或目标不同的文件会保留，安装器给出具体路径。以后移动仓库时需要相应更新链接。已有同名本地开发版的用户，可以在独立用户环境试用本仓库，或先比较两个来源再决定保留哪一份。

新开 Codex 对话，在输入框用 `$wallstreet-explainer-studio` 选择主 Skill。例如：

> 使用 $wallstreet-explainer-studio。我的选题是“火星上的空气这么稀薄，机智号怎样飞起来？”。给我 30 秒的口播方案，指定一段需要查验的实拍，并写清楚用什么动作解释升力。这一轮先看方案。

需要命名岗位时，可直接说明“交给 explainer_studio_director，由导演派给主编剧”。在支持自定义 Agent 的客户端，可在会话分派记录中看到实际接单的角色。`--check` 核对的是本机文件入口；模型响应与分派可在新会话中验证。

## 在 Antigravity 项目中启用原生插件

从 Finder 或文件管理器创建一个用来存脚本、素材和成片的工程文件夹，例如 `~/Movies/我的讲解片`。随后在仓库根目录执行：

```bash
mkdir -p "$HOME/Movies/我的讲解片"
python3 install.py --antigravity "$HOME/Movies/我的讲解片"
python3 install.py --antigravity "$HOME/Movies/我的讲解片" --check
```

安装器在该工程的 `.agents/plugins.json` 登记仓库内 `antigravity-plugin/` 的绝对路径。工程已使用插件清单时，安装器会显示需要合并的条目，保留原有设置。请保持检出目录可用；共享给另一台电脑时，在新机器上重新登记本机路径。已有旧的单 Skill 项目登记或全局同名插件时，请在项目的 **Customizations** 查看来源，选用一份 Studio 主入口。

在 Antigravity App 中打开这个视频工程，进入 **Settings → Projects → 当前工程 → Customizations** 核对插件与角色。如果插件需要启用，在该项目中启用它。新开对话，选择 Gemini，输入 `/wallstreet-explainer-studio` 和你的选题。插件自带总导演、编剧、素材编辑、美术指导、动效师与主剪的六个 **Markdown 原生 Agent**；Codex 使用的六份 TOML 单独存放在 `codex-agents/`。[Google 的项目发现说明](https://antigravity.google/docs/customization-discovery) · [原生 Agent 文档](https://antigravity.google/docs/subagents)

## 安装制作依赖

口播和导演方案通过后，再在实际制作机器上准备依赖。推荐用 Node.js 20+ 和 Python 3.11 建立渲染环境。根目录的网页素材与浏览器工具使用 Node.js、npm、Playwright 和 Chromium；音视频处理脚本依赖 Python、FFmpeg 与 ffprobe。单独的 Remotion 示例和不同引擎有各自的依赖文件，进入对应工程运行它的安装步骤。

```bash
node --version
npm --version
ffmpeg -version
ffprobe -version
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
npm run setup
```

第一次浏览器安装会下载 Chromium。配音服务、外部素材、可选模型、扩展 Skill 的配置与授权按本次镜头需要准备，具体组件的源码和资源使用范围见[第三方组件与资源说明](../THIRD_PARTY.md)。检验出片时，请同时核对源素材、引擎执行记录、最终编码的画面及音轨。
