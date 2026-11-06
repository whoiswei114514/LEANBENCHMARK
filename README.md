# LEANBENCHMARK

**从论文、论文集和标准解答出发，评测 LLM 的 Lean 形式化证明能力。**

Human idea. AI implementation. 可自行部署的开源研究框架，不是已经得到实验证实的模型排行榜。

## 启动

需要 Docker Engine / Docker Desktop 的 **Linux containers** 模式和可访问 GitHub 的网络。
Lean/mathlib 首次构建会下载工具链和缓存，占用数 GB，可能需要较长时间。

```powershell
git clone https://github.com/whoiswei114514/LEANBENCHMARK.git
cd LEANBENCHMARK
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
```

Linux / macOS：

```sh
git clone https://github.com/whoiswei114514/LEANBENCHMARK.git
cd LEANBENCHMARK
sh scripts/setup.sh
```

控制台：**http://127.0.0.1:18765**。API 文档：`/docs`。
端口冲突时修改本地 `.env` 中的 `PORT`，再运行 `docker compose up -d`。
没有 API Key 也可以浏览题库、上传资料和检查已有参考证明；不会自动产生模型调用费用。

在 Settings 分别填写 solver / reviewer 的 `base_url`、`API Key`、`model_id`。
支持兼容 `/chat/completions` 的 HTTP API，包括本地模型服务。
若 endpoint 明确拒绝 `max_tokens` 或 `temperature`，客户端会保留数字预算并进行有限参数兼容重试；
实际发送参数随证明尝试记录，服务端错误不会被无条件重试。推理 token 与可见输出 token 的统计差异必须纳入模型比较。
本机模型服务在容器里应使用 `http://host.docker.internal:端口/v1`，而不是容器自己的 localhost。
独立 reviewer 必须使用不同模型 ID 或不同 endpoint。密钥在数据卷中加密保存，不进入 Git。

## 精确协议

| 难度 | 实际目录 | 目标难度 | 每轮题数 | 每题分值 | 通过条件 |
|---|---|---|---:|---:|---|
| low | `Title/low` | 高考证明大题 | 100 | 1 | Lean QED |
| medium | `Title/medim` | 非数学专业本科 | 60 | 3 | Lean QED |
| high | `Title/high` | 数学考研 | 60 | 5 | Lean QED |
| xhigh | `Title/xigh` | 相对简单的研究论文定理 | 20 | 10 | QED + agent |
| max | `Title/max` | 重大且已有形式化的定理 | 5 | 50 | QED + agent + 人类 |
| Impossible | `Title/Impossible` | 极困难或存在争议的前沿挑战 | 1 | 200 | QED + agent + 人类 |

**完整一轮为 246 题、1230 分。** 保留需求中的 `medim`、`xigh` 目录拼写。
`high 以下` 的每日生成按包含 high 实现，与 high 及以下的 QED 规则一致。
Impossible 是挑战等级，不是关于数学不可证明性的断言。

QED 指固定目标在 Lean 中通过编译及传递公理检查，不是模型输出一个 `QED` 字符串。
允许的基础公理仅为 `propext`、`Classical.choice`、`Quot.sound`。
`sorry`、额外公理、`native_decide`、不安全元编程和模型自改目标均不接受。
目标类型检查不等于目标已有证明；未解决题目的 target-only 验证会明确记录。

## 资料到评测

1. Sources 上传 PDF、TXT、Markdown、TeX、JSON、CSV 或 ZIP 论文集。扫描版 PDF 需先做 OCR。
2. 从资料提取候选题。AI 生成题目、固定 Lean 命题及参考证明，检查器编译参考证明，独立 reviewer 检查语义和难度。
3. Tasks 检查题目来源、命题、范围、参考证明及难度，必要时人工校订。校准通过才能纳入完整轮次。
4. Runs 启动 smoke 或完整轮次。solver 获得资料和不可变的目标，提交证明；系统逐次返回 Lean 错误，直到预算耗尽或 QED。
5. Reviews 执行独立 agent / 人类审核。尚未完成审核不计分；结果、证明、诊断、模型、token 用量和快照哈希可导出。

**当前执行范围：** 固定 Mathlib 项目中的 tactic-term 证明，支持局部 `have`、`let` 和子证明。
它不是能任意安装依赖、改写多个 Lean 项目或自动完成整篇论文形式化的通用终端 agent。
指定命题的生成与校订属于题库阶段，因此自由选择数学定义的能力尚未被完整测量。
引用库中现成定理属于 `library-assisted` 模式；不能将检索成功宣传为独立重建原论文证明。

## 每日题库

- low / medium / high：依据参考题和难度 rubric 生成原创候选，编译参考证明，独立审核目标与难度。
- xhigh：每日顺序查询 arXiv 数学新论文，遵守请求间隔，读取私有论文文本，抽取候选定理。发现论文不等于该论文已适合 xhigh。
- max / Impossible：固定的人工维护目录，不被每日任务覆盖。
- 运行时生成、验证或校订的记录同步写入私有数据卷 `/data/Title/low`、`medim`、`high`、`xigh`、`max`、`Impossible`；仓库 `Title/` 为版本化初始目录。运行时题库不会自动提交 Git。
- Settings 中显式开启每日更新并设定 UTC 小时、每级数量。默认关闭，避免未授权的持续 API 费用。
- 手动 Daily 运行和从 Source 提取均会调用已配置模型。失败、部分完成和重复条目都有单独状态。
- 服务器停止期间不执行；重新启动后当日过时任务可补执行一次，不追溯补扣多日费用。

## 题库真实性

仓库区分 `candidate`、`ready` 与 `full_eligible`。可编译不代表教育难度已经校准。
原始参数化开发样题是基础设施种子，不应宣称为 220 道独立的高考或考研真题。
同族变体不能跨训练/测试划分，正式研究必须做题族去重、难度审核与污染分析。

完整轮次只从已验证且难度确认的题目抽样；任何级别不足均明确拒绝，**不会用简单重复题补足，也不会静默降低分母**。
Smoke 明确不可与完整 1230 分成绩比较。固定难题的数学状态、Lean 状态、来源和未完成的适配工作分别记录，见 [来源说明](docs/SOURCES.md)。
尤其不得把一个重大定理的弱子命题当作整个定理已经通过。

## 架构与安全

```text
Browser -> FastAPI + SQLite -> model endpoint
                    |
                    +--> authenticated private runner -> one fresh Lean container per attempt
```

Web 不挂载 Docker socket。Runner 内部挂载 Docker socket，因此属于受信任的主机管理组件，不能暴露公网。
Lean 子容器无网络、非 root、只读文件系统、无 capabilities，限制 2 GiB、1 CPU、128 进程与 120 秒墙钟。
证明采用保守的词法限制和公理审计；这不是已做完形式化安全证明的任意 Lean 代码沙箱。
恶意多租户部署还需要 VM 级隔离、身份认证、审计和渗透测试。见 [安全说明](SECURITY.md)。

默认只发布 loopback 端口。需要共享服务时设置 `ADMIN_TOKEN` 和 `ALLOWED_HOSTS`，在前面加 TLS 与真实用户认证。
人工审核记录包含 reviewer_name、理由和证明哈希，但该姓名字段不是可验证的身份签名。
加密密钥和数据库同在私有数据卷中：它防止明文泄漏，不防止拥有该卷的主机管理员。

## 开发与验证

```sh
python -m venv .venv
# activate .venv
pip install -r requirements.lock
pip install --no-deps -e ".[test]"
pytest -q
ruff check leanbenchmark runner tests
cd frontend
npm ci
npm test
npm run build
```

服务运行后，检查种子参考证明（可能耗时较长）：

```sh
python -m leanbenchmark.cli validate-corpus --url http://127.0.0.1:18765
```

真实 Lean 工具链固定为 `leanprover/lean4:v4.33.1`，Mathlib commit
`0df444a360eaa60ab8c11dca51a86af692955474`。
部分来源条目最初审读于 4.24 的不可变源码引用；运行验证以实际镜像和工具链记录为准。
完整成绩比较要求相同题库快照、Lean 镜像 ID、抽样种子、提示词协议、重试/token 预算和评审配置。
CI 单元测试使用标明的测试替身，不应误称为数学证明或真实模型成绩。

## 论文、署名与授权

研究设计论文：[LEANBENCHMARK](paper/LEANBENCHMARK.md)，[中文方法说明](docs/METHOD.md)。
论文分析资料阅读、数学建模、Lean 编程、库检索、错误定位及调试能力的联合测量价值，同时讨论偏差和局限；
**这些优势是可检验的设计假设，不是捏造的实验证据。**

- **人类提出创意、等级、权重及审核要求。**
- **AI（OpenAI Codex）编写代码、测试、工程文档和论文草稿。**
- GitHub 账户是发布账户，不据此虚构个人学术署名或人类评审。
- 代码：MIT；原始方法论文：CC BY 4.0；外部论文和项目保留各自授权。
- 不将未获重分发许可的外部论文 PDF、用户资料、密钥、模型响应数据库提交到仓库。
