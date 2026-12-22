# 第二阶段静音录屏（5 分钟以内，含两个加分项）

录制前在 PyCharm 准备两个终端 A、B，均位于项目根目录。使用真实运行画面，演示账号与密码是专用样例。

## 0:00–1:40 账号、黑白棋和录像（终端 A）

启动 `py -3 src\main.py`，依次执行：

```text
register record_black demo123
register record_white demo456
login black record_black demo123
login white record_white demo456
start othello 8
place 1 1
place 3 4
place 3 3
save saves/recording.json
replay saves/recording.json
next
next
prev
exit
resign
stats record_white
recordings record_white
logout black
logout white
```

看清非法落子提示和翻转 1 枚棋子，回放帧号 0/2、1/2、2/2，最后白方获得胜场。

## 1:40–2:35 人机、AI 对 AI 和三级 AI

```text
start othello 8 human ai2
place 3 4
start othello 8 ai1 ai2
auto 2
start othello 8 ai3 ai2
auto
quit
```

第一局自动显示二级 AI 的回应，第二局展示两个级别都能自动落子，第三局展示三级 MCTS 与二级完整对战。

## 2:35–3:40 局域网对战

终端 A 运行 `py -3 -m src.network host --side black`。
终端 B 运行 `py -3 -m src.network join --side white`。
回到 A 输入 `place 3 4`，切到 B 看对应棋盘，再在 B 输入 `place 3 3`。两边会同步翻子和当前行棋方。B 输入 `undo`，A 检查棋盘恢复。两端分别输入 `quit`。

## 3:40–4:50 自动测试

在终端运行：

```powershell
py -3 tests_phase2.py
py -3 tests_bonus.py
```

第二条约半分钟，展示三级 AI 的六场实测结果和 TCP 双端同步通过，最后停止录制。若时间紧，录制前可以在另一个终端跑完测试，再在最后展示实际已运行的输出。视频上传后将分享链接填入完整设计报告。
