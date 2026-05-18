# 新手快速开始

## 1. 安装依赖

```powershell
python -m pip install -r requirements.txt
```

## 2. 检查项目结构

```powershell
python test/check_project_structure.py
```

看到下面输出表示关键文件齐全：

```text
Project structure check passed.
```

## 3. 先跑不依赖 MATLAB/OpenAI 的 mock 测试

只测试 LLM 输入到优化参数：

```powershell
python test/run_llm_only_test.py
```

只测试 optimization JSON 到 mock matRad 评价：

```powershell
python test/run_matrad_only_test.py
```

测试完整 mock 闭环：

```powershell
python test/run_autoplan_test.py
```

pytest：

```powershell
pytest test/pytest_tests -v
```

这些测试默认不需要 OpenAI API key，也不需要 MATLAB/matRad。

## 4. 检查本地 MATLAB / matRad 链路

建议使用 Anaconda Python 的完整路径，避免 WindowsApps 假 Python：

```powershell
where.exe python
```

如果需要，使用：

```powershell
E:\anaconda\python.exe -u test/test_matlab_startup.py
E:\anaconda\python.exe -u test/test_matrad_path.py
E:\anaconda\python.exe -u test/test_python_call_matlab_smoke.py
```

这三个是本地诊断脚本，不属于 pytest 必须通过项。

## 5. 打开 MATLAB GUI 跑 matRad example2

如果想直观看到 MATLAB Desktop 和 matRad example2 photons：

```powershell
E:\anaconda\python.exe -u test/run_matrad_example2_gui.py
```

该脚本会加载 matRad 路径并运行：

```matlab
run('examples/matRad_example2_photons.m');
```

## 6. 打开 AutoPlan 监控 GUI

先开一个 PowerShell：

```powershell
E:\anaconda\python.exe -u run_autoplan_monitor_gui.py
```

再开另一个 PowerShell 运行真实主程序：

```powershell
E:\anaconda\python.exe -u run_autoplan_real.py
```

监控 GUI 会显示当前迭代、当前阶段、正在等待的文件、错误信息和最近事件。

## 7. 真实运行

真实运行前，打开 `run_autoplan_real.py`，修改顶部 `USER CONFIGURATION AREA`。

确认路径：

```python
MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
MATLAB_START_MODE = "gui_keep_open"
```

设置 API key：

```powershell
$env:OPENAI_API_KEY = "your_api_key_here"
```

运行：

```powershell
E:\anaconda\python.exe -u run_autoplan_real.py
```

推荐新手先用 `gui_keep_open`，稳定后再改为 `batch`。
