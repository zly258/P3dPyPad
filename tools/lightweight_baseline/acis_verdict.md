# 75 suspect 的真机 Plant 3D (ACIS) 三方裁决（旋转/平移不变三边尺寸签名比对）

## OCC_WINS —— 唯一真·Manifold bug，必修

  cpvk000000_n_n_n_n_ | occ_dev=0.0(≈ACIS) mf_dev=77.1 | ACIS三边=[457.2, 275.0, 200.0] OCC=[457.2, 275.0, 200.0] MF=[457.19999999999993, 200.0, 182.16517839383846]

## MANIFOLD_WINS —— Manifold 精确匹配 ACIS，OCC 基线错，禁止改回OCC

  cpnl_w_f_ | mf_dev=0.0(≈ACIS) occ_dev=34.1
  cpnl_w_mj | mf_dev=0.0(≈ACIS) occ_dev=43.7
  cpnl_w_n_ | mf_dev=0.0(≈ACIS) occ_dev=43.7
  cpnl_w_of | mf_dev=0.0(≈ACIS) occ_dev=43.7
  cpnl_w_om | mf_dev=0.0(≈ACIS) occ_dev=43.7
  cpnl_w_pl | mf_dev=0.0(≈ACIS) occ_dev=43.7
  cpvi004000 | mf_dev=0.0(≈ACIS) occ_dev=65.0

## CLOSE —— 两内核都贴合 ACIS（容差内），非问题
  共 56 个

## UNRELIABLE —— ACIS 参照对该脚本不可信（空渲染/纯摆放差），忽略

  cpne occ_dev=212.5 mf_dev=214.6
  cpno_w_n_ occ_dev=261.0 mf_dev=260.9
  cpvii002000_n_n_ occ_dev=26.6 mf_dev=26.6
  cpvii002000_omom occ_dev=27.2 mf_dev=27.2
  cpvii002000_plpl occ_dev=27.2 mf_dev=27.2