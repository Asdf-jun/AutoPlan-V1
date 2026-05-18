# AutoPlan-V1 帮助文档

当前项目采用新手友好的科研代码结构，不再以 CLI 作为主要入口。

## 最常用命令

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

只测试 matRad：

```powershell
python test/run_matrad_only_test.py
```

运行 pytest：

```powershell
pytest test/pytest_tests -v
```

检查项目结构：

```powershell
python test/check_project_structure.py
```

## 主要目录

- `run_autoplan_real.py`：真实运行主程序。
- `autoplan_core/`：核心函数。
- `LLM_Input/`：真实运行给 LLM 的输入。
- `LLM_Output/`：真实运行中 LLM 的输出，也是 matRad 输入。
- `matRad_Output/`：真实运行中 matRad 的输出，也是下一轮 LLM 反馈输入。
- `test/`：测试主程序、测试数据和 pytest。
- `matlab/`：matRad MATLAB 接口。

本项目仅用于科研实验，不用于临床直接决策。

