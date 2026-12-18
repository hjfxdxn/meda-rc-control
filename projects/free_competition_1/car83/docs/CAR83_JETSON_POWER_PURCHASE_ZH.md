[English](CAR83_JETSON_POWER_PURCHASE.md) · **简体中文** · [日本語](CAR83_JETSON_POWER_PURCHASE_JA.md)

# 83 号车 Jetson 供电转接器采购

行驶中相机和 Jetson 需要独立供电。开发套件 USB-C 仅用于数据，DC 口为 5.5 × 2.5 mm，原配 19 V，技术答复列出 9–20 V。参阅 [NVIDIA 硬件说明](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/hardware_layout.html)和[技术答复](https://forums.developer.nvidia.com/t/powering-the-nano-orin/366665/5)。

现有 [Anker A1638](https://lp.ankerjapan.com/hubfs/aoos/manual/A1638Manual.pdf) 单口 20 V / 2.25 A，通过兼容的 PD 诱骗转接器接入 DC 口，电机独立供电。

申请 [fine-R P 5525，ASIN B091SKH4HB](https://www.amazon.co.jp/dp/B091SKH4HB) 一件。采购前核对选项、厂商、含税价和共享设计链接。商品资料的最低功率表述不一致，先确认 45 W 可用，接入前实测电压与极性。NVIDIA 未为该商品提供兼容保证。
