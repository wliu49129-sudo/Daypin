# 山间待办 · Daypin 1.3.3

面向 Linux 和 Windows 的中英双语桌面待办挂件。按回车快速添加待办，设置提醒，勾选完成后可以在日历里回顾每天做过的事。本地清单无需注册。可选的微信接收功能需本人扫码绑定。

## 界面语言 / Language

右上角 **⋯ → 语言 / Language → English** 可切换到英文，选择 **Language → 简体中文** 切回中文。切换立即生效，重启后仍保留。英文系统首次使用默认显示英文，已有清单保留中文，直到手动选择其他语言。待办内容和历史记录不会被翻译。

## Quick start

Daypin is a local-first desktop task list for Linux and Windows. Use **⋯ → 语言 / Language → English** to switch to English. Your language choice is saved locally.

- **Windows 10/11 x64** — Extract the entire ZIP and run Daypin.exe. Keep the runtime folder beside it.
- **Ubuntu / Debian** — Install the .deb package and search for Daypin. On other Linux desktops, install Python 3 and PyQt5, then run `python3 Daypin-Linux`.
- **Tasks** — Type a task and press Enter. Use the calendar icon for a reminder, the star for priority, and the circle to mark a task complete. Double-click the task to edit it.
- **History** — At local midnight, Daypin archives past completions. Unfinished tasks stay on the list with a Carried over badge and keep their original reminders. Daypin catches up on wake or launch. Click Review or press Ctrl+H to view completions by date. Deleting a task removes its history entry.
- **Backup** — Use ⋯ → Open data folder. Quit Daypin before copying tasks.json. There is no cloud sync.

[GPL-3.0](LICENSE)

<p>
  <img src="checklist.png" alt="浅色待办清单示例" width="320">
  <img src="completion-calendar.png" alt="深色完成日历示例" width="320">
</p>

以上为示例数据，首次启动时清单为空。

## 使用

- Ubuntu / Debian 可直接打开 Daypin-Linux.deb 安装，然后在应用菜单搜索“山间待办”。也可以在文件所在目录运行 `sudo apt install ./Daypin-Linux.deb`。
- Linux 已有 Python 3.8+ 和 PyQt5 时，在文件所在目录运行 `./Daypin-Linux`。如果复制后丢失执行权限，可运行 `/usr/bin/python3 Daypin-Linux`。桌面环境对置顶、透明度、托盘和窗口定位的支持会有差异，尤其是 Wayland。
- Windows 10/11 x64 请先完整解压压缩包，再双击 Daypin.exe。请保留同目录的 runtime 文件夹。程序没有数字签名。
- 输入文字后按 Enter 或点加号添加。点左侧圆圈完成或恢复，点星标置前。同一优先级下，有提醒的事项按提醒时间升序排列，其他事项按新建时间倒序排列。
- 输入框右侧日历可新建带提醒的事项。双击已有文字或点该行的“⋯”可以编辑、修改提醒或删除。删除后可点击底部撤销，也可用 Ctrl+Shift+Z 撤销最近一次删除。退出后无法撤销。
- 到期提醒依赖挂件运行及系统通知设置。无可用托盘时会弹窗。退出期间错过的提醒会在下次启动时补发。关闭窗口会退出，临时隐藏可用菜单的“最小化”。
- 拖动顶部山景移动挂件，拖动右下角缩放。点顶部箭头折叠或展开。图钉切换置顶。右上角“⋯”可调整透明度、深色模式、登录自启和归档已完成事项。默认置顶，自启默认关闭。
- Ctrl+N 回到输入框，Ctrl+P 切换置顶，Ctrl+Q 退出。重新启动已运行的挂件可找回窗口。
- 移动或删除程序之前，若开启了登录自启，请先关闭该选项。移动后可在新位置重新开启。

## 每日金句（中文界面）

清单底部每天展示一条《人民日报》摘录，包括报上刊载的名言、文章标题和采访原话。点击「换一句」立即切换，重启后保留选择。按电脑本地日期每天前进一条，跨午夜或重新打开均会更新。内置 32 条，按顺序循环，离线可用。摘录有节选，末尾标点统一为句号。

点击「人民日报」和刊登日期，可在浏览器打开对应文章。悬停显示标题。通过「⋯ → 显示每日金句」可关闭或重新启用。英文界面、完成日历和折叠状态不显示金句。

## 总结与完成日历

- 点击顶部“总结”或按 Ctrl+H。默认列出本月完成的事项，按完成时间从新到旧排列。用月份两侧的箭头翻月。圆点表示当天有完成记录，点击日期查看当天的事项和时间。“整月”恢复整月列表，“今天”回到今天。按 Esc 或点“返回待办”退出总结。
- 完成时间取勾选时的本地时间。取消勾选会撤回该条记录，再次勾选按新的时间计入。修改已完成事项的文字也会更新总结。
- 每天 24:00（次日 00:00）按电脑本地时间自动归档此前的完成项。未完成事项、星标和提醒保留。休眠或关机错过零点时，唤醒或启动后自动补归档。点“总结”按完成日期查看记录，旧版缺少完成时间的记录保留在“日期未知”。
- 未完成事项自动顺延，清单顶部显示顺延数量，相关事项旁标记「已顺延」。原有提醒时间照常，旧版待办从更新后首次打开的当天开始记录顺延。
- 在“⋯”中选择“归档已完成（保留总结）”，也可提前归档。单独删除事项会同时从总结移除。按 Ctrl+Shift+Z 可撤销最近一次手动操作，往日完成项只恢复到总结。
- 旧版只记录完成状态。升级时仍在清单中的已完成事项显示在“日期未知”中，不计入任何月份。旧版已删除的数据无法恢复。请退出旧版后再启动新版，之后不要用旧版写入同一份清单。

## 微信添加 / WeChat capture

1. 选择 **⋯ → 微信 · 绑定**（英文版 **WeChat · Connect**），点击“获取二维码”。需要微信支持 ClawBot，请用自己的微信扫码并在手机上确认。若提示配对码，只在挂件内输入手机显示的数字。不要分享二维码、配对码或凭据。
2. 给新绑定的 **ClawBot 私聊会话** 发一条文字，Daypin 会添加一项待办。别在其他机器人或另一台电脑上共用同一绑定。它不读取普通好友对话和群聊，不发送回复，不执行远程命令，也不上传已有清单。
3. 保持电脑联网、挂件运行，可折叠或最小化。断网会重试，长时间离线不保证补收。请在清单或绑定窗口核对。每条最多 500 个字符，忽略超长消息及非文字内容。
4. 选择“本机解绑”可停止接收并移除本机凭据。若需撤销微信端授权，请在手机微信内管理。开启“保存登录凭据”后，凭据单独存入数据目录的 private/wechat.session，Linux 使用仅本人可读写的文件，Windows 使用当前用户的 DPAPI。**备份只复制 tasks.json，不要分享 private 目录。**

| 发给 ClawBot 的文字 | 添加结果 |
| --- | --- |
| 下班买牛奶 | 普通待办 |
| ! 报销车票 | 星标待办 |
| 明天 09:00 开会 | 以发送时间为基准，电脑本地时间次日 09:00 提醒 |
| ! 2027-01-15 14:30 提交报告 | 星标并设置指定时间的提醒 |

Open **⋯ → WeChat · Connect → Get QR code**. Scan with your own WeChat account and confirm on your phone. Send one text per task in the dedicated ClawBot chat. Try `Tomorrow 09:00 Team meeting` or `! Buy milk`. Keep Daypin running and online. No outgoing replies or cloud sync. Disconnect locally in the same menu. Never share the QR code or your private session file.

采用腾讯公开的 [iLink 协议](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md)，仅接收本人发给该机器人的消息。二维码在本机由 Segno 1.6.6 生成，见 [Segno 许可](segno/LICENSE)。

## 数据和备份

在“⋯”菜单选择“打开数据文件夹”。退出应用后复制 tasks.json 即可备份。要在另一台电脑恢复，请先退出两边的应用，备份目标清单，再将文件放入目标数据目录。替换文件会覆盖原清单，不会合并。没有云同步。

- Linux 默认位于 ~/.local/share/daypin/tasks.json，遵循 XDG_DATA_HOME。
- Windows 默认位于 %LOCALAPPDATA%\Daypin\tasks.json。

## 源码

需要 Python 3.8 或更高版本和 PyQt5 5.15。推荐在虚拟环境中运行。

```bash
python3 -m pip install -r requirements.txt
python3 daypin.py
```

在 Windows 上可将 `python3` 换为 `py`。运行 `python3 test_daypin.py` 会在临时数据目录执行测试。运行 `bash build-linux.sh` 构建 Linux 版。

Windows 包含 Python 3.12.10 embeddable x64、PyQt5 5.15.11、PyQt5-Qt5 5.15.2 和 PyQt5-sip 12.17.0。构建脚本 build-win.sh 在 x86_64 Linux 上使用 GCC 与 MinGW-w64 的 binutils 及导入库。B 环境变量指向构建目录，内含官方嵌入版 py.zip 与 win/ 下的三个对应 Windows x64 wheel 文件。构建前将 MinGW 工具加入 PATH，确保可用 zip，并先创建 dist/。
应用源码按 GPL-3.0 提供，见 LICENSE。依赖的许可文件随 Windows 运行库附带。
交互参考 https://github.com/michellemayes/flodo 和 https://github.com/GovinduSasanka/task-nest 。未复制其代码或素材。
