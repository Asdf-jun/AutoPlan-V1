# 闭环工作流设计

AutoPlan-V1 的闭环由四个角色组成：

1. `LLM_Input/` 提供处方、CT 信息、优化函数库、当前目标和关键断层图像。
2. ChatGPT 根据输入生成 `optimization_settings.json`。
3. matRad 读取 `optimization_settings.json`，完成优化和评价，输出 `plan_evaluation.json`。
4. Python 读取 `plan_evaluation.json`，如果计划不合格，就把评价结果反馈给下一轮 ChatGPT。

```text
LLM_Input
-> build_first_prompt()
-> call_real_chatgpt()
-> LLM_Output/iteration_001/optimization_settings.json
-> call_real_matrad()
-> matRad_Output/iteration_001/plan_evaluation.json
-> build_feedback_prompt()
-> next iteration
```

## 第 1 轮

第 1 轮没有历史计划，Python 会调用：

```text
load_llm_input_folder()
-> build_first_prompt()
-> call_real_chatgpt()
-> check_optimization_settings()
-> call_real_matrad()
-> read_plan_evaluation()
```

主要输出：

```text
LLM_Output/iteration_001/prompt_to_llm.txt
LLM_Output/iteration_001/raw_llm_response.txt
LLM_Output/iteration_001/optimization_settings.json
matRad_Output/iteration_001/plan_evaluation.json
matRad_Output/iteration_001/iteration_summary.json
```

## 反馈轮

如果 `plan_evaluation.json` 中 `pass=false`，下一轮 prompt 会包含：

- 上一轮 `optimization_settings.json`
- 上一轮 `plan_evaluation.json`
- DVH 指标
- constraint violations
- `feedback_for_llm`
- 迭代历史

LLM 只负责修改优化函数、剂量目标和权重。matRad 仍负责优化和评价。

## MATLAB 启动模式

真实 matRad 调用由 `autoplan_core/call_matrad.py` 管理。

`MATLAB_START_MODE = "batch"`：

- 使用 `matlab.exe -batch` 后台运行。
- 适合稳定后的批量运行。

`MATLAB_START_MODE = "gui_wait"`：

- 使用 MATLAB Desktop 打开 GUI。
- 执行完成后自动退出 MATLAB。
- 适合观察启动过程，但仍由 Python 等待 MATLAB 结束。

`MATLAB_START_MODE = "gui_keep_open"`：

- 使用 MATLAB Desktop 打开 GUI。
- MATLAB 执行完成后保持打开。
- Python 每 5 秒轮询 `plan_evaluation.json`。
- 文件生成后 Python 认为本轮完成，MATLAB GUI 留给用户查看 workspace、路径和图形。

所有真实 MATLAB 调用都会先执行：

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

然后执行 AutoPlan MATLAB 函数：

```matlab
run_matrad_optimization_from_json(matlab_case_dir, optimization_json, output_dir);
```

## 状态文件和监控 GUI

真实闭环运行时，Python 会写入：

```text
matRad_Output/autoplan_status.json
matRad_Output/autoplan_events.log
```

常见 stage：

- `start`
- `load_input`
- `build_prompt`
- `call_llm`
- `validate_llm_output`
- `save_llm_output`
- `call_matrad`
- `wait_matrad_output`
- `read_matrad_output`
- `evaluate_pass`
- `finish`
- `error`

`run_autoplan_monitor_gui.py` 只读取这些状态文件，不启动真实计算。

## 停止条件

闭环在以下任一条件满足时停止：

- `plan_evaluation.pass == true`
- 达到 `MAX_ITERATIONS`

最终结果保存到：

```text
matRad_Output/final_summary.json
```

## mock 测试闭环

测试闭环使用：

- `call_mock_chatgpt()`
- `call_mock_matrad()`

因此 pytest 不需要 OpenAI API key，也不需要 MATLAB/matRad。
