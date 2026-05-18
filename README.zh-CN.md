# AutoPlan-V1

AutoPlan-V1 是一个用于放疗自动计划科研实验的 Python 原型项目。

核心思想：

- LLM 是计划指导者：读取处方、CT 信息、优化函数库和关键断层图像，生成 `optimization_settings.json`。
- matRad 是优化和评价引擎：读取 LLM 输出，执行优化并生成 `plan_evaluation.json`。
- Python 是主控程序：组织 LLM 和 matRad 的多轮闭环。

```text
LLM_Input -> ChatGPT -> LLM_Output -> matRad -> matRad_Output -> feedback -> ChatGPT
```

## 安全声明

本项目仅用于科研实验、流程原型和方法学探索，不用于临床直接决策、治疗计划批准或无人监督的患者治疗。任何输出都必须由具备资质的专业人员在合规科研流程下审查。

## 推荐运行方式

真实运行：

```powershell
python run_autoplan_real.py
```

测试完整闭环：

```powershell
python test/run_autoplan_test.py
```

只测试 LLM：

```powershell
python test/run_llm_only_test.py
```

只测试 matRad mock：

```powershell
python test/run_matrad_only_test.py
```

## 文件夹说明

- `LLM_Input/`：给 LLM 的输入，包括处方、CT 信息、优化函数库、当前优化目标和关键断层图像。
- `LLM_Output/`：LLM 的输出，也是 matRad 的输入。每轮保存 prompt、原始 LLM 响应和 `optimization_settings.json`。
- `matRad_Output/`：matRad 的输出，也是下一轮反馈给 LLM 的输入。每轮保存 `plan_evaluation.json`、MATLAB 输出日志和迭代记录。
- `autoplan_core/`：核心 Python 函数，按新手容易理解的文件名拆分。
- `matlab/`：AutoPlan 调用 matRad 的 MATLAB 接口脚本。
- `matlab_case/`：真实 matRad 病例或病例占位目录。
- `test/`：测试主程序、测试输入和 pytest 测试。默认不依赖真实 OpenAI API 或 MATLAB/matRad。
- `docs/`：项目结构、快速开始和闭环设计说明。

## 修改真实运行参数

打开 `run_autoplan_real.py`，修改顶部 `USER CONFIGURATION AREA`：

```python
PROJECT_NAME = "case_001_real_autoplan"

LLM_INPUT_DIR = Path("LLM_Input")
LLM_OUTPUT_DIR = Path("LLM_Output")
MATRAD_OUTPUT_DIR = Path("matRad_Output")

CHATGPT_MODEL = "gpt-4.1"
MAX_ITERATIONS = 5

MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
MATLAB_SCRIPT_DIR = Path("matlab")
MATLAB_CASE_DIR = Path("matlab_case")
MATLAB_START_MODE = "gui_keep_open"
MATLAB_TIMEOUT_SECONDS = 3600
```

真实运行还需要设置 OpenAI API key：

```powershell
$env:OPENAI_API_KEY = "your_api_key_here"
```

不要把 API key 写入代码、README、测试或 Git 提交中。

## 如何让 Python 调用 MATLAB / matRad

Python 通过 `subprocess` 启动本地 `matlab.exe`，并让 MATLAB 执行项目中的 `.m` 文件。所有真实 MATLAB 调用都会先执行类似逻辑：

```matlab
addpath(genpath(matlab_script_dir));
addpath(genpath(matrad_root));
cd(matrad_root);
try
    matRad_rc;
catch
    warning('matRad_rc failed or is not required, continue with addpath.');
end
```

然后再调用 AutoPlan 项目脚本：

```matlab
run_matrad_optimization_from_json(matlab_case_dir, optimization_json, output_dir);
```

当前项目中的本机路径示例：

```python
MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
```

建议按顺序检查：

```powershell
E:\anaconda\python.exe -u test/test_matlab_startup.py
E:\anaconda\python.exe -u test/test_matrad_path.py
E:\anaconda\python.exe -u test/test_python_call_matlab_smoke.py
```

这三个脚本是本地诊断脚本，不作为 pytest 必须通过项。Codex 自动审查环境可能不能启动你本机的 MATLAB，因此在 Codex 环境中 MATLAB 启动失败不代表代码错误。

## 如何用 MATLAB GUI 模式运行

真实运行支持三种 MATLAB 启动模式，在 `run_autoplan_real.py` 中修改：

```python
MATLAB_START_MODE = "batch"
```

`batch`：后台运行，使用 `matlab.exe -batch`。适合流程稳定后的批量运行。

```python
MATLAB_START_MODE = "gui_wait"
```

`gui_wait`：打开 MATLAB GUI，执行完成后自动关闭。适合观察 MATLAB 是否能正常启动，同时仍等待执行完成。

```python
MATLAB_START_MODE = "gui_keep_open"
```

`gui_keep_open`：打开 MATLAB GUI，执行完成后 MATLAB 保持打开。Python 会轮询 `plan_evaluation.json`，文件生成后认为本轮 matRad 完成。推荐新手真实运行时先用这个模式，方便查看 workspace、路径、报错和 matRad 图形。

## 运行 AutoPlan 监控 GUI

监控 GUI 只读取状态文件，不会启动真实计算。

先开一个 PowerShell：

```powershell
E:\anaconda\python.exe -u run_autoplan_monitor_gui.py
```

再开另一个 PowerShell：

```powershell
E:\anaconda\python.exe -u run_autoplan_real.py
```

监控窗口会读取：

```text
matRad_Output/autoplan_status.json
matRad_Output/autoplan_events.log
```

并显示当前迭代、阶段、状态、错误信息和最近事件。

## 单独打开 MATLAB GUI 跑 matRad example2

如果只想验证 MATLAB GUI 和 matRad 自带 example2 photons 是否能运行：

```powershell
E:\anaconda\python.exe -u test/run_matrad_example2_gui.py
```

这个脚本会打开 MATLAB Desktop，加载 matRad 路径，进入 matRad 根目录，并运行：

```matlab
run('examples/matRad_example2_photons.m');
```

它是本地诊断脚本，不加入 pytest。GUI 模式用于观察和调试，batch 模式用于稳定后自动运行。

## 运行 matRad example2 photons 的 batch-safe 桥接

当前真实 matRad 桥接函数位于：

```text
matlab/run_matrad_optimization_from_json.m
```

Python 会通过 `autoplan_core/call_matrad.py` 启动 MATLAB，并在 MATLAB 中执行：

```matlab
run_matrad_optimization_from_json(matlab_case_dir, optimization_json, output_dir);
```

该函数当前会运行一个 batch-safe 版本的 matRad example2 photons 核心流程：

```text
加载 TG119.mat
-> 构建 photon plan
-> matRad_generateStf
-> matRad_calcDoseInfluence
-> matRad_fluenceOptimization
-> 提取基础 DVH/剂量统计
-> 写出 plan_evaluation.json
```

如果只想测试 Python 调 MATLAB 运行 example2，而暂时不调用 ChatGPT，可以运行：

```powershell
E:\anaconda\python.exe -u test/run_matrad_example2_real.py
```

输出位于：

```text
test/matRad_Output/example2_real/plan_evaluation.json
test/matRad_Output/example2_real/matlab_stdout.txt
test/matRad_Output/example2_real/matlab_stderr.txt
```

当前版本为了先稳定跑通 example2，仍主要使用 TG119 示例自带的 `cst` 优化目标。把任意 LLM objective 精确转换为 matRad objective class 并写入 `cst{row,6}` 是下一步集成工作。

## 修改测试参数

打开 `test/run_autoplan_test.py`，修改顶部测试配置：

```python
PROJECT_NAME = "case_001_test_autoplan"
LLM_INPUT_DIR = Path("test/LLM_Input")
LLM_OUTPUT_DIR = Path("test/LLM_Output")
MATRAD_OUTPUT_DIR = Path("test/matRad_Output")
MAX_ITERATIONS = 3
```

测试程序默认不调用真实 OpenAI API，也不调用真实 MATLAB/matRad。

## 运行 pytest

```powershell
pytest
```

或：

```powershell
pytest test/pytest_tests -v
```

## 检查项目结构

```powershell
python test/check_project_structure.py
```

成功时会输出：

```text
Project structure check passed.
```

## 文档

- `docs/beginner_quick_start.md`
- `docs/project_structure.md`
- `docs/workflow_design.md`
