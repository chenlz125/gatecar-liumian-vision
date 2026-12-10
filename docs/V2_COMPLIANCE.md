# V2 规则核对

目标宿主为 `qq735/gatecar-simulator@d323eddf6a9e6dd02d5456fbca95a3cd8801b42f`。
规则来源：宿主的 [插件微内核](https://github.com/qq735/gatecar-simulator/blob/d323eddf6a9e6dd02d5456fbca95a3cd8801b42f/docs/PLUGIN_KERNEL.md)、
[控制器](https://github.com/qq735/gatecar-simulator/blob/d323eddf6a9e6dd02d5456fbca95a3cd8801b42f/docs/CONTROLLER_PLUGINS.md)、
[传感器](https://github.com/qq735/gatecar-simulator/blob/d323eddf6a9e6dd02d5456fbca95a3cd8801b42f/docs/SENSOR_PLUGINS.md)、
[V2 UI](https://github.com/qq735/gatecar-simulator/blob/d323eddf6a9e6dd02d5456fbca95a3cd8801b42f/docs/UI_V2.md)。

| 规则 | 实现与验证 |
| --- | --- |
| `gatecar.plugin.v2` 清单、三段版本、声明所有提供服务 | 根目录清单经宿主 `validate_manifest`、ZIP 安装器与真实安装验证 |
| setup 同步并返回 None，仅查询声明的依赖 | `setup(ctx)` 只注册 3 个服务；`inject` 为空，不调用 require 或内核私有字段 |
| 控制器源码交宿主执行，不加载自带 DLL | 标准 workspace files；全部 C 源码经宿主 `compile_workspace` 编译和子进程执行 |
| 参数声明类型、最小/最大/默认值 | 控制器和传感器参数均使用宿主数值参数约束；前端同时检查输入 |
| 传感器不改变来源、尺寸、时间戳 | `CameraLighting.process` 返回相同采样属性，仅更换 pixels；无全局会话状态 |
| UI 内存资源表、ES module、`mount(ctx)` | 面板和本地 CodeMirror 均由版本化 UI 资产端点加载 |
| UI 贡献管理自己的导航入口与窗口 | 顶部「流眄视觉」与场地工作室同级；应用内 dialog 支持关闭/Esc/重开；卸载清理按钮和窗口 |
| 前端使用 SDK，遵守代际和卸载 | 通过 ctx.get/command 调用；ctx.cleanup 销毁 CodeMirror；SDK 管理事件与订阅 |
| 不改宿主文件，不混用 V1 filter/panel | 原版宿主在应用启动后安装 ZIP，完成实际网页工作流；不包含补丁或宿主副本 |
| 来源、许可和测试可追溯 | NOTICE 固定上游 SHA，GPL LICENSE，CodeMirror MIT 声明；CI 固定未改动宿主 SHA |

## 资源与范围

Python 入口读取插件自身的源码/前端资源，使用宿主已有 numpy；不主动访问外网，
不在 setup 创建线程、定时任务或 C 子进程。浏览器保存草稿到 localStorage 并下载 JSON。
编译、临时目录、控制器子进程和超时控制由宿主已有接口管理。
用户编辑的 C 代码仍按宿主受信代码规则执行。

本插件没有绕过当前宿主对动态业务服务绑定的限制。市场安装的主流程使用标准 C 编辑器命令，
传感器/控制器服务另供装配使用。其他处理器与手动 C 并用的宿主问题会在编译前明确提示，
不会擅自清除其他插件设置。停用面板不等于删除已经导入的独立用户工作区。
