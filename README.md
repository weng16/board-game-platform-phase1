# 棋类游戏平台（大作业第一阶段）

本项目是一个 Python 控制台棋类游戏平台，支持**五子棋**和**围棋**的双人对弈。项目按“后端游戏逻辑”和“前端控制台界面”分层；客户端通过统一的 `GamePlatform` 门面使用不同游戏对象。

## 已实现功能

- 选择五子棋或围棋，棋盘大小可选 8～19。
- 黑白双方轮流落子，棋盘清晰显示坐标与黑白棋子。
- 五子棋：五子连珠胜利，棋盘占满为平局。
- 围棋：实现棋串气、提子、自杀禁入；支持虚着；双方连续虚着后按棋子数判定胜负。
- 支持悔棋（每局最多 3 次）、认负、重新开始、存档、读档。
- 对错误命令、无效棋盘、越界/重复落子、非法虚着、读写存档失败等情况给出明确反馈。
- 支持 `hints on` / `hints off` 控制是否持续显示棋盘与状态信息。

## 目录结构

```text
board-game-platform/
├─ src/
│  ├─ game_core.py       # 游戏后端：抽象游戏、五子棋、围棋、工厂、存读档
│  ├─ console_ui.py      # 控制台界面组件及建造者
│  ├─ client.py          # 命令解析客户端
│  └─ main.py            # 程序入口与固定演示
├─ uml/
│  ├─ class_diagram.puml # UML 类图 PlantUML 源码
│  └─ sequence_diagram.puml # UML 时序图 PlantUML 源码
├─ tests.py              # 自动化测试
├─ demo_commands.txt     # 录制演示视频时可输入的命令
├─ DEMO_VIDEO_SCRIPT.md  # 5 分钟以内演示视频讲稿
├─ GIT_SUBMISSION_GUIDE.md # GitHub 提交说明
├─ .gitignore
└─ README.md
```

## 运行环境

- Windows 10/11
- Python 3.10 或更高版本（仅使用标准库，无需安装第三方包）

## 运行方法（Windows）

在项目根目录打开 PowerShell 或 CMD，执行：

```bat
py -3 src\main.py
```

若 `py` 命令不可用，也可使用 Python 的完整路径，例如：

```bat
C:\Python311\python.exe src\main.py
```

程序启动后先输入 `help` 查看命令。退出请输入 `quit`。

### 运行固定演示

```bat
py -3 src\main.py --demo
```

固定演示会依次展示：五子棋落子、保存、悔棋、读档、认负，以及围棋提子和双方虚着结束。

### 运行自动化测试

```bat
py -3 tests.py
```

预期末行输出：`全部自动化测试通过。`

## 常用命令

| 命令 | 示例 | 说明 |
| --- | --- | --- |
| 开始游戏 | `start gomoku 8` | 开始 8×8 五子棋 |
| 开始围棋 | `start go 9` | 开始 9×9 围棋 |
| 落子 | `place 3 5` | 在第 3 行第 5 列落子 |
| 围棋虚着 | `pass` | 仅围棋可用 |
| 悔棋 | `undo` | 每局最多 3 次 |
| 认负 | `resign` | 当前方立即认负 |
| 保存 | `save my_game.json` | 保存当前对局 |
| 读取 | `load my_game.json` | 读取并覆盖当前对局 |
| 帮助 | `help` | 显示命令说明 |

## 设计模式与面向对象说明

- **工厂模式**：`GameFactory` 依据游戏类型创建 `GomokuGame` 或 `GoGame`，客户端无须依赖具体类。
- **模板方法模式**：`BaseGame.place()` 固定了“校验 → 记录备忘录 → 按规则落子 → 判断状态”的流程；子类只实现各自的规则。
- **建造者模式**：`ConsoleUIBuilder` 将控制台标题、棋盘、状态等组件逐步组装为 `ConsoleUI`，便于未来替换图形界面。
- **备忘录模式**：`GameMemento` 保存棋盘、当前方、虚着次数等状态，为悔棋功能提供支持。
- **门面模式**：`GamePlatform` 对客户端封装开始游戏、保存和读取操作。

## 需要自行完成的提交动作

根据作业要求，需要将本项目发布到自己的 GitHub/THU GitLab，并将 5 分钟以内演示视频上传到清华云盘；操作步骤见 [GIT_SUBMISSION_GUIDE.md](GIT_SUBMISSION_GUIDE.md) 与 [DEMO_VIDEO_SCRIPT.md](DEMO_VIDEO_SCRIPT.md)。发布后将实际链接填入实验报告的“提交链接”位置。
