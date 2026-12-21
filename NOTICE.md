# 来源与修改

本插件包含「流眄 / Liumian」的代码，原作者为华工智能车队视觉组；
逆透视头文件另保留原始作者苏琦尧的声明。

- 上游：https://github.com/maomao23314/22_smart_car_SCUT_vision
- 固定版本：`6a1542bb0fbd841f3a3fa5376fed409b4820a57e`
- 许可：GPL-3.0，完整文本见本目录 `LICENSE`。

直接复制的内容：

- `Liumian-SimuEnv/code/` 中的 `camera.c`、`camera.h`、`perspective.c`、
  `perspective.h`、`lm_port.h`。原始作者和注释保留。
- `图像曝光与光照编辑器/image_editor.py` 中的 `render()`、`_falloff()`、
  `PARAM_SPECS` 和 `SPEC_BY_KEY`，复制到 `lighting.py`，函数与参数表保持原文。

C 源码仅修改两处文件：

1. `camera.c`：逆透视开关改从 `lm_settings.h` 读取；二值化比较从 `<` 改为 `<=`，
   避免大津法阈值恰等于背景灰度时，背景被判成白色。
2. `perspective.c`：建表的有效坐标判断修正为同时检查两个坐标。

新增 GateCar SDK 桥、插件注册、网页面板、参数适配和测试；桥接及插件新增代码采用
[GPL-3.0-only](LICENSE)。GateCar 主程序与 SDK 的许可以其对应版本的声明为准。
插件单独安装和分发；没有搬入 EasyX 窗口、原编辑器 Tk 窗口、预编译 EXE 或上游图集。

本插件不是上游作者发布的官方插件，也没有获得上游性能或赛道适配的验证。

GateCar 适配维护：chenlz125。插件化的是上游的 C 视觉示例、可移植接口、光照测试模型和
相应的调试流程，原有 EasyX/Tk 窗口、物理引擎、硬件驱动不在此仓库内。

1.1.0 增加 `lm_lighting.c`：按上游 Python `render()` / `_falloff()` 的方程移植到 C，
用于标准 C 工作区内部预处理；这是本插件新增适配代码，原 Python 函数仍完整保留。
C 与 Python 实现经同一输入对照，允许 1 灰度级的浮点舍入差。
发布包不包含宿主补丁或修改后的 GateCar 源码。

`vendor/codemirror.js` 与 `vendor/LICENSE_codemirror.txt` 直接复制自开发基线中
GateCar 的 `threewheel/vendor/`；编辑器使用原有 CodeMirror 打包文件，保留各组件 MIT 声明。
