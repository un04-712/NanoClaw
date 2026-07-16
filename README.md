# NanoClaw

NanoClaw 是一个运行在本地工作区中的 AI 编程助手框架，支持 CLI、飞书、QQ、Web 等多渠道接入，并通过统一的消息总线、工具系统和 MCP 扩展能力，实现可持续演进的本地 Agent 体系。

## 核心特性

- 多渠道接入：CLI、飞书、QQ、Web
- 消息总线架构：入站 / 出站消息解耦，便于扩展新渠道
- 会话隔离：按 `channel + sender_id` 为每个用户维护独立 Agent 实例
- 工具体系：文件读写、Shell、网页搜索、网页抓取等统一工具注册
- 子智能体协作：支持按需拆分复杂任务，提升局部任务处理能力
- MCP 扩展：可通过 MCP Server 动态接入外部能力
- 本地记忆：支持长期记忆和项目上下文

## 项目架构

NanoClaw 的核心链路如下：

`Channel -> MessageBus -> Gateway -> AgentLoop -> Tool / MCP -> Channel`

### 主要模块

- `channels/`：各渠道接入层
- `bus/queue.py`：内部消息队列
- `gateway.py`：消息调度与会话路由
- `agent/`：智能体核心、上下文、记忆、工具定义
- `mcp_servers/`：示例 MCP Server
- `identify.md`：系统提示词 / 人设定义

## 工具与扩展

当前内置能力包括：

- 文件工具：`read_file`、`write_file`、`list_dir`
- 系统工具：`get_time`、`exec_shell`
- Web 工具：`web_search`、`web_fetch`
- 子智能体工具：`spawn_subagent`
- MCP 工具桥接：动态加载外部 MCP Server

示例 MCP Server：

- `mcp_servers/poetry_server.py`：古诗词查询
- `mcp_servers/memo_server.py`：轻量备忘录

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/un04-712/NanoClaw.git
cd NanoClaw
```

### 2. 安装依赖

请先安装项目所需依赖，例如：

```bash
pip install -r requirements.txt
```

如果你还没有 `requirements.txt`，可以按项目实际环境手动安装：

```bash
pip install mcp fastapi uvicorn websockets qq-botpy lark-oapi
```

### 3. 配置 `config.json`

复制 `config.example.json` 为 `config.json`，并填写你的 API Key 以及各渠道配置。

```json
{
  "api_key": "your-api-key",
  "model": "Pro/moonshotai/Kimi-K2.5",
  "feishu": {
    "app_id": "your-feishu-app-id",
    "app_secret": "your-feishu-app-secret"
  },
  "qq": {
    "app_id": "your-qq-app-id",
    "app_secret": "your-qq-app-secret"
  },
  "web": {
    "host": "0.0.0.0",
    "port": 8080
  },
  "mcp_servers": {
    "poetry": {
      "command": "python",
      "args": ["mcp_servers/poetry_server.py"]
    },
    "memo": {
      "command": "python",
      "args": ["mcp_servers/memo_server.py"]
    }
  }
}
```

### 4. 启动

```bash
python main.py
```

## 使用说明

### CLI

启动后直接在终端输入消息即可。

可用命令：

- `/exit`：退出程序
- `/clear`：清空当前会话历史
- `/tools`：查看当前可用工具

### Web

如果启用了 Web 渠道，可打开浏览器访问：

```text
http://127.0.0.1:8080
```

### 飞书 / QQ

在 `config.json` 中正确填写对应的 `app_id` 和 `app_secret` 后，程序会自动启用相应渠道。

## 系统提示词

项目的人设与协作规则定义在 `identify.md`，包括：

- NanoClaw 的角色定位
- 行为准则
- 子智能体协同规则
- 长期记忆更新说明

## 开发说明

- 项目以本地工作区为中心，所有文件操作都在 workspace 内完成
- 多渠道只是输入输出层，不影响 Agent 核心逻辑
- MCP Server 可独立扩展，不需要修改主 Agent 即可接入新能力

## 说明

这是一个持续演进中的项目，目标是把“聊天式助手”升级为“可协作、可扩展、可落地”的本地 AI Agent 框架。
