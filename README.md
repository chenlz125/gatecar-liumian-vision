# 流眄视觉开发套件 · GateCar V2 独立插件

将华工智能车队 **流眄（Liumian）** 的离线视觉算法示例和光照测试能力，
适配成可以在 GateCar 插件市场直接安装的 **V2 插件**。

原项目：[maomao23314/22_smart_car_SCUT_vision](https://github.com/maomao23314/22_smart_car_SCUT_vision)。
原作者：**华工智能车队视觉组**；逆透视代码保留苏琦尧的原始署名。
本仓库由 **chenlz125** 维护 GateCar 适配部分，不代表上游官方发布或背书。
本插件及自有适配代码采用 [GNU GPL 第 3 版](LICENSE)（`GPL-3.0-only`）。上游代码、第三方组件的许可和修改记录见 [NOTICE.md](NOTICE.md)。

![流眄视觉开发台：相机、光照测试、C/C++ 语法高亮与编译](docs/preview.png)

## 插件化了什么

| 上游能力 | 本插件中的形式 |
| --- | --- |
| `camera.c` 的初始化、每帧处理、大津法和逐行扫线 | 接收 GateCar 的 188×120 灰度相机帧，在宿主现有 C 子进程中执行 |
| `perspective.c/.h` 的畸变校正和逆透视 | 保留原代码与标定参数，默认关闭，可在编辑器改参数后开启 |
| `lm_port.h` 的可移植算法接口 | 由 `lm_gatecar.c` 接到 GateCar 图像、调试线和控制输出 |
| 图像编辑器的曝光、对比度、点光斑、线性反光 | 原 Python 函数复制为 V2 传感器处理服务；另用相同方程实现 C 工作区内的光照预处理 |
| PC 上编辑算法、查看处理图和边界的调试流程 | GateCar 内的独立面板，带 C/C++ 语法颜色、行号、括号匹配、缩进、编译诊断与工作区导入导出 |

五份上游 C 算法/接口文件直接复制并保留署名；`lighting.py` 中的 `render()`、
`_falloff()`、参数表直接保留上游原文。新增的是 GateCar 连接代码、V2 注册、网页面板、
C 光照适配和验证测试。代码编辑器直接复用 GateCar 已有的 CodeMirror 打包文件并保留 MIT 声明。
原来的 EasyX 桌面窗口、Tk 编辑器窗口、EXE 和测试图集不在此插件内。

## 安装与使用

适用宿主：GateCar 1.4.3 的当前 V2 应用装配版本；实测固定基线为
[`qq735/gatecar-simulator@d323eddf6a9e6dd02d5456fbca95a3cd8801b42f`](https://github.com/qq735/gatecar-simulator/tree/d323eddf6a9e6dd02d5456fbca95a3cd8801b42f)。
运行 C 工作区需要宿主支持的 **GCC 或 Clang**，Python/numpy 使用宿主已有依赖。

1. 打开 GateCar「插件市场 → 安装插件」，粘贴本仓库地址或选择本插件 ZIP。
2. 到「插件管理」启用 `liumian-vision`。
3. 点击 APP 顶部主导航的「流眄视觉」，与「场地工作室」处于同一级。开发台在 APP 内打开，可按 Esc 或「关闭」返回仿真；关闭后再次打开会保留本次编辑状态。
4. 点击「编译载入并复位」，再点「单步查看」。回到「仿真」即可运行已载入的用户代码。
5. 修改曝光、光斑或反光参数后，点击「应用光照并复位」。右图显示实际交给 C 算法的处理后图像。

无需覆盖宿主文件、打补丁、改默认配置，也不需要另外启动一套仿真程序。
从 GitHub 下载的仓库 ZIP 顶层可以直接识别 `gatecar-plugin.json`。

## 改代码与图像调试

在右侧选择文件并编辑，编译成功后才替换当前工作区；失败保留原控制器与车辆位置，
并显示编译器的文件名和行号。语法高亮、行号、括号匹配、Tab 缩进及撤销由本地 CodeMirror 提供。
草稿保存在当前浏览器；「导出工作区」得到 `[{path,text}]` JSON，可重新导入本面板。

- `code/camera.c`：原有 `image_init()` / `image_process()`，二值化和扫线。
- `code/perspective.c`：上游畸变与逆透视矩阵，需要按你的相机重新标定。
- `code/lm_port.h`：原有移植接口。
- `lm_gatecar.c`：相机数组、输出图、调试线和简单控制转换。
- `lm_lighting.c`：按原 Python 模型移植的 C 光照预处理，先于 `image_process()` 执行。
- `lm_settings.h`：默认参数和宿主生成参数头文件的连接。

默认速度 0.25 m/s、增益 1、逆透视关闭。右侧「输出」选 0 看光照后的算法输入，选 1 看二值图；
绿、蓝、红分别表示左边界、右边界、中线。控制桥使用最近的最多 12 对有效边界计算方向，
无有效线、kill 或超过 200 ms 没有新相机采样时停车。

上游示例没有十字、环岛、坡道、补线等完整竞赛算法，本插件保留这个范围。
`LM_Log` 系列接口保留为空实现；当前调试渠道是编译诊断、图像和边界坐标。
宿主使用自己的 `-O2` 编译选项，不沿用原 EasyX 仿真的性能计时。

## V2 契约

| 项目 | 声明 |
| --- | --- |
| 插件清单 | `gatecar.plugin.v2`；插件版本 `1.1.1`；`requires.kernel >=2.0.0` |
| 控制器 | `controller.liumian@1.0.0`，描述符 `gatecar.controller.v1`，标准 workspace 源码 |
| 传感器处理器 | `sensor.liumian-lighting@1.0.0`，描述符 `gatecar.sensor.processor.v1`，保留原 Python 光照函数 |
| 界面 | `ui.panel.liumian@1.0.0`，描述符 `gatecar.ui.v1`，ES module `mount(context)` |
| 依赖注入 | `inject: []`；不查询未声明服务，不读取内核私有对象 |
| 界面调用 | 只使用 SDK 的 `get`、`command`、`subscribe`、`listen`、`cleanup` |
| 清理 | CodeMirror 在卸载时销毁；监听器和订阅由 SDK 管理；C 编译/子进程由宿主工作区接口管理 |

V2 插件使用 `controller.v1`、`sensor.processor.v1` 和 `ui.v1` 描述符是该宿主现有规则，
不是使用 V1 插件 API。没有调用 V1 的 `host.filter/host.panel`，也没有修改或覆盖宿主引擎。
控制器和传感器服务还可用于宿主装配配置；**市场安装后的主流程使用面板和标准 C 工作区**，
不要求把服务路径写入宿主配置。

该基线的手动 C 工作区与其他 V2 处理链同时绑定时可能切回演示模式。
本插件在编译前检查并提示，保留原处理链；需要先在宿主设置清空其他处理器再编译。
面板自身的光照在 C 工作区处理，因此正常安装使用无需启用相机处理链。
通过装配配置同时选择 `controller.liumian` 和 Python 光照服务时，应避免再对相同光照参数重复施加。

手动编辑后载入的工作区属于宿主的用户代码。停用插件会卸载面板和服务；
已经手动导入的用户工作区按宿主原有规则保留，需在仿真里暂停或切换控制器。

## 来源与实测

参见 [NOTICE.md](NOTICE.md)、[V2 核对记录](docs/V2_COMPLIANCE.md) 和 [测试说明](tests/README.md)。
测试使用独立导出的原版宿主，验证 ZIP 安装/启用/停用、两个车型的真实 C 编译与相机、
曝光和光斑、C/Python 光照模型数值对照、编译失败回退、编辑导出、语法颜色和窄屏布局。
尚未验收完整跑圈、实车或 Linux/macOS 上的运行。
