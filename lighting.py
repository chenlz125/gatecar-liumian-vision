# Derived from Liumian image_editor.py at 6a1542bb0fbd841f3a3fa5376fed409b4820a57e.
# Original author: 华工智能车队视觉组. GPL-3.0; see LICENSE/NOTICE.md.
# render(), _falloff() and PARAM_SPECS below are copied without changes.
import numpy as np

def render(img: np.ndarray, params: dict) -> np.ndarray:
    """
    对图像施加光照/曝光效果。

    img    : float32 数组，形状 (H, W, 3) 或 (H, W)，取值 0~255
    params : 参数字典，见下面各键
    返回   : 与输入同形状的 float32 数组，已裁剪到 0~255

    光照模型（按顺序叠加）：
      1) 曝光    —— 整体乘性增益，模拟曝光时间
      2) 对比度  —— 围绕中灰做 S 曲线拉伸
      3) 点光源  —— 距离场衰减，中心最亮，模拟阳光光斑
      4) 线性反光 —— 沿法线方向的投影距离做衰减，模拟条状高光
    """
    out = img.astype(np.float32).copy()
    is_gray = (out.ndim == 2)
    h, w = out.shape[:2]

    # --- 1. 曝光：整体亮度增益 -------------------------------------------------
    gain = params.get("exposure", 1.0)
    out *= gain

    # --- 2. 对比度：围绕中灰 128 做线性拉伸 ------------------------------------
    # contrast = 1 不变；>1 更硬（暗的更暗亮的更亮）；<1 更灰
    contrast = params.get("contrast", 1.0)
    if abs(contrast - 1.0) > 1e-6:
        out = (out - 128.0) * contrast + 128.0

    # 预计算坐标网格（归一化到 -1 ~ 1，与分辨率无关）
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xs / max(w - 1, 1)) * 2.0 - 1.0
    ny = (ys / max(h - 1, 1)) * 2.0 - 1.0

    # --- 3. 点光源：点状扩散光斑 -----------------------------------------------
    p_intensity = params.get("point_intensity", 0.0)
    if p_intensity > 0.0:
        cx = params.get("point_x", 0.0)      # -1 ~ 1，0 为画面中心
        cy = params.get("point_y", 0.0)
        radius = max(params.get("point_radius", 0.5), 0.01)
        power = params.get("point_power", 2.0)

        d = np.sqrt((nx - cx) ** 2 + (ny - cy) ** 2) / radius
        spot = _falloff(d, power) * p_intensity

        if is_gray:
            out += spot * 255.0
        else:
            out += spot[..., None] * 255.0

    # --- 4. 线性反光：条状高光 -------------------------------------------------
    l_intensity = params.get("line_intensity", 0.0)
    if l_intensity > 0.0:
        angle = np.deg2rad(params.get("line_angle", 45.0))
        offset = params.get("line_offset", 0.0)     # -1 ~ 1，光带位置
        width = max(params.get("line_width", 0.15), 0.01)
        power = params.get("line_power", 2.0)

        # 角度是「光带本身的走向」：0° = 水平光带，90° = 垂直光带。
        # 光带沿 (cos a, sin a) 延伸，所以衰减方向是它的法线 (-sin a, cos a)。
        d = np.abs((-nx * np.sin(angle) + ny * np.cos(angle)) - offset) / width
        band = _falloff(d, power) * l_intensity

        if is_gray:
            out += band * 255.0
        else:
            out += band[..., None] * 255.0

    return np.clip(out, 0.0, 255.0)


def _falloff(d: np.ndarray, power: float) -> np.ndarray:
    """
    统一衰减曲线，d 是归一化距离（0 = 光斑中心，1 = 标称边界）。

    power 就是界面上的「衰减曲线」滑块（0.3 ~ 8），含义实测如下
    （下表是「亮区 >75% 峰值」所覆盖的半径，可见贡献更直观）：

        power = 0.4   亮区半径 0.13   只有中心一小点亮，四周全靠渐隐 —— 弥散、阴天
        power = 1.0   亮区半径 0.33   较柔和
        power = 2.0   亮区半径 0.58   默认
        power = 4.0   亮区半径 0.76   中心一大片都很亮，边缘较快跌落
        power = 8.0   亮区半径 0.87   接近平顶，边缘陡然切断 —— 强聚光、水面反光

    即：滑块往右拖 = 中心亮区占比变大、边缘越陡。

    公式 1/(1+d^power) 的性质：
      - d=0 恒为 1（峰值），d=1 恒为 0.5，与 power 无关
        → 调曲线只改变亮区形状，不改变整体亮度观感
      - 单调连续可导，没有硬边
    """
    power = max(power, 0.05)
    return 1.0 / (1.0 + np.power(d, power))


# ============================================================================
# 参数定义表（单一数据源）
# ----------------------------------------------------------------------------
# 界面上的滑块、数值框、单个重置按钮、批量重置、导出/导入，全部由这张表生成。
# 加一个新参数只需要在这里加一行。
#
#   key      参数名（与 render() 的 params 键一致）
#   label    界面标签
#   lo/hi    滑块范围
#   step     数值框步进
#   default  默认值（也是单个重置按钮的目标值）
#   fmt      数值显示格式
#   unit     单位后缀
# ============================================================================

PARAM_SPECS = [
    # ---- 基础（常驻显示）----
    dict(key="exposure", label="曝光（整体亮度）", lo=0.1, hi=4.0, step=0.05,
         default=1.0, fmt="{:.2f}", unit="x", group="basic"),
    dict(key="contrast", label="对比度", lo=0.2, hi=3.0, step=0.05,
         default=1.0, fmt="{:.2f}", unit="x", group="basic"),
    dict(key="point_intensity", label="点光源强度（阳光光斑）", lo=0.0, hi=2.0,
         step=0.05, default=0.0, fmt="{:.2f}", unit="", group="basic"),
    dict(key="line_intensity", label="线性反光强度（条状高光）", lo=0.0, hi=2.0,
         step=0.05, default=0.0, fmt="{:.2f}", unit="", group="basic"),

    # ---- 点光源（高级）----
    dict(key="point_x", label="水平位置", lo=-1.0, hi=1.0, step=0.01,
         default=0.0, fmt="{:.2f}", unit="", group="point"),
    dict(key="point_y", label="垂直位置", lo=-1.0, hi=1.0, step=0.01,
         default=-0.3, fmt="{:.2f}", unit="", group="point"),
    dict(key="point_radius", label="扩散半径", lo=0.05, hi=1.5, step=0.01,
         default=0.45, fmt="{:.2f}", unit="", group="point"),
    dict(key="point_power", label="衰减曲线（右=亮区大·边缘陡）", lo=0.3, hi=8.0,
         step=0.1, default=2.0, fmt="{:.2f}", unit="", group="point"),

    # ---- 线性反光（高级）----
    dict(key="line_angle", label="角度", lo=0.0, hi=180.0, step=1.0,
         default=45.0, fmt="{:.1f}", unit="°", group="line"),
    dict(key="line_offset", label="偏移", lo=-1.0, hi=1.0, step=0.01,
         default=0.0, fmt="{:.2f}", unit="", group="line"),
    dict(key="line_width", label="条宽", lo=0.02, hi=0.8, step=0.01,
         default=0.15, fmt="{:.2f}", unit="", group="line"),
    dict(key="line_power", label="衰减曲线（右=亮带宽·边缘陡）", lo=0.3, hi=8.0,
         step=0.1, default=2.0, fmt="{:.2f}", unit="", group="line"),
]

SPEC_BY_KEY = {s["key"]: s for s in PARAM_SPECS}



PARAMETERS = {
    s['key']: {'type': 'number', 'min': s['lo'], 'max': s['hi'], 'default': s['default']}
    for s in PARAM_SPECS
}


class CameraLighting:
    """Change pixels only; retain sample identity, size, validity and timestamps."""
    def __init__(self, context):
        self.parameters = dict(context.parameters)

    def process(self, packet, now_s):
        if packet is None:
            return None
        value = packet['value']
        image = np.asarray(value['pixels'], dtype=np.uint8).reshape(value['height'], value['width'])
        result = render(image, self.parameters).astype(np.uint8).reshape(-1).tolist()
        return {**packet, 'value': {**value, 'pixels': result}}

    def close(self):
        pass
