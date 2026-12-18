[English](README.md) · **简体中文**

> 83 号车当前版本请看[统一固件与启动命令](../car83_unified/README_ZH.md)。旧版参数和固件仅适用于对应版本。

# 两项自由竞技的分工

| 项目 | 目标 | 入口 |
|---|---|---|
| [① 巡线](../free_competition_1/README_ZH.md) | 沿黑胶带行驶并遵守标志 | [83 号车](../free_competition_1/car83/README_ZH.md) |
| [② 精确停车](../free_competition_2/README_ZH.md) | 单目视觉估距，在线前停稳 | [停车程序](../free_competition_2/precision_stop/README_ZH.md) |

旧 free_competition/car83 已迁至 free_competition_1/car83。共用板卡和固件，各自保留模型、状态机、验收及规则。② 禁止用超声波、激光雷达等直接测距。

## 待确认

① 徐行最低通过时间和标线表述需核对。② 时间加分和同距离排名、13:45 与 14:00 的场次、方柱间距端点需核对。② 自动起步应在一秒内，备用复位起步至少等待一秒，两者不能混用。
