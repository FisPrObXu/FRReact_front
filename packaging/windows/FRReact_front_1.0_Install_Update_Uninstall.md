# FRReact_front 1.0 Windows x64 安装、更新与卸载说明

## 安装

1. 下载 `FRReact_front-1.0-Windows-x64-Setup.exe`。
2. 双击运行。安装器为当前用户安装，不需要管理员权限，也不需要 Python、Conda、Git、CUDA Toolkit 或 Dragonfly。
3. 默认安装目录为 `%LOCALAPPDATA%\Programs\FRReact_front`；可以选择当前用户有写权限的其他安装目录。
4. 安装完成后可通过开始菜单快捷方式、可选桌面快捷方式，或安装目录下的 `FRReact_front.exe` 启动。
5. 首次安装和首次运行核心功能不需要联网。安装器不会执行 pip、创建 `.venv` 或修改系统/用户 PATH、PYTHONPATH。

安装器提供可选的 `FRReact Native Bridge` 部署选项；只有勾选且本机存在 Dragonfly 用户 profile 时才会复制桥接插件。Dragonfly 本身及许可不随安装包分发。

## 应用数据与用户成果

- 应用资源、程序和运行库位于安装目录，运行时按只读资源使用。
- 设置、最近项目、缓存、日志、临时文件和 Dragonfly 桥接交换目录位于：
  `%LOCALAPPDATA%\FRReact\FRReact_front`
- 用户项目、原始 CT、ROI、分割结果和正式结构包位于用户选择的项目目录（例如 `%USERPROFILE%\Documents\FRReact\projects` 或用户自行选择的目录）。
- 默认的交付/导出目录属于用户成果：打开项目时写入该项目目录下的 `handoff_exports`，未打开项目时为 `%USERPROFILE%\Documents\FRReact\handoff`；不会写入应用缓存或被卸载清理的目录。
- 应用不会清空 `%TEMP%`；进程内临时目录、Matplotlib、joblib、CuPy CUDA 缓存等重定向到上述应用专属目录。

## 覆盖更新

1. 退出正在运行的 FRReact_front（安装器会提示保存并关闭，不强制结束）。
2. 运行新的同产品 AppId 安装器，安装器沿用上次安装目录。
3. 更新保留 `%LOCALAPPDATA%\FRReact\FRReact_front` 中的个人设置、窗口布局、最近项目和用户项目目录。
4. 更新时安装器使用上一构建的 `install_manifest.json` 清理本应用已不再使用的旧文件；不会删除用户自行放入安装目录的未知文件。
5. 更新完成后，若正在使用 Dragonfly，请完全重启 Dragonfly 让桥接插件加载新的程序路径。

## 卸载

1. 在 Windows“已安装的应用”中选择 `FRReact_front 1.0` 卸载，或运行开始菜单中的卸载入口。
2. 默认清理本安装拥有的程序文件、开始菜单/桌面快捷方式、卸载注册项，以及应用专属配置、最近项目、缓存、日志和临时文件：
   `%LOCALAPPDATA%\FRReact\FRReact_front`
3. 如本安装部署了可选的 Dragonfly 桥接插件，卸载器只删除安装记录中拥有且哈希仍匹配的 `FRReactBridge` 文件；不会清空 Dragonfly、其他插件、许可、ROI 或工程。
4. 用户项目、原始 CT、ROI、分割结果和正式导出结构包保留在用户目录中。
5. 若某些应用文件因正被占用而未能清理，卸载结果会记录在系统临时目录的 `FRReact_front_uninstall_report.json` 中；请关闭相关程序后手工处理剩余项。

正式卸载后重新安装恢复默认设置；仍可手动打开保留的研究项目。

## 命令行诊断

安装后的窗口程序支持以下不影响正常使用的诊断参数：

- `FRReact_front.exe --version`：产品版本 1.0。
- `FRReact_front.exe --diagnostics <json>`：写出路径、资源、依赖模块和 GPU 状态，用于验收。
- `FRReact_front.exe --init-install --install-root <dir>`：安装器用来写入安装归属标记。
- `FRReact_front.exe --uninstall-cleanup --install-root <dir> --report <json>`：卸载时清理应用专属数据。
- `FRReact_front.exe --prune-old-files <old_manifest> <new_manifest>`：覆盖更新时清理旧构建文件。

## 已知边界

- 未签名安装包可能触发 Windows SmartScreen 提示；本构建没有可用的代码签名证书，未声称已签名。
- 三维显示依赖可用的 OpenGL 图形环境；无 OpenGL 的虚拟机不保证三维窗口显示。
- CUDA 加速为可选能力；驱动、硬件或随包 CUDA 运行库不可用时自动回退 CPU，并在界面/诊断中给出状态。
- Dragonfly 原生功能为可选协作能力，需要真实 Dragonfly 宿主及许可；本安装包不包含宿主。
