# 一人公司 AI Agent 系统设计计划

## Context

构建一个通用的一人公司（OPC - One Person Company）运营系统，核心理念是 **人做决策，AI Agent 做执行**。通过 Claude Agent SDK 构建多 Agent 协作系统，让一个人可以驱动一家完整公司的运转。

## 整体架构

```
┌─────────────────────────────────────────────┐
│              你（CEO / 决策者）                │
│         唯一的人类，只负责决策和审核             │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│          Orchestrator（指挥中心 Agent）        │
│  接收指令 → 理解意图 → 拆解任务 → 分配 Agent   │
│  监控进度 → 汇总结果 → 请求人类决策             │
└───┬─────┬─────┬──────┬──────┬─────┬─────────┘
    │     │     │      │      │     │
    ▼     ▼     ▼      ▼      ▼     ▼
 产品   开发   设计   运营   客服   财务
 Agent  Agent  Agent  Agent  Agent  Agent
```

## 6 个 Agent 详细设计

### 1. Orchestrator（指挥中心）
- **角色**：总调度，所有指令的入口
- **能力**：
  - 解析用户自然语言指令，识别意图
  - 将指令拆解为多个子任务
  - 按依赖关系分配给下游 Agent
  - 汇总各 Agent 结果，生成统一报告
  - 遇到需要决策的节点，暂停并请求人类输入
- **工具**：任务队列、Agent 调度器、通知系统

### 2. Product Agent（产品经理）
- **角色**：需求分析与产品规划
- **能力**：
  - 竞品分析（爬取和分析竞品信息）
  - 用户反馈归纳（从客服 Agent 获取数据）
  - 生成 PRD 文档
  - 功能优先级排序（基于影响力/成本矩阵）
  - 制定迭代计划
- **输入**：用户想法、市场数据、用户反馈
- **输出**：PRD、功能清单、迭代路线图
- **工具**：Web 搜索、文档生成、数据分析

### 3. Dev Agent（开发者）
- **角色**：技术实现
- **能力**：
  - 根据 PRD 进行架构设计
  - 代码生成与编写
  - 代码审查与重构
  - 自动化测试
  - CI/CD 部署
- **输入**：PRD、设计稿、Bug 报告
- **输出**：可运行代码、技术文档、部署结果
- **工具**：代码编辑器、Git、终端、测试框架

### 4. Design Agent（设计师）
- **角色**：视觉设计与品牌
- **能力**：
  - UI/UX 设计（调用 AI 图像生成）
  - Logo 和品牌素材制作
  - 营销图片生成
  - 设计规范维护
- **输入**：产品需求、品牌规范
- **输出**：设计稿、素材文件、设计规范
- **工具**：图像生成 API、设计模板库

### 5. Marketing Agent（运营）
- **角色**：获客与内容运营
- **能力**：
  - 内容创作（文章、社媒帖子、视频脚本）
  - 多平台自动发布
  - SEO 优化建议
  - 数据分析与报告
  - A/B 测试方案设计
- **输入**：产品信息、目标受众、营销策略
- **输出**：内容日历、营销素材、数据报告
- **工具**：社媒 API、内容管理系统、分析工具

### 6. Support Agent（客服）
- **角色**：用户沟通与支持
- **能力**：
  - 自动问答（基于知识库 RAG）
  - 工单分类与优先级排序
  - 情绪识别与升级判断
  - 用户反馈收集与归纳
  - 复杂问题转人工
- **输入**：用户消息、知识库、产品文档
- **输出**：回复消息、问题汇总、升级通知
- **工具**：知识库检索、消息平台 API

### 7. Finance Agent（财务）
- **角色**：财务管理
- **能力**：
  - 自动记账（对接支付平台）
  - 财务报表生成
  - 成本分析与预警
  - 税务日历提醒
  - 收支趋势分析
- **输入**：交易数据、发票信息
- **输出**：财务报表、预警通知、分析报告
- **工具**：支付平台 API、电子表格

## 核心工作流

### 工作流 1：从想法到上线
```
你的想法
  → Orchestrator（拆解为产品+设计+开发任务）
    → Product Agent（输出 PRD）
    → Design Agent（输出 UI 设计）
    → Dev Agent（编码 + 测试 + 部署）
  → Orchestrator（汇总结果）
  → 你审核上线
```

### 工作流 2：日常运营循环
```
Marketing Agent（定时发布内容、收集数据）
  → Orchestrator（汇总周报）
  → 你查看数据、调整策略
Support Agent（自动回复用户、收集反馈）
  → Product Agent（分析反馈、建议迭代）
  → Orchestrator（汇报待决策事项）
  → 你决策下一步
```

### 工作流 3：Bug 修复
```
Support Agent（收到用户报 Bug）
  → Orchestrator（创建 Bug 工单）
  → Dev Agent（定位 + 修复 + 测试）
  → Orchestrator（通知你 + 更新用户）
```

## 技术实现方案

### 技术栈
- **Agent 框架**：Claude Agent SDK（Python）
- **工作流编排**：自研 Orchestrator（基于 Agent SDK 的 multi-agent 能力）
- **数据存储**：SQLite（轻量起步）→ 后续可迁移 PostgreSQL
- **消息队列**：内存队列起步 → 后续可接 Redis
- **API 层**：FastAPI（提供 HTTP 接口供外部系统调用）
- **前端交互**：CLI 优先 → 后续可加 Web Dashboard

### 项目结构
```
opc/
├── README.md
├── pyproject.toml
├── src/
│   ├── opc/
│   │   ├── __init__.py
│   │   ├── orchestrator/        # 指挥中心
│   │   │   ├── __init__.py
│   │   │   ├── agent.py         # Orchestrator Agent 定义
│   │   │   ├── router.py        # 意图识别与任务路由
│   │   │   └── scheduler.py     # 任务调度器
│   │   ├── agents/              # 各职能 Agent
│   │   │   ├── __init__.py
│   │   │   ├── product.py       # 产品 Agent
│   │   │   ├── dev.py           # 开发 Agent
│   │   │   ├── design.py        # 设计 Agent
│   │   │   ├── marketing.py     # 运营 Agent
│   │   │   ├── support.py       # 客服 Agent
│   │   │   └── finance.py       # 财务 Agent
│   │   ├── tools/               # Agent 可用工具
│   │   │   ├── __init__.py
│   │   │   ├── web_search.py    # 网页搜索
│   │   │   ├── file_ops.py      # 文件操作
│   │   │   ├── code_exec.py     # 代码执行
│   │   │   └── api_client.py    # 外部 API 调用
│   │   ├── memory/              # Agent 记忆系统
│   │   │   ├── __init__.py
│   │   │   └── store.py         # 知识库存储
│   │   └── config.py            # 全局配置
├── tests/
│   ├── test_orchestrator.py
│   ├── test_agents/
│   └── test_tools/
└── docs/
    └── architecture.md          # 架构设计文档
```

## 实施步骤

### Phase 1：基础框架（先做骨架）
1. 初始化项目结构（pyproject.toml、目录）
2. 实现 Orchestrator 核心逻辑（意图识别 + 任务分配）
3. 实现 Agent 基类（统一接口、工具注册、记忆机制）
4. 搭建 CLI 交互入口

### Phase 2：第一批 Agent（能跑起来）
5. 实现 Product Agent（需求分析 + PRD 生成）
6. 实现 Dev Agent（代码生成 + 基本部署）
7. 串通「想法→PRD→代码」完整工作流
8. 编写集成测试

### Phase 3：补齐 Agent（运营能力）
9. 实现 Marketing Agent（内容生成 + 发布）
10. 实现 Support Agent（自动客服 + 反馈收集）
11. 实现 Design Agent（UI 生成）
12. 实现 Finance Agent（记账 + 报表）

### Phase 4：打磨体验
13. Agent 记忆系统（跨会话上下文保持）
14. Web Dashboard（可视化管理）
15. 外部平台对接（微信、社媒、支付等）

## 验证方式

1. **Phase 1 验证**：通过 CLI 输入一条指令，Orchestrator 能正确拆解并路由
2. **Phase 2 验证**：输入「做一个 XX 功能」，能走完 产品→开发 的完整链路
3. **Phase 3 验证**：模拟日常运营，各 Agent 能自动执行并汇总报告
4. **端到端测试**：用 pytest 覆盖核心工作流
