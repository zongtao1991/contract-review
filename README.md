# 合同审查平台 v2.1

AI + 规则混合驱动的合同审查平台 - 管理后台版

## 功能特性

### 1. 核心审查功能
- **文字错误检测**：错别字、标点符号、数字格式、日期、重复文字
- **模糊表述检测**：模糊词、权责不清、时间/金额/条件不明确
- **法律合规检测**：违约金、格式条款、管辖权、劳动合同、担保条款、违法条款
- **AI 语义分析**：深度理解合同条款，智能识别风险点
- **法条库联动**：AI 生成审查建议时自动引用《民法典》《劳动合同法》等具体法条

### 2. 管理后台与日志系统
- **管理后台界面**：新增 `/admin` 路由，支持：
  - 数据概览仪表盘
  - 任务历史查询
  - 活跃任务监控
  - 模板库管理
  - 系统日志查看
  - 系统工具（清理存储、日志下载）
- **深度日志记录**：集成 loguru，在 `ai_provider.py` 中记录：
  - 每次 AI 调用的 Prompt 内容
  - Token 消耗统计
  - 响应耗时
  - 失败时完整的错误堆栈 (Traceback)
  - 日志文件位置：`logs/app.log` 和 `logs/ai_calls.log`
- **并发安全控制**：`TASK_STORAGE` 已升级为线程安全模式，使用 `threading.Lock` 确保多用户并发上传时的数据隔离

### 3. 高性能文件处理
- **超大文件支持**：最大限制 100MB
- **分段上传逻辑**：
  - 超过 10MB 的文件自动启用异步处理模式
  - 大文件分段读取，避免内存溢出
  - 实时反馈进度提示（"文件解析中"、"规则引擎扫描"、"AI 深度研读法律条文..."等）
- **异步任务处理**：FastAPI BackgroundTasks，支持轮询任务进度

### 4. 业务逻辑深度扩展

#### 模板库功能
- 新增 `/api/templates` API 端点
- 支持上传、管理"标准范本"
- 审查时自动对比目标合同与范本的偏离度（Deviation Analysis）
- 标出不一致的敏感条款（缺少、新增、差异）

#### 要素自动提取
- 在审查结果中自动生成'关键摘要'表格
- 自动提取：
  - 合同金额
  - 履行期限
  - 双方当事人 (甲方/乙方)
  - 争议解决地
  - 签订日期

#### 法条库联动
- 建立轻量级 `laws.json`，包含：
  - 《民法典》核心条款（合同编、物权编等）
  - 《劳动合同法》核心条款
  - 《担保法》相关条款
  - 《仲裁法》相关条款
- AI 在生成审查建议时，自动引用对应的具体法条
  - 例如："根据《民法典》第509条...当事人应当按照约定全面履行自己的义务"

### 5. 交互与导出优化

#### 全格式导出
- 审查结果页面增加'导出完整报告'按钮
- 支持导出为：
  - **DOCX 格式**：包含审查摘要、风险列表、要素表格、偏离度分析
  - **PDF 格式**：自动转换 DOCX 为 PDF（需要系统支持）
- 报告内容包括：
  - 审查摘要与合规指数
  - 风险问题列表（高/中/低风险分类）
  - 关键要素提取表格
  - 模板偏离度分析（如适用）

#### 前端提示增强
- 上传过程中增加仪式感的 Loading 提示：
  - "文件上传与解析"
  - "规则引擎扫描"
  - "AI 正在深度研读法律条文..."
  - "关键要素提取"
  - "范本偏离度分析"
- 每阶段有进度条和状态动画（脉冲效果）

## 安装

```bash
cd ~/Projects/contract-review
pip install -r requirements.txt
```

## 启动

```bash
python main.py
```

- 主页面：http://localhost:8080
- 管理后台：http://localhost:8080/admin

## API 文档

启动后访问：http://localhost:8080/docs

### 主要 API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 主页面 |
| `/admin` | GET | 管理后台 |
| `/api/upload` | POST | 上传并审查合同 |
| `/api/upload/async` | POST | 异步上传审查 |
| `/api/status/{task_id}` | GET | 查询任务状态 |
| `/api/compare` | POST | 比对两个合同版本 |
| `/api/templates` | GET/POST | 模板库管理 |
| `/api/export` | POST | 导出审查报告 |
| `/api/dashboard` | GET | 获取仪表盘数据 |
| `/api/tasks/history` | GET | 获取任务历史 |
| `/api/logs` | GET | 获取系统日志 |

## 技术栈

- **后端**：FastAPI + Uvicorn
- **文件处理**：python-docx (Word), PyMuPDF (PDF)
- **日志系统**：loguru
- **AI 服务**：OpenAI / Anthropic Claude / Google Gemini
- **前端**：纯前端单页面（深色主题）

## 目录结构

```
contract-review/
├── main.py                 # FastAPI 入口
├── ai_provider.py          # AI 服务提供者（含日志）
├── task_storage.py         # 线程安全任务存储
├── element_extractor.py    # 要素自动提取
├── template_manager.py     # 模板库管理
├── report_exporter.py      # 报告导出
├── law_library.py          # 法条库工具
├── checker.py              # 规则引擎
├── file_handler.py         # 文件处理
├── file_diff.py            # 版本比对
├── models.py               # 数据模型
├── laws.json               # 法条库数据
├── requirements.txt        # 依赖
├── README.md               # 本文档
├── templates/
│   ├── index.html          # 主页面
│   └── admin.html          # 管理后台
├── uploads/                # 上传文件目录
├── outputs/                # 输出文件目录
├── reports/                # 导出报告目录
└── logs/                   # 日志目录
```

## 配置说明

### AI 服务配置

设置环境变量以启用真实 AI 服务：

```bash
# OpenAI
export OPENAI_API_KEY=your-key
export OPENAI_MODEL=gpt-4

# Anthropic Claude
export ANTHROPIC_API_KEY=your-key
export ANTHROPIC_MODEL=claude-3-opus-20240229

# Google Gemini
export GOOGLE_API_KEY=your-key
export GOOGLE_MODEL=gemini-pro
```

### 文件大小配置

在 `main.py` 中修改：

```python
MAX_FILE_SIZE = 100 * 1024 * 1024  # 最大 100MB
SLICE_THRESHOLD = 10 * 1024 * 1024  # 超过 10MB 启用异步
```

## 注意事项

1. **PDF 导出**：PDF 导出功能可能需要系统安装 LibreOffice 或其他 PDF 转换工具
2. **大文件处理**：超过 10MB 的文件会自动使用异步模式，请通过轮询获取结果
3. **日志文件**：日志文件会按天轮换，保留 30 天
4. **模板管理**：模板数据存储在 `templates.json` 中，重启服务后保留
