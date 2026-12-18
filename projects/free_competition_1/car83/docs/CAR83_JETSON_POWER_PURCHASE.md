**English** · [简体中文](CAR83_JETSON_POWER_PURCHASE_ZH.md) · [日本語](CAR83_JETSON_POWER_PURCHASE_JA.md)

# Car 83 Jetson power adapter request

The onboard camera and Jetson need power while driving. The developer kit uses a 5.5 × 2.5 mm DC input. USB-C is data only. NVIDIA lists a 19 V adapter and describes a 9–20 V range. See the [hardware guide](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/hardware_layout.html) and [NVIDIA response](https://forums.developer.nvidia.com/t/powering-the-nano-orin/366665/5).

Use the existing [Anker A1638](https://lp.ankerjapan.com/hubfs/aoos/manual/A1638Manual.pdf) on one port, rated 20 V / 2.25 A, with a compatible PD trigger feeding the DC jack. Keep motor power separate.

Request one [fine-R P 5525, ASIN B091SKH4HB](https://www.amazon.co.jp/dp/B091SKH4HB). Confirm variant, manufacturer, tax-inclusive price and shared design link before ordering. Listings disagree about minimum power. Confirm 45 W compatibility first. Measure voltage and polarity before connection. NVIDIA does not certify this adapter.
