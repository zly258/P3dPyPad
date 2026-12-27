# 精选建模示例 / Selected detailed geometry demonstrations

这些图片由 P3dPyPad 的实际 Manifold 三维后端运行参数化脚本、以原生脚本颜色进行高分辨率离线渲染生成。没有用 AI 重新绘制模型，也没有改动核心程序或已有元件脚本。新增三个独立展示示例只说明建模能力，**不是厂家精确尺寸或可直接生产的元件库**。

The images are actual high-resolution offline renders generated through P3dPyPad's Manifold backend using script-defined colors. The three new standalone showcase scripts are illustrative examples, not verified manufacturer catalogs or manufacturing designs. Existing production scripts and the core runtime were not changed.

| Example | Script | Details |
|---|---|---|
| 明杆闸阀 / Rising-stem gate valve | [SHOWCASE_GATE_VALVE.py](SHOWCASE_GATE_VALVE.py) | 通孔、法兰螺栓孔、明杆、辐条手轮、阀盖紧固件。Derivative of the repository's original gate valve; illustrative bolt circle and bore, not a standard flange table. |
| 卧式泵组 / Horizontal pump skid | [SHOWCASE_PUMP_SKID.py](SHOWCASE_PUMP_SKID.py) | 电机散热筋、接线盒、联轴器护罩、泵体、带孔法兰、底座与六角紧固件。 |
| 双抱箍管托 / Split-clamp pipe shoe | [SHOWCASE_PIPE_SUPPORT.py](SHOWCASE_PIPE_SUPPORT.py) | 明确 X 轴管道方向、分体抱箍、通孔、螺栓螺母、支撑底座；未把主管当作支架的一部分。 |
| 开放式弹簧安全阀 / Open-bonnet spring safety valve | [Existing script](../../../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py) | 仓库已有模型，展示法兰孔、弹簧和阀帽。 |

## 验证 / Verification

[verification.json](verification.json) records eight actual Manifold executions: pump skid at three envelope scales, pipe shoe at three OD values, gate valve at default parameters, and the existing safety valve. Every returned root was valid and nonempty; all port counts matched. An independent solid intersection check using a cylindrical host envelope along X found zero positive penetration for all three pipe-shoe sizes. Fastener and structural mating zones in the demonstration assembly have not undergone a complete interference audit.

运行完成 8 组真实 Manifold 测试，所有根实体有效且非空、端口数量一致；双抱箍管托 3 个尺寸对 X 轴主管包络的相交体积均为 0。未对所有装配配合区做完整干涉审查，未做 Plant 3D 原生真机验证。

Reproduce from the repo root with its Manifold dependencies installed:

```bash
python docs/showcase/detailed/verify.py
```

The renderer can be reproduced using the existing repository Manifold Viewer3d or loading one of these scripts in the offline workbench. These examples do not modify catalog registration, production script parameters, or manufacturer records.
