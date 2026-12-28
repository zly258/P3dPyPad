# -*- coding: utf-8 -*-
"""p3d_cad_ext — AutoCAD Plant 3D 原生 pyvariant 增强参数化造型库。

放置位置:
    源码:   pyscripts/custom_scripts/p3d_cad_ext/
    部署:   <CPak Common>\\CustomScripts\\p3d_cad_ext\\

由于 Plant 3D 启动时已将 sys.PnP3dNativeContentCustomScriptsPath 加入 sys.path，
任何参数化构件脚本均可直接:
    from p3d_cad_ext import box_xyz, rounded_box, flange_ring, pipe_sweep, loft_chain

包内文件不含 @activate 装饰器与 Tooltip=，不会被 PLANTREGISTERCUSTOMSCRIPTS
误识别为独立构件脚本。
"""

from p3d_cad_ext.csg_core import (
    align_max_z,
    align_min_z,
    align_to,
    center_to,
    clip_with,
    copy_symmetry,
    cut_all,
    erase_all,
    extents_box,
    get_size,
    grid_array,
    hex_grid_array,
    linear_array,
    make_seed,
    mirror_sym,
    orient_frame,
    orient_z_to_vector,
    polar_array,
    should_ignore_wall_thickness,
    unite_all,
)
from p3d_cad_ext.primitives_ext import (
    box_xyz,
    chamfered_box,
    chamfered_cylinder,
    flange_ring,
    hex_bolt,
    hex_prism,
    hollow_cylinder,
    rib_plate,
    rod_between,
    rounded_box,
    rounded_slot_cutter,
    rounded_slot_plate,
    stud_bolt,
    u_bolt,
    washer_ring,
)
from p3d_cad_ext.advanced_shapes import (
    frustum_rect,
    helical_sweep_approx,
    loft_chain,
    pipe_sweep,
    poly_extrude,
    revolve_profile,
    transition_box_round,
)
from p3d_cad_ext.ports_ext import (
    set_branch_ports,
    set_cross_ports,
    set_elbow_ports,
    set_port,
    set_two_ports_axis,
    set_two_ports_x,
)
from p3d_cad_ext.sections_ext import (
    angle_steel,
    channel_steel,
    i_beam,
    rect_tube,
    t_beam,
)
from p3d_cad_ext.valve_ext import (
    bellows_sleeve,
    bonnet_flange,
    handwheel,
    iso5211_pad,
    lever_handle,
    stuffing_box,
)
from p3d_cad_ext.vessel_ext import (
    ellipsoidal_head,
    hemispherical_head,
    lifting_lug,
    saddle_support,
    skirt_support,
    support_lug,
    torispherical_head,
)

__version__ = "1.1.0"

__all__ = [
    "__version__",
    # 第 1 层：内存、布尔、阵列与包围盒对齐
    "should_ignore_wall_thickness",
    "make_seed",
    "erase_all",
    "unite_all",
    "cut_all",
    "clip_with",
    "linear_array",
    "polar_array",
    "grid_array",
    "hex_grid_array",
    "mirror_sym",
    "copy_symmetry",
    "extents_box",
    "get_size",
    "align_min_z",
    "align_max_z",
    "align_to",
    "center_to",
    "orient_z_to_vector",
    "orient_frame",
    # 第 2 层：标准右手系基础件与高频特征
    "box_xyz",
    "hollow_cylinder",
    "rod_between",
    "rounded_box",
    "chamfered_box",
    "rounded_slot_cutter",
    "rounded_slot_plate",
    "chamfered_cylinder",
    "flange_ring",
    "rib_plate",
    "hex_prism",
    "washer_ring",
    "hex_bolt",
    "stud_bolt",
    "u_bolt",
    # 第 3 层：高阶“准 CAD”造型
    "pipe_sweep",
    "revolve_profile",
    "loft_chain",
    "poly_extrude",
    "transition_box_round",
    "frustum_rect",
    "helical_sweep_approx",
    # 第 4 层：端口辅助
    "set_port",
    "set_two_ports_x",
    "set_two_ports_axis",
    "set_elbow_ports",
    "set_branch_ports",
    "set_cross_ports",
    # 第 5 层：型钢与管廊截面
    "i_beam",
    "channel_steel",
    "angle_steel",
    "t_beam",
    "rect_tube",
    # 第 6 层：阀门与执行机构宏件
    "iso5211_pad",
    "handwheel",
    "lever_handle",
    "bonnet_flange",
    "stuffing_box",
    "bellows_sleeve",
    # 第 7 层：容器与设备特征
    "ellipsoidal_head",
    "hemispherical_head",
    "torispherical_head",
    "saddle_support",
    "lifting_lug",
    "support_lug",
    "skirt_support",
]
