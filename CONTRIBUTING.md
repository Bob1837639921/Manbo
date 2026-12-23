# 参与 Manbo Community

欢迎修复问题、改善翻译体验，或让这只小猫在不同屏幕上跑得更自然。

1. 从公开仓库 main 建立短期分支，按 [README](README.md) 准备独立的 Windows 环境。
2. 每个 PR 处理一个问题。说明如何复现、改了什么、怎样验证。界面改动请附浅色与深色效果，使用虚构示例。
3. 在 community 目录执行 `python -m unittest discover -s tests` 和 `python main.py --self-test`。网络测试使用模拟响应，不要上传真实用户文字。
4. 不提交构建输出、虚拟环境、日志、令牌、个人配置、未授权素材或模型权重。引入新依赖请说明用途和许可证。

提交贡献时，请确认有权按本仓库的 GPL-3.0-only 许可提供相关代码。贡献范围限社区版，不要求转让著作权。

## Reporting a bug

Include your Windows version, display scaling, reproduction steps and expected behavior. Use invented examples. Remove private text, credentials and personal paths before posting screenshots.
