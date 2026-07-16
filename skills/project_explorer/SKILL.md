---
name: project_explorer
description: 快速探索陌生代码库，梳理目录结构、入口文件和关键模块
---

## 使用方法

当用户说「帮我了解这个项目」「这个项目是干什么的」「梳理一下代码结构」时使用本技能。

### 第一步：确认探索范围

- 用户指定了路径 → 以该路径为根目录
- 用户未指定 → 使用当前工作区根目录
- 用户只关心某个子模块（如 `agent/`、`frontend/`）→ 缩小探索范围到该目录

### 第二步：列出顶层结构

调用 `list_dir`，参数格式：

```json
{"path": "."}
```

或用户指定的子目录：

```json
{"path": "agent"}
```

记录：主要文件夹名称、是否存在 `README`、`package.json`、`pyproject.toml`、`requirements.txt`、`Dockerfile`、`Makefile` 等标志性文件。

### 第三步：读取关键文件

按优先级依次用 `read_file` 读取（文件不存在则跳过）：

| 优先级 | 文件 | 目的 |
|--------|------|------|
| 1 | `README.md` / `readme.md` | 项目简介、安装与运行方式 |
| 2 | `main.py` / `app.py` / `index.js` / `src/main.ts` | 程序入口 |
| 3 | `config.json` / `.env.example` / `pyproject.toml` | 配置与依赖 |
| 4 | 用户提到的具体文件 | 针对性分析 |

`read_file` 参数格式：

```json
{"path": "README.md"}
```

大文件只读前 200 行；若需更多内容，再分段读取或搜索关键词。

### 第四步：定位核心模块（按需）

对看起来重要的子目录再次调用 `list_dir`，通常优先探索：

- `agent/`、`src/`、`app/` — 业务逻辑
- `providers/`、`api/` — 外部接口
- `tests/`、`test/` — 测试结构
- `skills/` — 技能定义

每个子目录最多再深入 2 层，避免无意义的全量遍历。

### 第五步：补充运行时信息（可选）

若 README 缺失或过时，可调用 `exec` 获取补充信息：

```json
{"command": "git log -5 --oneline"}
```

```json
{"command": "git remote -v"}
```

Windows 下若无 git，跳过此步，不要强行执行。

### 第六步：输出结构化报告

按以下模板回复用户：

```
## 项目概览
- 名称 / 用途：（一句话）
- 技术栈：（语言、框架、主要依赖）
- 入口文件：（路径）

## 目录结构
（树形或分级列表，只列关键目录，附一句说明）

## 核心模块
- 模块名：职责说明

## 如何运行
（从 README 或配置中提取，步骤要可直接复制执行）

## 建议下一步
（如：读某个文件、跑某个命令、关注某模块）
```

## 示例

用户："帮我了解一下这个 nanoClaw 项目是干什么的"

你应该：

1. 调用 `list_dir({"path": "."})`，查看根目录有哪些文件夹和文件
2. 调用 `read_file({"path": "README.md"})`；若无 README，改读 `main.py` 和 `config.json`
3. 调用 `list_dir({"path": "agent"})` 和 `list_dir({"path": "skills"})`，了解 Agent 与技能目录
4. 调用 `read_file({"path": "main.py"})`，确认入口和启动流程
5. 汇总回复：

```
## 项目概览
- 名称 / 用途：NanoClaw，本地 AI 编程助手，直接操作用户工作区文件
- 技术栈：Python、OpenAI 兼容 API、asyncio
- 入口文件：main.py

## 目录结构
- agent/     Agent 核心（上下文、循环、工具、技能加载）
- providers/ LLM 接口封装
- skills/    可扩展技能（weather、code_review 等）
- config.json 运行配置

## 核心模块
- agent/loop.py：Agent 主循环，驱动对话与工具调用
- agent/context.py：构建 System Prompt（人设、记忆、技能摘要）
- agent/tools/：read_file、write_file、exec、web_search 等工具

## 如何运行
python main.py

## 建议下一步
如需了解工具注册方式，可读 agent/tools/registry.py
```

## 注意事项

- **先 list_dir 再 read_file**，不要猜测文件路径；路径不存在时告知用户并尝试相近文件名
- **不要一次读取过多文件**；优先 README 和入口，再按需深入
- **不要执行危险命令**（如 `rm -rf`、修改系统配置）；`exec` 仅用于只读的 `git log`、`git status` 等探查命令
- **不要编造项目信息**；README 与代码矛盾时，以代码为准并说明差异
- 项目很大时，给出「关键路径地图」即可，不必列出所有文件
- 用户只要某个问题的答案（如「配置文件在哪」），直接定位回答，不必输出完整报告
