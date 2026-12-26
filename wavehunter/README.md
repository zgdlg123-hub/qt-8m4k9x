# wavehunter-screener

基于 `libgojni.so`（wavehunter）提取的 64 项默认参数与 4 套预设构建的独立 Python 选股项目骨架。

## 目录结构
- `config/default_params.json`：全部 64 项默认参数（逐字节对齐）
- `config/presets.json`：4 套预设方案（`standard` / `oscillation` / `weak_strict` / `extreme_defense`）
- `screener/db.py`：数据库读取适配层（按你现有数据库的表名/字段名修改 SQL 即可）
- `screener/indicators.py`：MA、MACD、周线重采样
- `screener/strategies.py`：强趋势、稳健趋势、妖股探测、周线 RS 强度、7 档大盘评级
- `main.py`：命令行运行入口

## 快速使用
```bash
pip install pandas
python main.py --db /path/to/your_stock.db --preset standard
```

## 推送到 GitHub
把这个目录初始化为 Git 仓库或直接上传到你的 GitHub 仓库即可独立管理，后续如需每天定时运行，可加一个 GitHub Actions workflow。
