# 在原版 GateCar 上验证

使用 Python 3.12+，宿主支持的 GCC/Clang 和 Playwright Chromium。
测试将 ZIP 安装到临时插件目录，使用独立临时状态；不会修改宿主源码。

```powershell
git clone https://github.com/qq735/gatecar-simulator.git work/gatecar-host
git -C work/gatecar-host checkout d323eddf6a9e6dd02d5456fbca95a3cd8801b42f
python -m pip install -r work/gatecar-host/requirements-dev.txt
python -m playwright install chromium
$env:LIUMIAN_HOST_ROOT = (Resolve-Path work/gatecar-host).Path
git clone https://github.com/chenlz125/gatecar-thread-the-needle.git work/scene-studio
git -C work/scene-studio checkout eb19268a9b3350a07e45bdf60de9be883d9c1cb5
$env:LIUMIAN_SCENE_PLUGIN_ROOT = (Resolve-Path work/scene-studio).Path
python -m pytest tests -q
git -C work/gatecar-host diff --exit-code
```

真实浏览器覆盖：ZIP 安装并启用、与场地工作室同级的顶部导航入口、APP 内窗口开关与重开、C/C++ 高亮和行号、编辑后编译、图像输出、
故意编译失败后保留旧控制器、光照应用、工作区导出、窄屏和停用后的面板清理。
数值测试比较 C 光照适配与直接复制的 Python 模型，允许最多 1 灰度级的浮点舍入差。
截图保存于宿主 `build/verification/liumian-*.png`。
