"""PyInstaller / 直接运行的统一入口。

源码运行：
    PYTHONPATH=src python3 run.py        # Linux
    set PYTHONPATH=src && python run.py  # Windows

打包时作为 PyInstaller 入口，包 nuc_executor 从 src/ 收集。
"""

from nuc_executor.executor import main

if __name__ == "__main__":
    raise SystemExit(main())
