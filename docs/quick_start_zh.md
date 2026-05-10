# 快速开始

## 1. 安装依赖

```powershell
python -m pip install -r requirements.txt
```

## 2. 检查项目结构

```powershell
python tools/check_project_structure.py
```

成功时会输出：

```text
Project structure check passed.
```

## 3. 只测试 LLM 生成优化参数

```powershell
python run_propose_objectives.py
```

默认输出：

```text
outputs/propose_test/optimization_settings.json
outputs/propose_test/prompt.txt
```

## 4. 只测试 matRad/mock 桥接

```powershell
python run_matrad_only.py
```

默认输出：

```text
outputs/matrad_test/plan_evaluation.json
```

## 5. 跑完整闭环

```powershell
python run_autoplan_experiment.py
```

默认使用 dry-run LLM 和 mock matRad，不依赖真实 OpenAI API 或 MATLAB。

## 6. 跑测试

```powershell
pytest tests/ -v
```

## 7. 推荐修改方式

新手建议打开 `run_autoplan_experiment.py`，只修改顶部 `USER CONFIGURATION AREA`：

```python
CASE_INPUTS_JSON = Path("examples/case_001/input/case_inputs.json")
CASE_DIR = Path("examples/case_001")
OUTPUT_DIR = Path("outputs/case_001_experiment")
MODEL = "gpt-4.1"
DRY_RUN_LLM = True
MATLAB_MODE = "mock"
MAX_ITERATIONS = 3
```

CLI 仍然保留，适合批量运行和服务器任务。
