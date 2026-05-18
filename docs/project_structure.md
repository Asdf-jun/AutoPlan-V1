# 项目结构

AutoPlan-V1 当前采用“新手友好型科研项目”结构，不再以 CLI 作为主要入口。

```text
AutoPlan-V1/
├── run_autoplan_real.py
├── run_autoplan_monitor_gui.py
├── autoplan_core/
├── LLM_Input/
├── LLM_Output/
├── matRad_Output/
├── matlab/
├── matlab_case/
├── test/
├── docs/
├── requirements.txt
├── README.md
├── README.zh-CN.md
├── pytest.ini
└── .gitignore
```

## 根目录主程序

`run_autoplan_real.py`

真实科研实验入口。用户修改顶部 `USER CONFIGURATION AREA` 后直接运行：

```powershell
python run_autoplan_real.py
```

该脚本用于真实 ChatGPT + 真实 MATLAB/matRad，不包含 mock/test 变量。

`run_autoplan_monitor_gui.py`

AutoPlan 运行进度监控界面。它只读取 `matRad_Output/autoplan_status.json` 和 `matRad_Output/autoplan_events.log`，不启动真实计算。

## autoplan_core/

核心 Python 函数，按功能拆分：

- `read_json_files.py`：读写 JSON、文本文件，加载 `LLM_Input/`。
- `build_llm_prompt.py`：构建首轮 prompt 和反馈 prompt。
- `call_chatgpt.py`：真实 ChatGPT 调用和测试用 mock ChatGPT。
- `check_llm_output.py`：校验 `optimization_settings.json`。
- `call_matrad.py`：真实 MATLAB/matRad 调用、MATLAB GUI 模式、测试用 mock matRad。
- `read_matrad_output.py`：读取并校验 `plan_evaluation.json`。
- `evaluate_plan.py`：根据 DVH 和处方生成约束违反、评分和反馈。
- `progress_status.py`：写入/读取 AutoPlan 状态文件和事件日志。
- `save_iteration_record.py`：保存每轮记录和最终 summary。
- `run_autoplan_loop.py`：真实闭环、测试闭环、LLM-only 测试和 matRad-only 测试的主控逻辑。

## LLM_Input/

真实运行给 LLM 的输入：

- `prescription.json`
- `ct_info.json`
- `objective_library.json`
- `current_objectives.json`
- `ct_slice.png`

## LLM_Output/

真实运行中 LLM 的输出，也是 matRad 的输入：

```text
LLM_Output/iteration_001/prompt_to_llm.txt
LLM_Output/iteration_001/raw_llm_response.txt
LLM_Output/iteration_001/optimization_settings.json
```

## matRad_Output/

真实运行中 matRad 的输出，也是下一轮 LLM 的反馈输入：

```text
matRad_Output/iteration_001/plan_evaluation.json
matRad_Output/iteration_001/matlab_stdout.txt
matRad_Output/iteration_001/matlab_stderr.txt
matRad_Output/iteration_001/iteration_summary.json
matRad_Output/autoplan_status.json
matRad_Output/autoplan_events.log
matRad_Output/final_summary.json
```

## matlab/

AutoPlan 调用 matRad 的 MATLAB 脚本：

- `run_matrad_optimization_from_json.m`：真实优化入口，当前运行 batch-safe 的 matRad example2 photons 核心流程并输出 `plan_evaluation.json`。
- `run_matrad_smoke_test_from_json.m`：烟雾测试入口，只验证 Python -> MATLAB -> 项目 `.m` 文件 -> JSON 输出。
- `import_llm_optimization_json_to_cst.m`：LLM objective 转 matRad `cst{row,6}` 的接口框架。
- `evaluate_matrad_plan_to_json.m`：从 matRad 结果提取基础评价并写出 JSON。

## matlab_case/

真实 matRad 病例或病例占位目录。当前 example2 桥接主要使用 matRad 自带 TG119 示例数据；后续真实病例集成时可在这里放置病例入口文件或说明。

## test/

测试主程序、测试输入和本地诊断脚本：

- `test/run_autoplan_test.py`：完整 mock 闭环。
- `test/run_llm_only_test.py`：只测试 LLM 输入到优化参数。
- `test/run_matrad_only_test.py`：只测试 optimization JSON 到 mock matRad 评价。
- `test/run_matrad_example2_real.py`：本地诊断，batch 模式运行 matRad example2。
- `test/run_matrad_example2_gui.py`：本地诊断，GUI 模式运行 matRad example2。
- `test/test_matlab_startup.py`：本地诊断，测试 MATLAB 能否启动。
- `test/test_matrad_path.py`：本地诊断，测试 MATLAB 能否找到 `matRad_rc.m`。
- `test/test_python_call_matlab_smoke.py`：本地诊断，测试 Python 调项目 MATLAB 脚本并输出 JSON。
- `test/pytest_tests/`：pytest 测试，不依赖真实 MATLAB 或真实 OpenAI API。

## docs/

项目说明文档：

- `beginner_quick_start.md`：新手快速开始。
- `project_structure.md`：项目结构说明。
- `workflow_design.md`：闭环流程和 MATLAB 启动模式说明。

## 重要原则

- 真实输入、真实输出和测试输入、测试输出分开。
- pytest 只测 mock 逻辑，不依赖真实 MATLAB、matRad 或 OpenAI API。
- MATLAB GUI 相关脚本是本地诊断脚本，不作为自动测试必跑项。
- 不要把 API key、真实患者数据、DICOM、`.mat` 大文件提交到 Git。
