# AI-Interview：基于 RAG 与 Agent 的智能模拟面试系统

AI-Interview 是一个基于 FastAPI、RAG、Agent 和 LangGraph 的智能模拟面试后端项目。

项目围绕求职场景构建完整业务闭环：

```text
简历解析
-> JD 解析
-> 岗位匹配
-> RAG 检索面试题
-> Agent 编排面试流程
-> 候选人回答
-> AI 结构化评分
-> LangGraph 生成面试报告
```

## 项目解决的问题

AI-Interview 面向 AI Agent、Python 后端、RAG 应用开发等方向的求职准备场景，主要解决以下问题：

- 求职者不知道自己的简历与目标岗位 JD 的匹配程度。
- 求职者不清楚当前技术短板应该如何转化为面试准备重点。
- 普通刷题缺少岗位针对性，无法根据候选人短板生成面试题。
- 候选人回答后缺少结构化评分、优点、不足和改进建议。
- 面试复盘内容分散，难以形成可追踪的学习报告。

项目通过简历解析、岗位匹配、RAG 出题、AI 评分和面试报告生成，将一次模拟面试过程沉淀为可复盘的结构化结果。

## 项目亮点

- 使用 FastAPI 构建后端服务和 Swagger API 文档。
- 使用 Pydantic 定义请求、响应和 LLM 结构化输出。
- 使用 SQLite 保存岗位匹配、面试会话、题目、回答和报告。
- 使用 Chroma 实现面试题库向量检索。
- 使用 Redis 缓存重复的 RAG 检索结果。
- 支持 Query Rewrite、重排序、Hit@K 和 MRR 检索评估。
- 使用 Function Calling、Tool Registry、Tool Executor 和 ReAct 构建 Agent。
- 使用 LangGraph 实现状态管理、条件路由、Retry 和 Fallback。
- 区分候选人评价与模型服务异常，避免系统故障污染面试分数。
- 使用 pytest 覆盖核心业务，目前共有 93 项自动化测试。
- 提供项目包装检查脚本，验证 README、环境变量示例、测试配置和核心目录是否齐全。

## 技术栈

```text
Python 3.12
FastAPI
Pydantic
SQLite
Chroma
Redis
LangGraph
httpx
python-dotenv
Uvicorn
pytest
OpenAI-compatible LLM API
```

## 项目结构

```text
ai-interview-agent-backend/
├── app/
│   ├── agents/                  # Agent、Tool 和 ReAct
│   ├── api/routes/              # FastAPI 路由
│   ├── core/                    # 配置和统一异常
│   ├── db/                      # SQLite 数据访问
│   ├── graphs/                  # LangGraph 工作流
│   ├── schemas/                 # Pydantic 数据模型
│   ├── services/                # LLM、RAG、缓存和评分服务
│   └── main.py                  # FastAPI 应用入口
├── data/
│   ├── app.db                   # SQLite 数据库
│   └── chroma/                  # Chroma 向量库
├── scripts/
│   ├── week7_smoke_test.py          # 真实 HTTP 冒烟测试
│   └── project_packaging_check.py   # 项目包装检查脚本
├── tests/                       # 自动化测试
├── .env.example                 # 环境变量示例
├── requirements.txt             # Python 依赖
├── pytest.ini                   # pytest 配置
└── README.md                    # 项目说明
```

## 环境准备

进入项目目录：

```powershell
Set-Location .\ai-interview-agent-backend
```

确认项目虚拟环境中的 Python 可用：

```powershell
.\.venv\Scripts\python.exe --version
```

安装依赖：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

说明：

- 推荐直接使用 `.\.venv\Scripts\python.exe` 执行命令。
- 这样可以避免 PowerShell 禁止执行 `Activate.ps1` 导致虚拟环境无法激活。
- 如果使用系统 Python，可能会出现 `No module named fastapi`、`No module named httpx` 等依赖缺失问题。

## 环境变量

复制 `.env.example` 为 `.env`，再填写真实配置。

`.env.example` 示例：

```env
# 应用基础信息
APP_NAME=AI-Interview
APP_VERSION=0.1.0

# LLM API 配置
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-5.1

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6379

# FastAPI 服务配置
APP_HOST=127.0.0.1
APP_PORT=8200

# 数据库配置
DATABASE_URL=sqlite:///data/app.db
```

配置说明：

- `APP_NAME`：应用名称。
- `APP_VERSION`：应用版本。
- `LLM_API_KEY`：模型服务 API Key，真实值只允许写入 `.env`。
- `LLM_BASE_URL`：OpenAI-compatible API 地址。
- `LLM_MODEL`：实际使用的模型名称。
- `REDIS_HOST`：Redis 主机地址。
- `REDIS_PORT`：Redis 端口。
- `APP_HOST`：FastAPI 服务监听地址。
- `APP_PORT`：FastAPI 服务端口，当前推荐使用 `8200`。
- `DATABASE_URL`：数据库连接地址，当前使用 SQLite。

注意：

- `.env.example` 是示例文件，可以提交到 Git。
- `.env` 是真实配置文件，不能提交到 Git。
- 不要把真实 API Key 写入 README、`.env.example` 或聊天记录中。
## Redis

本项目使用 Redis 缓存重复的 RAG 检索结果。推荐使用 Docker Compose 启动 Redis 依赖服务，避免每次手动输入较长的 `docker run` 命令。

### 使用 Docker Compose 启动 Redis

#### 1. 检查 Docker Compose 配置

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe scripts\docker_compose_check.py
```

预期输出：

```text
Docker Compose 配置检查通过
```

#### 2. 启动 Redis 服务

```powershell
Set-Location .\ai-interview-agent-backend
docker compose up -d redis
```

这条命令会读取项目根目录下的 `docker-compose.yml`，并在后台启动 `redis` 服务。

#### 3. 查看 Redis 服务状态

```powershell
Set-Location .\ai-interview-agent-backend
docker compose ps
```

如果 Redis 正常启动，你应该能看到 `ai-interview-redis` 容器处于运行状态。

#### 4. 验证 Redis 是否可用

```powershell
Set-Location .\ai-interview-agent-backend
docker exec ai-interview-redis redis-cli ping
```

预期输出：

```text
PONG
```

如果返回 `PONG`，说明 Redis 服务已经正常运行。

#### 5. 常见问题：容器名已存在

如果执行 `docker compose up -d redis` 时出现容器名冲突，可以先停止并删除旧容器：

```powershell
docker stop ai-interview-redis
docker rm ai-interview-redis
docker compose up -d redis
```

这里删除的是旧容器，不是删除项目代码。

说明：

- Redis 用于缓存重复的 RAG 检索结果。
- 如果 Redis 没有启动，缓存相关能力可能不可用。
- 项目中已加入缓存降级逻辑，Redis 异常时不应影响核心流程继续执行。
## 启动服务

由于当前 Windows 环境保留了 `7991-8090` 端口范围，本机使用 `8200`：

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8200
```

Swagger 文档：

```text
http://127.0.0.1:8200/docs
```

健康检查：

```text
http://127.0.0.1:8200/health
```

## 统一响应格式

成功响应：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

业务异常：

```json
{
  "code": 业务错误码,
  "message": "错误信息",
  "data": null
}
```

Pydantic 参数校验失败时返回 HTTP 422。

## 核心 API

### 基础接口

```text
GET  /
GET  /health
POST /chat
```

### 简历与岗位

```text
POST /resume/parse
POST /job/parse
POST /job/match
GET  /job/matches
```

### 面试流程

```text
POST /interviews
GET  /interviews
POST /interviews/{interview_id}/questions/generate
GET  /interviews/{interview_id}/questions
POST /interviews/questions/{question_id}/answer
GET  /interviews/questions/{question_id}/answers
POST /interviews/{interview_id}/report/generate
GET  /interviews/{interview_id}/report
```

### 面试题库 RAG

```text
POST /question-bank/search
POST /question-bank/rag-generate
```

### LangGraph 即时报告

```text
POST /interview-reports/generate
```

该接口直接接收岗位匹配和多道题评分，返回：

- 有效评分统计。
- 候选人优势与薄弱项。
- 后续建议。
- 系统警告。
- Markdown 面试报告。
- LangGraph 执行轨迹。

请求体示例：

```json
{
  "candidate_name": "张三",
  "match_result": {
    "score": 85,
    "strengths": ["具备 Python 基础"],
    "weaknesses": ["Agent 经验不足"]
  },
  "answer_results": [
    {
      "score": 100,
      "strengths": ["理解 RAG 检索流程"],
      "weaknesses": [],
      "suggestions": ["可以补充 Embedding 和向量数据库细节"]
    },
    {
      "score": 80,
      "strengths": ["理解 FastAPI 接口设计"],
      "weaknesses": ["流式输出说明不够完整"],
      "suggestions": ["补充 StreamingResponse 和 SSE 的实现方式"]
    },
    {
      "score": null,
      "strengths": [],
      "weaknesses": ["评分服务不可用"],
      "suggestions": ["稍后重新评分"]
    }
  ]
}
```

字段说明：

- `candidate_name`：候选人姓名。
- `match_result`：岗位匹配结果。
- `answer_results`：多道题的评分结果。
- `score` 为数字时，表示候选人的真实答题评分。
- `score` 为 `null` 时，表示评分服务失败，不参与平均分计算。
- 系统错误会进入 `system_warnings`，不会污染候选人的薄弱项。

## RAG 链路

```text
岗位匹配结果
-> Query Rewrite
-> Chroma 向量检索
-> 技能、难度、来源重排序
-> Redis 缓存
-> 注入参考答案和评分点
-> LLM 生成结构化面试题
```

SQLite 保存完整业务数据，Chroma 保存向量索引，两者通过：

```text
metadata["source_id"]
```

建立关联。

RAG 在本项目中的作用不是普通知识库问答，而是服务于：

- 根据岗位和候选人短板检索面试题。
- 为 AI 评分提供参考答案和评分点。
- 让生成的问题更贴合候选人的真实准备需求。

## Agent 链路

```text
用户输入
-> Planner 生成 ToolCall
-> Tool Registry 查询工具定义
-> Tool Executor 执行工具
-> Observation 保存执行结果
-> ReAct 决定下一步动作
```

当前工具包括：

```text
parse_resume
match_job
generate_question
```

Agent 在本项目中的作用是把用户意图转成工具调用，并根据不同任务执行简历解析、岗位匹配和生成面试题等动作。

## LangGraph 工作流

### 面试路由

```text
简历校验
-> 岗位匹配
-> 条件判断
├─ 标准题
├─ 针对题
└─ Fallback 降级题
```

### AI 回答评分

```text
题目与回答校验
-> 调用 AI 评分
├─ 成功：返回结构化评分
├─ 临时错误：Retry
└─ 重试耗尽：Fallback
```

### 面试报告

```text
validate_report_input
-> aggregate_results
-> build_report
```

`score=None` 表示评分服务失败，不参与平均分计算。系统错误写入 `system_warnings`，不会进入候选人的薄弱项。

## 测试

运行全部测试：

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe -m pytest -q
```

当前基线：

```text
93 passed, 1 warning
```

运行报告相关测试：

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe -m pytest tests\test_interview_report_workflow.py tests\test_interview_report_schema.py tests\test_interview_report_api.py -v
```

## 真实 HTTP 冒烟测试

运行真实 HTTP 冒烟测试前，请先启动 FastAPI 服务：

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8200
```

然后在另一个 PowerShell 窗口运行：

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe scripts\week7_smoke_test.py
```

冒烟测试用于验证真实 HTTP 服务是否可用，例如健康检查接口和面试报告生成接口。

## 项目包装检查

运行项目包装检查脚本：

```powershell
Set-Location .\ai-interview-agent-backend
.\.venv\Scripts\python.exe scripts\project_packaging_check.py
```

该脚本用于检查项目投递和展示前的关键材料是否齐全，包括：

- README.md
- .env.example
- requirements.txt
- pytest.ini
- scripts/week7_smoke_test.py
- app/main.py
- app/api/routes
- app/agents
- app/graphs
- app/services
- app/schemas
- tests

预期结果：

```text
项目包装检查通过：当前项目已经具备 Week 8 包装基础。
```

## 常见问题

### PowerShell 禁止执行 Activate.ps1

如果需要临时允许当前 PowerShell 窗口执行激活脚本：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

更推荐直接使用：

```powershell
.\.venv\Scripts\python.exe
```

### WinError 10013

检查 Windows 保留端口：

```powershell
netsh interface ipv4 show excludedportrange protocol=tcp
```

当前环境改用端口 `8200`。

### No module named fastapi

通常是虚拟环境没有激活，或者命令使用了系统 Python。

建议使用：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8200
```

### No module named app

确保当前目录为项目根目录：

```powershell
Set-Location .\ai-interview-agent-backend
```

### simple_workflow 无法导入 graph

该模块实际导出的对象名是：

```python
simple_workflow
```

正确命令：

```powershell
.\.venv\Scripts\python.exe -c "from app.graphs.simple_workflow import simple_workflow; print('导入成功')"
```

### Chroma 向量维度不一致

确认文档和查询使用同一个 Embedding 模型，并在模型或词表变化后重新建立索引。

## 项目表达

30 秒版本：

> AI-Interview 是一个面向求职场景的智能模拟面试系统，围绕简历解析、岗位匹配、RAG 出题、AI 评分和面试报告生成构建完整闭环。项目使用 FastAPI 提供后端接口，使用 Chroma 和 Redis 支撑 RAG 检索，使用 Agent 工具调用组织业务能力，并用 LangGraph 编排面试路由、评分重试和报告生成流程。

2 分钟版本：

> AI-Interview 是一个基于 RAG 与 Agent 的智能模拟面试系统。我围绕求职面试场景，设计了从简历解析、岗位匹配、RAG 出题、AI 评分到面试报告生成的完整链路。项目后端使用 FastAPI 和 Pydantic 构建接口与数据校验，使用 SQLite 保存岗位匹配、面试会话、题目、回答和报告等业务数据。RAG 部分使用 Chroma 做面试题库向量检索，并加入 Query Rewrite、重排序、Hit@K、MRR 和 Redis 缓存，提升检索稳定性和复用效率。Agent 部分通过 Tool Registry、Tool Executor、Function Calling 和 ReAct，把简历解析、岗位匹配和生成面试题等能力封装为可调用工具。复杂流程使用 LangGraph 实现条件路由、失败重试、Fallback 降级、AI 回答评分和面试报告生成。项目目前拥有 93 项自动化测试，并提供真实 HTTP 冒烟测试和项目包装检查脚本。

## 下一步计划

Week 8 将继续进入项目包装和求职冲刺：

- Docker Compose 一键启动。
- 完善 `.env.example`。
- 补充项目架构图和 Swagger 截图。
- 整理 GitHub README。
- 编写简历项目经历与个人优势。
- 练习 AI Agent 项目面试表达。
