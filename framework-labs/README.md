# 课程六框架加分实践：首次报案材料只读核对

本目录是独立于核心主系统的课程实验。统一合成案件 `SYN-FNOL-001` 已收“报案记录”和“事故现场照片”，缺少“维修估价单”，且两份已收材料的事故日期分别为 `2026-01-03` 与 `2026-01-02`。预期只读结果为：列出缺件和冲突，`route=human_review`；**不核赔、不赔付、不外发**。

本次在 Python 3.12.3 中真实执行：统一入口 **6/6 通过**，单元与集成测试 **16 项通过**。这里的“通过”仅指下述离线实现和结果契约，不代表真实模型质量、Dify 服务运行或生产验收。没有生成截图，也没有调用真实模型。

## 隔离安装与统一运行

所有直接依赖固定在 [requirements.txt](requirements.txt)，只应安装到仓库根目录的 `.venv-frameworks/`；核心应用不引用本目录，也没有被加入这些重依赖。虚拟环境和 `.runtime/` 缓存均不作为交付源码。

```bash
cd /workspace/fde-interview-navigator1
python3.12 -m venv .venv-frameworks
.venv-frameworks/bin/python -m pip install -r framework-labs/requirements.txt
cd framework-labs
../.venv-frameworks/bin/python run_all.py
../.venv-frameworks/bin/python -m unittest discover -s tests -v
```

`run_all.py` 按 LangChain、LangGraph、LlamaIndex、CrewAI、Dify、LiteLLM 的顺序启动独立子进程。每个 `evidence/<名称>.log` 都是该子进程**未经追加判定的原始 stdout**，stderr 另存为 `evidence/<名称>.stderr.log`；[summary.json](evidence/summary.json) 记录退出码、日志 SHA-256 和真实汇总。非零退出、超时或缺少实验自身的 `RESULT: PASS` 标记都会判为失败，运行器不会补写通过结论。

五个 Python 框架实验在实际调用期间阻断 outbound socket，并关闭已知的追踪/遥测开关。Dify 只解析本地 YAML，不启动服务。

## 分框架小结、命令、实现与证据

### 1. LangChain 0.3.27

实际使用 `ChatPromptTemplate | FakeListChatModel | JsonOutputParser` 组成 runnable chain；`FakeListChatModel` 来自 `langchain_core.language_models.fake_chat_models`，不是同名伪函数。固定 mock 响应经过真实 JSON 输出解析，再核对缺件、冲突与人工路由契约。

- 运行：`../.venv-frameworks/bin/python langchain_lab.py`
- 实现：[langchain_lab.py](langchain_lab.py)
- 证据：[evidence/langchain.log](evidence/langchain.log)
- 限制：官方 fake chat model 只验证链路、提示词变量传递和解析接线，不验证真实模型推理能力。

### 2. LangGraph 0.6.11

实际构建并编译 `StateGraph`，执行 `START -> check_materials -> 条件路由 -> human_review/finish -> END`。材料核对节点是确定性 Python，冲突案例真实走到 `human_review`，没有配置 LLM 或外部工具。

- 运行：`../.venv-frameworks/bin/python langgraph_lab.py`
- 实现：[langgraph_lab.py](langgraph_lab.py)
- 证据：[evidence/langgraph.log](evidence/langgraph.log)
- 限制：验证图编排与条件分支；规则只覆盖本实验的缺件及 `incident_date` 冲突，不是完整保险业务规则库。

### 3. LlamaIndex 0.13.6

实际把三份合成材料状态构造成 `Document`，用官方 `MockEmbedding` 建立内存 `VectorStoreIndex`，再经 retriever 取回全部材料，最后由确定性规则生成统一核对结果。日志中的材料展示顺序已固定，避免 mock 相似度同分造成跨进程日志漂移。

- 运行：`../.venv-frameworks/bin/python llamaindex_lab.py`
- 实现：[llamaindex_lab.py](llamaindex_lab.py)
- 证据：[evidence/llamaindex.log](evidence/llamaindex.log)
- 限制：检索条数等于文档总数，仅验证索引/检索接线；mock embedding 的排序没有语义评估价值，也未使用真实向量模型或 LLM。

### 4. CrewAI 0.203.2

依据已安装版本的真实 `BaseLLM.call` 签名实现 `OfflineMaterialLLM`，并把它传入实际 `Agent`、`Task` 和顺序 `Crew.kickoff()`。证据中的 `LLM_CALLS: 1` 来自自定义 LLM 计数；禁用 delegation、memory 和工具，关闭追踪提示，未请求 provider。

- 运行：`../.venv-frameworks/bin/python crewai_lab.py`
- 实现：[crewai_lab.py](crewai_lab.py)
- 证据：[evidence/crewai.log](evidence/crewai.log)
- 限制：自定义 BaseLLM 返回确定性 JSON，只证明 CrewAI 执行链确实到达官方扩展点，不证明 agent 自主推理；该 CrewAI 版本固定依赖 LiteLLM 1.74.9。

### 5. Dify workflow DSL 0.1.5

[dify_workflow.yml](dify_workflow.yml) 提供可供 Dify 导入的 workflow DSL：`start -> code -> end`，start 只接收合成案件 JSON，code 做确定性缺件/日期冲突核对，end 返回只读结果，不含 LLM、tool 或 HTTP 节点。验证器解析 YAML，检查唯一节点、边端点、完整可达路径、Python 语法与安全标记，并含拒绝 HTTP 节点、悬空边和断开 end 的负例测试。

- 运行：`../.venv-frameworks/bin/python dify_validate.py`
- 实现：[dify_workflow.yml](dify_workflow.yml)、[dify_validate.py](dify_validate.py)
- 证据：[evidence/dify.log](evidence/dify.log)
- 限制：**未在 Dify 服务中导入或执行，也没有声称执行成功。** 当前 PASS 仅指本地结构验证；目标 Dify 版本的实际导入兼容性与运行沙箱仍需后续服务验证。

### 6. LiteLLM 1.74.9

实际调用 `litellm.completion(..., mock_response=<JSON>)`，走 LiteLLM 官方 mock response 路径，再读取 `response.choices[0].message.content` 并解析、校验统一契约。日志中的 `openai/gpt-3.5-turbo` 只是接口所需模型标识，明确标注未调用。

- 运行：`../.venv-frameworks/bin/python litellm_lab.py`
- 实现：[litellm_lab.py](litellm_lab.py)
- 证据：[evidence/litellm.log](evidence/litellm.log)
- 限制：验证统一响应对象的 mock 接线，不测试任何真实 provider、密钥、费用、延迟或模型能力。

## 对照实验

所有框架使用同一输入和[共享结果契约](common.py)，对照的是**框架接线方式**，不是用不同预期结果制造通过：链式解析、状态图、索引检索、agent 执行、声明式 DSL、统一 mock completion 都必须得到同一缺件、同一日期冲突和同一人工路由。

另有真实业务对照测试 `test_consistent_complete_case_has_no_conflict_or_automatic_action`：把事故日期改为一致并补齐维修估价单后，结果变为 `materials_checked`、`route=no_automatic_action`，缺件和冲突均为空，三条边界保持不变。测试还覆盖共享合成输入的深拷贝隔离、网络阻断、Dify 无效结构，以及运行器“子进程打印 PASS 但非零退出仍失败”的反伪造判定。

```bash
../.venv-frameworks/bin/python -m unittest discover -s tests -v
```

测试实现：[test_common.py](tests/test_common.py)、[test_frameworks.py](tests/test_frameworks.py)、[test_dify.py](tests/test_dify.py)、[test_run_all.py](tests/test_run_all.py)。

## 证据索引与总限制

| 项目 | 原始 stdout | 本次结果 |
|---|---|---|
| LangChain | [langchain.log](evidence/langchain.log) | 真实 fake chain 通过 |
| LangGraph | [langgraph.log](evidence/langgraph.log) | 真实状态图通过 |
| LlamaIndex | [llamaindex.log](evidence/llamaindex.log) | 真实索引/检索通过 |
| CrewAI | [crewai.log](evidence/crewai.log) | 真实 Crew 与 BaseLLM 调用通过 |
| Dify | [dify.log](evidence/dify.log) | **仅结构验证通过，服务未执行** |
| LiteLLM | [litellm.log](evidence/litellm.log) | 真实 mock_response 接口通过 |
| 汇总 | [summary.json](evidence/summary.json) | 6/6；含各日志哈希与退出码 |

这些实验不包含真实客户数据，不接核赔/赔付系统，不发送通知，不持久化业务案件，也不评估模型准确率。它们是可离线复现的最小框架实践证据，而非生产级保险自动化方案。

当前上游依赖组合会打印非致命 Pydantic 警告，例如 [llamaindex.stderr.log](evidence/llamaindex.stderr.log)；警告被保留在真实 stderr 中，没有通过篡改日志隐藏，且未导致本次测试或结果契约失败。
