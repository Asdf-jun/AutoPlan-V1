# llm_matrad_autoplan

`llm_matrad_autoplan` 是一个用于放疗自动计划研究的 Python 原型项目。当前目标是搭建 LLM 与 matRad 之间的闭环：

```text
读取 JSON -> 构建 prompt -> 调用 LLM/dry-run -> 生成 optimization_settings.json -> 调用 matRad/mock -> 生成 plan_evaluation.json -> 不合格则反馈给 LLM -> 多轮迭代
```

## 重要安全声明

本项目仅用于科研探索、流程原型和自动计划方法学研究，不用于临床直接决策、治疗计划批准或无人监督的患者治疗。任何由本项目生成的剂量目标、优化权重、计划评价或总结，都必须在合规科研流程下由具备资质的专业人员审查。

## 推荐目录结构与新手运行方式

现在推荐使用根目录三个主程序：

- `run_autoplan_experiment.py`：完整闭环主程序。
- `run_propose_objectives.py`：只测试 LLM 生成 `optimization_settings.json`。
- `run_matrad_only.py`：只测试 matRad/mock 生成 `plan_evaluation.json`。

新手建议先运行：

```powershell
python run_autoplan_experiment.py
```

默认使用：

- dry-run LLM，不调用真实 OpenAI API。
- mock matRad，不调用 MATLAB。
- 示例输入：`examples/case_001/input/`
- 结果输出：`outputs/`

CLI 仍然保留，适合批量运行、服务器任务和自动化脚本：

```powershell
python -m llm_matrad_autoplan.cli --help
python -m llm_matrad_autoplan.cli run-loop --help
```

核心包名统一为 `llm_matrad_autoplan`。旧包名 `rt_llm_planner` 现在只是兼容层，旧导入仍可用，但新代码不再推荐使用。

## 安装依赖

```powershell
python -m pip install -r requirements.txt
```

## 检查项目结构

```powershell
python tools/check_project_structure.py
```

成功时会输出：

```text
Project structure check passed.
```

## 运行测试

```powershell
pytest tests/ -v
```

## 三个推荐主程序

### 完整闭环

```powershell
python run_autoplan_experiment.py
```

打开文件顶部 `USER CONFIGURATION AREA` 修改常用参数：

```python
CASE_INPUTS_JSON = Path("examples/case_001/input/case_inputs.json")
CASE_DIR = Path("examples/case_001")
OUTPUT_DIR = Path("outputs/case_001_experiment")
MODEL = "gpt-4.1"
DRY_RUN_LLM = True
MATLAB_MODE = "mock"
MAX_ITERATIONS = 3
```

### 只测试 LLM

```powershell
python run_propose_objectives.py
```

输出：

```text
outputs/propose_test/prompt.txt
outputs/propose_test/optimization_settings.json
```

### 只测试 matRad/mock

```powershell
python run_matrad_only.py
```

输出：

```text
outputs/matrad_test/plan_evaluation.json
```

## 推荐导入路径

```python
from llm_matrad_autoplan.core.workflow import run_closed_loop
from llm_matrad_autoplan.llm.prompt_builder import build_initial_planning_prompt
from llm_matrad_autoplan.llm.client import generate_optimization_settings
from llm_matrad_autoplan.llm.output_validator import validate_llm_output
from llm_matrad_autoplan.matrad.bridge import MatRadBridge
from llm_matrad_autoplan.evaluation.plan_evaluator import build_constraint_violations
from llm_matrad_autoplan.io.io_utils import load_json, save_json
```

旧导入仍可工作：

```python
from rt_llm_planner.workflow import run_closed_loop
```

但新代码建议使用 `llm_matrad_autoplan.*`。

## 设置 OpenAI API Key

不要把 API key 写入代码、README、测试或 Git 提交中。请使用环境变量。

当前 PowerShell 终端临时设置：

```powershell
$env:OPENAI_API_KEY = "your_api_key_here"
```

持久写入当前 Windows 用户环境：

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "your_api_key_here", "User")
```

持久设置后，需要重启 PyCharm 或终端，新的环境变量才会被 Python 进程读取。

## 文档

- [项目结构](docs/project_structure.md)
- [快速开始](docs/quick_start_zh.md)
- [workflow 设计](docs/workflow_design.md)
