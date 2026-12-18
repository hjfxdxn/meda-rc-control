[English](CAR83_JETSON_POWER_PURCHASE.md) · [简体中文](CAR83_JETSON_POWER_PURCHASE_ZH.md) · **日本語**

# 83号車 Jetson電源構成・購入必要性説明書

作成日：2026年11月27日
対象：自由競技①「ライントレース教習場」／83号車
状態：購入検討用。選定アダプターと既存モバイルバッテリーの組合せは動作未確認。

## 1. 使用目的と購入の必要性

83号車では、Jetson Orin Nano開発者キットでカメラ画像を処理し、黒線の追従および交通標識の認識を行う。JetsonからArduino UNO R4 WiFiへUSBシリアル通信で目標操舵角と速度指令を送り、UNOでサーボとESCを制御する。

走行中は家庭用コンセントに接続できないため、車載モバイルバッテリーからJetsonへ給電する構成が必要である。Jetson Orin Nano開発者キットはUSB-C端子から本体への給電に対応していないため、USB-C PD電源をDC電源入力へ接続する変換アダプターを購入する。[NVIDIA公式ユーザーガイド](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/hardware_layout.html)

## 2. NVIDIA公式資料による選定根拠

| 確認項目 | 公式資料に記載された仕様 | 本設計への反映 |
|---|---|---|
| USB-C端子 | Part NamesのUSB-C portは「For data only」 | 充電用USB-CケーブルをJetsonのUSB-C端子に直接接続する方法は採用しない |
| DC電源端子 | DC power jack：5.5 mm × 2.5 mm | 外径5.5 mm・内径2.5 mmのDCプラグを選定する |
| DC入力電圧 | NVIDIA担当者の回答では9～20 V。付属ACアダプターは19 V | USB PDの20 V出力を利用する計画とし、接続前に実際の出力電圧を確認する |

**根拠資料：**

1. [NVIDIA — Jetson Orin Nano Developer Kit User Guide / Hardware Layout](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/hardware_layout.html)
   参照箇所：Part Names（USB-C port、DC power jack）。
2. [NVIDIA Developer Forums — Powering the NaNo Orin / ChrisB_NVによる回答](https://forums.developer.nvidia.com/t/powering-the-nano-orin/366665/5)
   2026年4月15日の回答。USB-Cから給電できないこと、DC入力範囲9～20 V、付属電源19 Vを説明している。
3. [NVIDIA — Jetson Orin Nano Developer Kit Carrier Board Specification](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf)
   載板の電気仕様を確認するための公式仕様書。上記フォーラム回答でも参照されている。

※対象はJetson Orin Nanoの開発者キットであり、旧Jetson Nanoやモジュール単体の電源仕様とは区別する。NVIDIAの資料はJetson側の仕様の根拠であり、以下の商品をNVIDIAが動作保証しているという意味ではない。

## 3. 電源構成

```text
Anker Nano Power Bank（A1638、既存品）
  USB-C PD出力：20 V / 2.25 A、最大45 W（1ポート使用時）
          |
          | 内蔵巻取り式USB-Cケーブル
          v
USB-C PD－DC変換アダプター（今回の購入候補）
  USB-Cメス入力 → DC 5.5 × 2.5 mmオス出力
          |
          v
Jetson Orin Nano開発者キットのDC電源入力
          |
          | USBシリアル通信
          v
Arduino UNO R4 WiFi → 操舵サーボ・ESCへの制御信号
```

Anker A1638の1ポート使用時のUSB-C出力仕様は、メーカーの[公式取扱説明書](https://lp.ankerjapan.com/hubfs/aoos/manual/A1638Manual.pdf)による。本構成はJetson側への給電を目的とし、駆動モーターの電源は別系統とする。

## 4. 購入申請記入内容

| 品名 | 規格・仕様 | 型番・品番 | メーカー・製造会社 | 数量 | 税込金額 | 使途・必要根拠を説明した設計書等へのリンク | 製品購入ページ |
|---|---|---|---|---:|---|---|---|
| USB-C PD－DC変換アダプター | USB-Cメス入力、DCプラグ外径5.5 mm／内径2.5 mm出力、PD給電対応 | P 5525／ASIN：B091SKH4HB | fine-R（ブランド名。製造会社は要確認） | 1個 | ￥＿＿＿（税込、申請時に記入） | 本ファイルをグループ共有フォルダに保存し、その共有リンクを記入 | https://www.amazon.co.jp/dp/B091SKH4HB |

商品名・ブランド・サイズ表記は、[同一商品番号の販売情報](https://item.rakuten.co.jp/slife/b091skh4hb/)を参考に整理した。Amazonの現在価格および選択中のバリエーションは未確認のため、申請時に購入ページで確認する。ASINはAmazonの商品識別番号であり、メーカー型番ではない。

## 5. 購入確定前と使用前の確認事項

同一商品の販売情報には、対応電源を45～90 Wとする説明と、60～100 Wを推奨する説明があるため、既存の45 W電源との適合を確定できていない。[販売情報の例](https://ymall.jp/store/luckycart/b091skh4hb-20250921/)

購入確定前に、販売元へ次の条件を確認する。

- USB PD 20 V・2.25 A（45 W）の電源でも、必要な20 V出力を得られること。
- DCプラグが外径5.5 mm・内径2.5 mmであり、極性がセンタープラス（内側＋、外側－）であること。

使用前には、Jetsonに接続せずにDC出力電圧・極性を測定する。接続後は、カメラおよびUNOを接続して画像認識を動かした状態で、電源断やUSB切断が発生しないか確認する。45 Wは電源の定格上限であり、実機の負荷変動を含めた安定動作を保証する値ではない。

## 6. 申請用の短い説明文

自由競技①の83号車に搭載するJetson Orin Nanoへ、車載モバイルバッテリーから給電するために使用する。NVIDIA公式資料によると、同開発者キットはUSB-C端子から給電できず、DC入力端子は5.5 mm × 2.5 mm、入力電圧範囲は9～20 Vである。このため、USB-C PD出力を対応するDCプラグへ接続する変換アダプターが必要である。購入前に既存45 W電源との適合を確認し、使用前に出力電圧と極性を確認する。
