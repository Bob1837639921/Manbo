<div align="center">
  <img src="community/assets/icon.svg" width="80" height="80" alt="Manbo 跑猫">
  <h1>Manbo</h1>
  <p><strong>不离开正在读的那一行。</strong></p>
  <p>Windows 划词翻译 · 胶囊浮窗 · 本地截图提字</p>
  <p><a href="#运行社区版">运行开源社区版</a>　·　<a href="https://manbo.novasolo.cloud/">免费下载标准版</a>　·　<a href="README_EN.md">English</a>　·　<a href="https://github.com/Bob1837639921/Manbo/issues">反馈问题</a></p>
</div>

![社区版实机界面演示。小猫跑动时正在翻译，点击原文可展开对照](docs/images/capsule.gif)

读邮件时，碰到一句 *The meeting has been moved to Friday.* 选中它，连续按两次 **Ctrl + C**。小猫跑几步，译文就出现在鼠标旁边。点「原文」可以对照，按 Esc 回到阅读。

## 选一个适合你的版本

| | 社区版 Community | 标准版 Standard |
| --- | --- | --- |
| 获取 | [查看源码](community/) · [自己打包](#自己打包) | [官网直下](https://manbo.novasolo.cloud/) · [GitHub 安装版及绿色版](https://github.com/Bob1837639921/Manbo/releases/latest) |
| 划词、输入、胶囊浮窗 | 支持 | 支持 |
| 翻译方式 | 免密钥直连（Google / MyMemory），或自配百度、腾讯云、OpenAI 兼容 AI 官方密钥（15 种语言） | 多引擎智能快速翻译，支持自配百度 / 腾讯云 / 有道智云 / DeepL 官方密钥与 AI 服务 |
| 图片文字 | 本地提字，可编辑后翻译 | 提字、截图原位翻译、原图对照 |
| 桌面体验 | 跑猫加载、浅色与深色 | 另有详细模式、朗读、桌面宠物与毛线球互动 |
| 许可 | 免费开源 · [GPL-3.0-only](LICENSE) | 免费使用 · 闭源 |

**这里的源码对应社区版。** Releases 中的 `Manbo-Basic-Setup` 和 `Manbo-Basic-Portable` 是标准版。GitHub 自动生成的 Source code 是相应标签下的仓库快照，获取最新社区版请使用 [main 分支](https://github.com/Bob1837639921/Manbo/tree/main)。

## 一分钟上手

| 想做什么 | 默认操作 |
| --- | --- |
| 读网页或邮件 | 选中一段文字，在同一应用内连续两次按 Ctrl + C |
| 改几个词再翻译 | Alt + Q 打开输入框，Ctrl + Enter 翻译 |
| 提取图片里的文字 | Alt + X，在鼠标所在屏幕拖动框选。结果可先复制或修改 |
| 对照双语 | 点击「原文」展开，点「收起」折叠 |
| 关掉浮窗 | 按 Esc 或点 ×，可从系统托盘再次打开 |
| 退出程序 | 右键托盘图标，选择「退出社区版」 |

从胶囊或托盘打开「设置」，可切换翻译服务（国内网络可直接选用免密钥的 MyMemory，或填写自己的百度翻译、腾讯云机器翻译、DeepSeek / 本地 Ollama 等 OpenAI 兼容接口密钥），也可点击快捷键按钮直接按下新组合键。录错时按 Esc 取消，或恢复默认快捷键。若同时打开多个版本，建议只在一个版本中启用连续复制翻译，避免重复弹窗。

![社区版浅色与深色设置，可调整语言、外观、划词开关和快捷键](docs/images/settings.png)

## 运行社区版

使用 Windows 10/11 x64、Python 3.10 x64 和 Git。在 PowerShell 中执行以下命令，无需激活虚拟环境。

```powershell
git clone https://github.com/Bob1837639921/Manbo.git
cd Manbo\community
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### 自己打包

在同一个 `community` 目录中执行。自检会绘制窗口并在本机识别示例文字，不需要访问翻译服务。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe main.py --self-test
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.18.0
.\.venv\Scripts\python.exe build.py
```

运行 `dist\ManboCommunity\ManboCommunity.exe`。移动时保留整个文件夹，包括 `_internal`。

## 数据与网络

- **连续复制翻译默认开启。** 在同一个外部应用中，短时间内两次 Ctrl+C 复制相同文本会触发在线翻译。处理敏感内容前请在设置中关闭。
- 文字翻译仅将待译文本直接发送到你在「设置 → 翻译服务」中所选的服务商（默认 Google，可选免密钥 MyMemory，或自行配置官方密钥的百度翻译、腾讯云机器翻译、OpenAI 兼容 AI 服务），不经过任何第三方中转服务器。免密钥接口受网络可达性和公共频率限制影响（MyMemory 公共接口可能收录匿名提交的语料，敏感内容请自配官方密钥或仅使用本地提字）；无法连接时可保留原文重试。
- 所选服务配置不完整或不可用时，原文会保留在输入框中，不会自动切换到 Google 或其他服务。请在设置中补全配置或手动切换服务，再点击翻译。
- 自配的 API 密钥仅保存在本机社区版独立配置中。截图和 OCR 识别在本机离线完成，点击翻译时仅发送文字。社区版不写入翻译历史。
- 反馈时请遮挡私人信息，不要附上密钥、剪贴板内容或未经检查的日志。

## 参与开发

欢迎提交 [Issue](https://github.com/Bob1837639921/Manbo/issues) 或阅读[贡献指南](CONTRIBUTING.md)。如果 Manbo 帮你少切换了一次窗口，欢迎给项目点一颗 **Star**。

社区版使用 [PySide6](https://pyside.org/)、[RapidOCR](https://github.com/RapidAI/RapidOCR)、[ONNX Runtime](https://onnxruntime.ai/) 和 [Requests](https://requests.readthedocs.io/)。第三方组件、字体和模型遵循各自许可，详见[许可说明](docs/licenses.md)。
