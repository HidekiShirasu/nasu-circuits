# nasu-circuits

[NASU (Netlist Automation for Schematics-agnostic Unification)](https://github.com/HidekiShirasu/nasu-proj) で設計・検証した回路モデルやテストベンチのアーカイブ用リポジトリです。

NASUで記述した各種アナログ／音響／RF／電源／デジタル／ミックスドシグナル回路の設計事例や実験コードを整理・公開することを目的としています。

---

## ディレクトリ構成

各回路は用途別のカテゴリ配下に **1回路＝1ディレクトリ** で配置しています。フォーラム等から参照する際は、該当回路のディレクトリ URL を直接リンクして利用できます。回路が無いディレクトリは現時点では存在せず、
今後回路が追加されたときに生成されます。

```text
nasu-circuits/
├── audio/          # スピーカーモデル、パッシブクロスオーバー、アナログシンセ、エフェクターなど
├── analog/         # 差動増幅器、プッシュプル出力段、BGR（バンドギャップ基準電圧源）、汎用フィルタなど
├── rf/             # RFバッファ、LCタンク、整合回路、ノイズ解析(NF)系など
├── power/          # 電源回路、レギュレータ、ドライバ、熱モデル検証系など
├── digital/        # ロジック、カウンタ、クロック系など
├── mixed_signal/   # ADC、DAC、PLL、PWM、ΔΣ変調器など
├── common/         # 複数カテゴリで共通利用する補助スクリプト（波形生成、FFT・プロット補助など）
├── lib/            # デバイスモデルなど標準的に利用するライブラリ
├── LICENSE
└── README.md
```


---

## 収録回路の例

* **`audio/`**

  * スピーカー電熱・音圧モデル、2ウェイ・パッシブクロスオーバー（BT3 / LR4 ＋ Zobel）
  * アナログシンセサイザー、エフェクター
* **`analog/`**

  * 差動増幅 → CE → プッシュプル出力段
  * BGR（バンドギャップ基準電圧源）
* **`rf/`**

  * 25 MHz バッファアンプ・ノイズ解析（NF）テストベンチ

各回路の概要・定数・実行方法については、それぞれのディレクトリ内の `README.md` を参照してください。

---

## 前提環境とセットアップ

* **Python:** Python 3.10 以降
* **NASU 本体:** [HidekiShirasu/nasu-proj](https://github.com/HidekiShirasu/nasu-proj)（`v0.1.0+`）
* **外部シミュレータ（シミュレーション実行時）:** `ngspice` および／または `LTspice`（必要なシミュレータは各回路の `README.md` を参照）

仮想環境を作成し、`nasu-proj` をインストールしたうえで各回路のテストベンチを実行してください。

```bash
git clone https://github.com/HidekiShirasu/nasu-circuits.git
cd nasu-circuits
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

仮想環境を有効化した後、以下を実行します。

```bash
# nasu 本体のインストール
python -m pip install git+https://github.com/HidekiShirasu/nasu-proj.git

# シミュレータの検出確認
python -m nasu.doctor
```

シミュレータが自動検出されない場合は、環境変数 `NASU_NGSPICE_CMD` または `NASU_LTSPICE_CMD` で実行ファイルのパスを指定してください（詳細は `nasu-proj` のセットアップ手順を参照）。

---

## 免責事項

本リポジトリに含まれる回路およびシミュレーション結果は、NASU を用いた設計・検証の一例を示すものであり、実機での動作や性能を保証するものではありません。実際の回路製作や製品設計に適用する場合は、必ずご自身の責任において十分な検証を行ってください。

---

## Use of Generative AI

本リポジトリのコードおよびドキュメントの作成には生成 AI を使用しています。生成されたコードは作成者が確認・テストを行っています。

---

## License and Third-Party Software

本リポジトリは [MIT License](LICENSE) の下で公開されています。

本リポジトリは外部シミュレータの実行ファイルやメーカー提供の SPICE モデルライブラリを再配布しません。`ngspice`、`LTspice`、`KiCad` はそれぞれ独立したソフトウェア製品であり、各配布元のライセンス条件に従います。

* [ngspice licensing information](https://github.com/ngspice/ngspice/blob/master/COPYING)
* [LTspice license agreement](https://ltspicehelpmanual.azurewebsites.net/licenseagreementdisclaimer.htm?agt=index)
* [KiCad licensing information](https://www.kicad.org/about/licenses/)

Note: LTspice is a registered trademark of Analog Devices, Inc. This repository is an independent open-source collection and is not affiliated with Analog Devices, the KiCad development team, or the ngspice development team.

