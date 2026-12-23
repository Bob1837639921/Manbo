# Manbo Community 维护说明

先读 README.md 和 CONTRIBUTING.md，检查 git status，保留其他人的未提交改动。

- 仅维护 community/ 下可独立运行的 Windows 社区版，使用 Python 3.10、PySide6 和独立设置。界面与设置都只展示本版本实际提供的能力。
- 加载胶囊、展开动画和结果卡片共用 manbo/corners.py 的连续圆角路径和 CARD 半径。修改时检查 116 × 58 的加载状态、270 毫秒展开过程及最终边缘，避免切换时跳变。
- 保持截图提字本地处理。连续复制、在线翻译和数据去向须在 UI 与 README 中准确说明。不得记录用户原文、密钥或图片。
- 从 community 目录运行 python -m unittest discover -s tests 和 python main.py --self-test。打包变更需执行 python build.py 并运行生成的 ManboCommunity.exe --self-test。检查浅色、深色、缩放和快捷键冲突。
- 仓库中的标准版 Release 与此处源码是两个产品交付物。不要创建、覆盖或移动标准版标签和 Release。新文件路径需由维护者核对发布归档规则后再合并。
- 仅提交已审阅的源码、说明和演示素材，禁止上传虚拟环境、安装包、个人配置或未授权代码。保持 README.md 与 README_EN.md 的版本说明一致。
