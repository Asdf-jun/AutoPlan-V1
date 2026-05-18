# ProjectMessage_ToGpt

本文档用于把 AutoPlan-V1 当前项目的代码架构思想、逻辑流程、关键文件用途和后续开发状态，整理成适合 ChatGPT 网页版直接读取的项目上下文。

如果要让 ChatGPT 继续协助开发，可以优先把本文档发给它，再补充具体任务。

---

## 1. 项目一句话概括

AutoPlan-V1 是一个用于放疗自动计划科研实验的 Python + MATLAB/matRad 原型项目。

核心闭环思想是：

```text
LLM_Input
-> Python 构建 prompt
-> ChatGPT/LLM 生成 optimization_settings.json
-> Python 启动 MATLAB
-> MATLAB 调用 matRad 优化
-> MATLAB 输出 plan_evaluation.json
-> Python 读取评价结果
-> 如果计划不合格，把评价反馈给 LLM 进入下一轮
```

项目定位：

- 用于科研实验和流程原型。
- 不用于临床直接决策。
- 真实运行和测试运行分离。
- 新手友好，不再以 CLI 作为主要入口。

---

## 2. 当前推荐项目结构

```text
AutoPlan-V1/
├── run_autoplan_real.py
├── autoplan_core/
│   ├── __init__.py
│   ├── read_json_files.py
│   ├── build_llm_prompt.py
│   ├── call_chatgpt.py
│   ├── check_llm_output.py
│   ├── call_matrad.py
│   ├── read_matrad_output.py
│   ├── evaluate_plan.py
│   ├── save_iteration_record.py
│   └── run_autoplan_loop.py
├── LLM_Input/
├── LLM_Output/
├── matRad_Output/
├── matlab/
│   ├── run_matrad_optimization_from_json.m
│   ├── run_matrad_smoke_test_from_json.m
│   ├── import_llm_optimization_json_to_cst.m
│   └── evaluate_matrad_plan_to_json.m
├── matlab_case/
├── test/
│   ├── run_autoplan_test.py
│   ├── run_llm_only_test.py
│   ├── run_matrad_only_test.py
│   ├── run_matrad_example2_real.py
│   ├── test_matlab_startup.py
│   ├── test_matrad_path.py
│   ├── test_python_call_matlab_smoke.py
│   ├── check_project_structure.py
│   ├── LLM_Input/
│   ├── LLM_Output/
│   ├── matRad_Output/
│   └── pytest_tests/
├── docs/
├── README.md
├── README.zh-CN.md
├── pytest.ini
└── requirements.txt
```

---

## 3. 架构设计思想

### 3.1 新手友好，而不是 CLI 优先

项目不再要求用户通过复杂 CLI 命令运行。

真实实验入口是：

```powershell
python run_autoplan_real.py
```

测试入口集中在 `test/` 文件夹：

```powershell
python test/run_autoplan_test.py
python test/run_llm_only_test.py
python test/run_matrad_only_test.py
python test/run_matrad_example2_real.py
```

### 3.2 真实运行和测试运行彻底分开

真实运行使用：

```text
LLM_Input/
LLM_Output/
matRad_Output/
run_autoplan_real.py
```

测试运行使用：

```text
test/LLM_Input/
test/LLM_Output/
test/matRad_Output/
test/*.py
```

mock 测试不会调用真实 OpenAI API，也不会调用真实 MATLAB/matRad。

### 3.3 Python 是主控，MATLAB/matRad 是优化引擎

Python 负责：

- 读写 JSON；
- 构建 LLM prompt；
- 调用 ChatGPT；
- 校验 LLM 输出；
- 启动 MATLAB；
- 读取 matRad 输出；
- 管理多轮迭代。

MATLAB/matRad 负责：

- 运行真实剂量优化；
- 计算或提取剂量评价指标；
- 写出 `plan_evaluation.json`。

### 3.4 JSON 是 Python、LLM、MATLAB 之间的接口

LLM 输出：

```text
LLM_Output/iteration_001/optimization_settings.json
```

matRad 输出：

```text
matRad_Output/iteration_001/plan_evaluation.json
```

闭环依赖这两个 JSON 文件传递信息。

---

## 4. 完整逻辑流程

### 4.1 真实闭环流程

入口：

```text
run_autoplan_real.py
```

流程：

```text
1. 读取 LLM_Input/
   - prescription.json
   - ct_info.json
   - objective_library.json
   - current_objectives.json
   - ct_slice.png

2. Python 构建中文 prompt
   - 初始轮使用 build_first_prompt()
   - 反馈轮使用 build_feedback_prompt()

3. 调用真实 ChatGPT
   - 读取 OPENAI_API_KEY
   - 可传入 CT 关键断层图像
   - 保存 raw_llm_response.txt

4. 校验 LLM 输出
   - structure 是否合法
   - objective_type 是否来自 objective_library
   - weight 是否在范围内
   - target dose 是否低于处方
   - safety_checks 是否全为 true

5. 保存 LLM 输出
   - prompt_to_llm.txt
   - raw_llm_response.txt
   - optimization_settings.json

6. Python 使用 subprocess 启动 MATLAB
   - matlab.exe -batch "addpath(...); run_matrad_optimization_from_json(...);"

7. MATLAB 运行 matRad example2 photons 核心优化流程
   - 加载 TG119.mat
   - 构建 photon plan
   - matRad_generateStf
   - matRad_calcDoseInfluence
   - matRad_fluenceOptimization
   - evaluate_matrad_plan_to_json

8. MATLAB 写出 plan_evaluation.json

9. Python 读取 plan_evaluation.json

10. 如果 pass=true，停止。
    如果 pass=false，构建反馈 prompt，进入下一轮。
```

### 4.2 当前真实 matRad 集成状态

当前 `matlab/run_matrad_optimization_from_json.m` 已经接入 matRad 自带示例：

```text
E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2\examples\matRad_example2_photons.m
```

但为了适合 Python 后台运行，不是直接 `run` 原脚本，而是实现了 batch-safe 版本：

- 不调用 `matRadGUI`；
- 不打开 figure；
- 不做 GUI 绘图；
- 执行 example2 的核心优化步骤；
- 输出 `plan_evaluation.json`。

重要限制：

- 当前版本为了先稳定跑通 example2，仍使用 TG119 示例自带的 `cst` 优化目标。
- LLM 生成的 `optimization_settings.json` 会被读取并记录，但尚未真正转换为 matRad objective class 写入 `cst{row,6}`。
- 下一步应实现 LLM objective 到 matRad objective class 的真实映射。

---

## 5. 主要 Python 文件用途

### 5.1 根目录主程序

#### `run_autoplan_real.py`

真实科研实验入口。

用途：

- 用户修改顶部 `USER CONFIGURATION AREA`；
- 设置真实路径：
  - `MATLAB_EXE`
  - `MATRAD_ROOT`
  - `MATLAB_SCRIPT_DIR`
  - `MATLAB_CASE_DIR`
- 调用 `run_real_autoplan_loop()`；
- 启动真实 ChatGPT 和真实 MATLAB/matRad。

当前真实路径示例：

```python
MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
MATLAB_SCRIPT_DIR = Path("matlab")
MATLAB_CASE_DIR = Path("matlab_case")
```

注意：

- 该文件不包含 mock/test 变量。
- 运行前需要设置 `OPENAI_API_KEY`。

---

## 6. `autoplan_core/` 核心模块说明

### `autoplan_core/read_json_files.py`

基础 IO 工具。

主要函数：

- `read_json(path)`：读取 UTF-8 JSON。
- `save_json(obj, path)`：保存 UTF-8 JSON，`ensure_ascii=False`。
- `save_text(text, path)`：保存文本。
- `ensure_folder(path)`：创建目录。
- `load_llm_input_folder(input_dir)`：读取标准 `LLM_Input/` 文件夹。

读取的标准输入包括：

```text
prescription.json
ct_info.json
objective_library.json
current_objectives.json
ct_slice.png
```

### `autoplan_core/build_llm_prompt.py`

构建中文 LLM prompt。

主要函数：

- `build_first_prompt(llm_inputs)`：第 1 轮计划 prompt。
- `build_feedback_prompt(llm_inputs, previous_optimization, matrad_feedback, iteration_history)`：反馈轮 prompt。

prompt 中强调：

- LLM 是计划指导者；
- matRad 负责优化和评价；
- LLM 只负责选择优化函数、剂量目标和权重；
- 先保证靶区覆盖，再保护 OAR；
- 串联器官重点控制最大剂量；
- 并联器官重点控制平均剂量或 Vx；
- 不允许降低处方剂量；
- 只输出 JSON，不输出 Markdown。

### `autoplan_core/call_chatgpt.py`

LLM 调用模块。

主要函数：

- `call_real_chatgpt(prompt, image_path, model, output_raw_path)`：真实 OpenAI API 调用。
- `call_mock_chatgpt(llm_inputs, iteration)`：测试用 mock LLM 输出。

真实调用特点：

- 从环境变量 `OPENAI_API_KEY` 读取 key；
- 支持文本 prompt；
- 支持单张 CT slice 图像；
- 如果图像调用失败，可降级为文本；
- 保存原始 LLM 响应。

mock 调用特点：

- 不访问 OpenAI；
- 返回合法 `optimization_settings`；
- 用于 pytest 和测试主程序。

### `autoplan_core/check_llm_output.py`

校验 LLM 输出。

主要函数：

- `check_optimization_settings(settings, llm_inputs)`

校验内容：

- `structure` 必须来自处方或 CT 信息；
- `objective_type` 必须来自 `objective_library`；
- `weight` 必须在允许范围内；
- `target_dose` 不能低于处方剂量；
- `safety_checks` 必须全为 true；
- 输出非法时抛出 `ValueError`。

### `autoplan_core/call_matrad.py`

Python 调用 MATLAB/matRad 的核心封装。

主要函数：

- `call_real_matrad(...)`：真实启动 MATLAB。
- `call_mock_matrad(...)`：mock matRad，用于测试。

`call_real_matrad()` 会：

1. 检查 MATLAB_EXE、MATRAD_ROOT、MATLAB_SCRIPT_DIR、MATLAB_CASE_DIR、optimization_json 是否存在；
2. 构建 MATLAB batch 命令；
3. 使用 `subprocess.run()` 启动 MATLAB；
4. 保存：
   - `matlab_stdout.txt`
   - `matlab_stderr.txt`
5. 检查是否生成：
   - `plan_evaluation.json`
6. 成功后返回 `plan_evaluation.json` 路径。

它实际构建的 MATLAB 命令逻辑是：

```matlab
addpath(genpath(matlab_script_dir));
addpath(genpath(matrad_root));
run_matrad_optimization_from_json(matlab_case_dir, optimization_json, output_dir);
```

### `autoplan_core/read_matrad_output.py`

读取并校验 matRad 输出。

主要函数：

- `read_plan_evaluation(path)`
- `check_plan_evaluation(evaluation)`

要求 `plan_evaluation.json` 至少包含：

```text
pass
plan_score
dvh_metrics
constraint_violations
feedback_for_llm
```

### `autoplan_core/evaluate_plan.py`

Python 侧计划评价工具。

主要函数：

- `build_constraint_violations(dvh_metrics, prescription)`
- `compute_plan_score(evaluation)`
- `build_feedback_for_llm(evaluation)`

用于：

- 根据 DVH 与 prescription 判断欠量/超量；
- 计算简单计划评分；
- 生成给 LLM 的反馈摘要。

当前 MATLAB 也会输出评价 JSON，但 Python 侧仍保留这个模块，用于 mock 测试或未来 Python 侧二次评价。

### `autoplan_core/save_iteration_record.py`

迭代记录保存工具。

主要函数：

- `create_iteration_folder(base_dir, iteration)`
- `save_iteration_summary(...)`
- `save_final_summary(...)`

用于生成：

```text
iteration_001/
iteration_002/
final_summary.json
```

### `autoplan_core/run_autoplan_loop.py`

闭环主控逻辑。

主要函数：

- `run_real_autoplan_loop(...)`：真实 ChatGPT + 真实 MATLAB/matRad 闭环。
- `run_test_autoplan_loop(...)`：mock LLM + mock matRad 测试闭环。
- `run_llm_only_test(...)`：只测试 LLM 生成 optimization JSON。
- `run_matrad_only_test(...)`：只测试 mock matRad。

这是 Python 主流程的核心。

---

## 7. `test/` 下普通脚本用途

这些文件是“新手可直接运行的脚本”，其中 MATLAB 诊断脚本不是 pytest 测试。

### `test/run_autoplan_test.py`

完整 mock 闭环。

运行：

```powershell
E:\anaconda\python.exe -u test/run_autoplan_test.py
```

特点：

- 不调用真实 OpenAI；
- 不调用真实 MATLAB；
- 使用 mock LLM 和 mock matRad；
- 输出到 `test/LLM_Output/` 和 `test/matRad_Output/`。

### `test/run_llm_only_test.py`

只测试：

```text
LLM_Input -> prompt -> mock LLM -> optimization_settings.json
```

运行：

```powershell
E:\anaconda\python.exe -u test/run_llm_only_test.py
```

### `test/run_matrad_only_test.py`

只测试：

```text
optimization_settings.json -> mock matRad -> plan_evaluation.json
```

运行：

```powershell
E:\anaconda\python.exe -u test/run_matrad_only_test.py
```

### `test/test_matlab_startup.py`

本地诊断脚本，不属于 pytest。

用途：

- 启动 MATLAB；
- 执行 `disp('MATLAB startup test passed')`；
- 打印 return code、stdout、stderr。

运行：

```powershell
E:\anaconda\python.exe -u test/test_matlab_startup.py
```

### `test/test_matrad_path.py`

本地诊断脚本，不属于 pytest。

用途：

- 启动 MATLAB；
- `addpath(genpath(MATRAD_ROOT))`；
- 执行 `which('matRad_rc')`；
- 确认 MATLAB 可以找到 matRad。

运行：

```powershell
E:\anaconda\python.exe -u test/test_matrad_path.py
```

### `test/test_python_call_matlab_smoke.py`

本地诊断脚本，不属于 pytest。

用途：

```text
Python -> MATLAB subprocess -> AutoPlan-V1/matlab/run_matrad_smoke_test_from_json.m -> plan_evaluation.json
```

不运行真实 matRad 优化，只验证 Python 调 MATLAB 项目脚本并写 JSON 的链路。

运行：

```powershell
E:\anaconda\python.exe -u test/test_python_call_matlab_smoke.py
```

### `test/run_matrad_example2_real.py`

本地真实 matRad example2 诊断脚本，不属于 pytest。

用途：

- 不调用 OpenAI；
- 直接通过 Python 启动 MATLAB；
- 运行 batch-safe 版本的 `matRad_example2_photons.m` 核心优化流程；
- 输出真实 example2 优化后的 `plan_evaluation.json`。

运行：

```powershell
E:\anaconda\python.exe -u test/run_matrad_example2_real.py
```

输出：

```text
test/matRad_Output/example2_real/plan_evaluation.json
test/matRad_Output/example2_real/matlab_stdout.txt
test/matRad_Output/example2_real/matlab_stderr.txt
```

### `test/check_project_structure.py`

检查关键文件和目录是否存在。

运行：

```powershell
E:\anaconda\python.exe test/check_project_structure.py
```

成功输出：

```text
Project structure check passed.
```

---

## 8. `test/pytest_tests/` 单元测试用途

这些才是 pytest 必跑测试。

运行：

```powershell
E:\anaconda\python.exe -m pytest test/pytest_tests -v
```

测试文件：

### `test_autoplan_loop_mock.py`

测试 mock 闭环是否能跑通。

覆盖：

- mock matRad 输出合法评价；
- `run_test_autoplan_loop()` 生成每轮输出；
- import 主程序不会自动运行。

### `test_build_llm_prompt.py`

测试 prompt 是否包含关键内容。

覆盖：

- “计划指导者”；
- “matRad 负责”；
- “只输出 JSON”；
- prescription、ct_info、objective_library；
- feedback prompt 中包含 constraint violations 和 feedback。

### `test_check_llm_output.py`

测试 LLM 输出校验。

覆盖：

- mock ChatGPT 输出合法；
- 非法 structure 报错；
- 非法 objective_type 报错；
- weight 越界报错；
- target dose 低于处方报错。

### `test_evaluate_plan.py`

测试 Python 侧计划评价。

覆盖：

- PTV 欠量；
- OAR 超量；
- plan_score；
- feedback_for_llm。

### `test_read_json_files.py`

测试 JSON/text 读写和 `LLM_Input/` 加载。

---

## 9. MATLAB 文件用途

### `matlab/run_matrad_optimization_from_json.m`

真实 Python 调 MATLAB 的主入口。

由 Python 的 `call_real_matrad()` 调用。

当前功能：

- 读取 optimization JSON；
- 加载 matRad example2 photons 所需的 `TG119.mat`；
- 构建 photon plan；
- 运行 matRad 核心优化；
- 调用 `evaluate_matrad_plan_to_json()` 输出 JSON。

### `matlab/evaluate_matrad_plan_to_json.m`

把 matRad 优化后的 `resultGUI` 转换为 `plan_evaluation.json`。

当前输出：

- `pass`
- `plan_score`
- `dvh_metrics`
- `constraint_violations`
- `feedback_for_llm`
- metadata

当前评价是基础统计输出，尚未实现完整临床约束判定。

### `matlab/run_matrad_smoke_test_from_json.m`

MATLAB smoke test。

用途：

- 不跑真实 matRad；
- 只验证 MATLAB 能读取 JSON、运行项目 `.m` 文件、写出 `plan_evaluation.json`。

由 `test/test_python_call_matlab_smoke.py` 调用。

### `matlab/import_llm_optimization_json_to_cst.m`

LLM objective 到 matRad `cst{row,6}` 的导入框架。

当前状态：

- 能按 structure 名称找 cst 行；
- 能构造 placeholder objective struct；
- 尚未完全转换为 matRad 3.2.2 的真实 objective class 对象。

后续重点：

- 将 `MinDVH`、`MaxDVH`、`SquaredDeviation`、`MeanDose`、`MaxDose` 映射为 matRad objective/constraint class。

---

## 10. 常用运行命令

### 检查 Python/mock 测试

```powershell
E:\anaconda\python.exe test/check_project_structure.py
E:\anaconda\python.exe -m pytest test/pytest_tests -v
E:\anaconda\python.exe -u test/run_autoplan_test.py
```

### 检查 MATLAB 和 matRad 环境

```powershell
E:\anaconda\python.exe -u test/test_matlab_startup.py
E:\anaconda\python.exe -u test/test_matrad_path.py
E:\anaconda\python.exe -u test/test_python_call_matlab_smoke.py
```

### 单独跑 matRad example2 真实优化

```powershell
E:\anaconda\python.exe -u test/run_matrad_example2_real.py
```

### 真实完整闭环

```powershell
E:\anaconda\python.exe -u run_autoplan_real.py
```

真实完整闭环需要：

- 设置 `OPENAI_API_KEY`；
- MATLAB 可启动；
- matRad 路径正确；
- `matlab_case/` 存在；
- 当前真实 matRad 优化仍基于 example2/TG119。

---

## 11. PyCharm 运行注意事项

`test/test_matlab_startup.py`、`test/test_matrad_path.py`、`test/test_python_call_matlab_smoke.py` 是普通 Python 诊断脚本，不是 pytest 单元测试。

如果 PyCharm 显示：

```text
collected 0 items
no tests ran
空套件
```

说明 PyCharm 把脚本当成 pytest 文件运行了。

正确方式：

- 在 PyCharm Terminal 中运行：

```powershell
E:\anaconda\envs\llm_matrad_autoplan\python.exe -u test/test_matlab_startup.py
```

或在 PyCharm 运行配置里选择：

```text
Python
```

不要选择：

```text
Python tests / pytest
```

---

## 12. 当前已知限制和下一步开发重点

### 已完成

- 新手友好项目结构；
- Python/mock 闭环；
- LLM prompt 构建；
- LLM 输出校验；
- mock matRad；
- Python 启动 MATLAB；
- MATLAB 加载 matRad；
- Python 调项目 MATLAB 脚本并写 JSON；
- batch-safe matRad example2 photons 优化；
- 基础 `plan_evaluation.json` 导出。

### 尚未完成

1. LLM objective 还没有真正写入 example2 的 `cst{row,6}`。
2. `import_llm_optimization_json_to_cst.m` 仍需要映射到 matRad 3.2.2 的真实 objective class。
3. `evaluate_matrad_plan_to_json.m` 当前只输出基础剂量统计，还没有完整按处方约束计算 pass/fail。
4. 真实完整闭环依赖 OpenAI API，尚未用真实病例和真实 LLM 输出进行端到端验证。
5. 当前真实 matRad 示例使用 TG119/example2，不是患者数据。

### 推荐下一步

优先做：

```text
LLM optimization_settings.json
-> MATLAB import_llm_optimization_json_to_cst.m
-> 写入 cst{row,6}
-> matRad_fluenceOptimization
-> evaluate_matrad_plan_to_json
```

也就是让 LLM 真正改变 matRad 优化目标。

---

## 13. 给 ChatGPT 后续协作的建议提问方式

可以这样问：

```text
请基于 ProjectMessage_ToGpt.md 中描述的 AutoPlan-V1 项目，继续实现：
1. 将 optimization_settings.json 中的 objectives 转换为 matRad 3.2.2 objective class；
2. 写入 TG119/example2 的 cst{row,6}；
3. 重新运行 matRad_fluenceOptimization；
4. 在 plan_evaluation.json 中输出真实 DVH 指标和 pass/fail。
请保持 pytest mock 测试不依赖真实 MATLAB。
```

---

## 14. 重要安全声明

本项目仅用于科研实验和自动计划方法探索。

任何 LLM 生成的优化参数、matRad 输出的计划结果、Python 计算的评分或反馈，都不能作为临床直接决策依据。

真实治疗计划必须由具备资质的医学物理师和临床医生在合规流程下审查。
