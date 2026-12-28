# ２ウェイ・クロスオーバーフィルタの設計とシミュレーション

NASU を用いて、2ウェイ・スピーカー向けパッシブLCクロスオーバーフィルタを設計・
シミュレーションしたプロジェクトです。


## 1. 目的と構成

ウーファーとツイーターを用いた2ウェイ・スピーカーを対象に、パッシブLCクロスオーバーを
設計しています。最初に市販のスピーカのデータシートを参考にスピーカのモデル化を行い
ました。その後、スピーカに適したクロスオーバフィルタの設計を行っています。スピーカー
の電気的負荷と音圧特性を含めてシミュレーションしました。フィルタ設計は、次の2方式で
比較を行いました。

- **BT3**：3次（18 dB/oct、バターワース型）ローパス／ハイパス。
- **LR4**：4次（24 dB/oct、Linkwitz–Riley型）ローパス／ハイパス。

設計の公称条件は負荷 8 Ω、クロスオーバー周波数は、今回採用したスピーカモデルの特性
から、約 2.25 kHz としています。また、ウーファー側は一般的に高域でインピーダンスが
上昇するため、 Zobel ネットワークを接続し、インピーダンス補正を行っています。部品値は
実際に製作した場合を、考慮し、市販標準値へ丸めた実装値を使用しています。スピーカー
モデルを接続した状態で電圧、インピーダンス、音圧および合成音圧を確認しました。音圧
合成はモデルの位相が正しくモデル化されていない事と、実機の設置環境によって変化が
大きいため、相対遅延 td を変えてクロスオーバー付近の干渉・落ち込みを確認できるように
しました。  


```text
                         ┌─ ローパス ─ ウーファーモデル ─────────┐
入力 ────────────────────┤                                    ├─ 音圧合成
                         └─ ハイパス ─ ツイーターモデル ─ 遅延 ┘
                                  ウーファー側にはZobel補正を追加

```

この設計事例はNASUによる回路設計の一例を紹介するものであり、実機の動作を保証するもの
ではありません。必ず自身による検証や責任の元、実際の回路に適用してください。

## 2. スピーカーのモデル化

### 2.1 データシートからモデルへ

一般的なウーファーとツイーターのデータシートにある、インピーダンスの周波数特性と
軸上音圧周波数特性を参考に、電気端子と音圧出力を持つ等価モデルとして設計しました。
モデルは、電気インピーダンスと音圧応答をそれぞれ再現できるように構成しました。  

本レポートの数値はスピーカのデータシートより参照可能なインピーダンスと音圧特性
データよりフィッティングを行っています。実機との再現性や、物理モデルとの整合性評価は
行っていません。  

実装は [スピーカーモデル](https://github.com/HidekiShirasu/nasu-circuits/blob/main/analog/cross_over/nasu_speaker_model.py)
にあり、ウーファーとツイーターは共通の電気・熱モデルを基に、異なるパラメータと音圧伝達
関数を使用しています。


### 2.2 温度依存性モデル

スピーカに流れる電流による発熱の影響をモデル化するために、初段に温度依存性モデルを
先に作ります。温度依存性を、次の一次近似で表し、長時間使用時の抵抗変化を模擬
できるようにしています。

```text
R(T) = Re × {1 + α × (T - Tref)}
P(t) = I(t)² × R(T)

```

ここで、`Re` は基準温度での抵抗、`α` は温度係数、`Tref` は基準温度です。
実装値は `α = 0.00385 / °C`、`Tref = 25 °C` で、銅損 `P(t)` を熱回路へ入力
しています。2段の熱抵抗・熱容量によってコイルとモーターの温度変化を近似し、その温度を
抵抗値へフィードバックします。

| 数式記号 | 意味 | NASU コード上の対応 |
| :--- | :--- | :--- |
| `Re`, `Alpha`, `Tref` | 基準抵抗・温度係数・基準温度 | `values["Re"]`, `values["Alpha"]`, `values["Tref"]` |
| `T` | コイル温度 | `V(n_th)`（`[n_th]` 経由で `{0}` に展開） |
| `t` | 時刻 | 明示変数なし（`.tran` 解析の時間軸） |
| `I(t)` | ボイスコイル電流 | `current = f"I({sense.refdes})"` |
| `R(T)` | 温度依存抵抗 | `r_coil`（`BV` の式に埋め込み） |
| `P(t)` | 銅損（熱入力） | `power`（`BI` として `th` へ注入） |

NASUでは、まずボイスコイル電流検出用の 0 V 電圧源（`sense`）を宣言しています。
次に、`c_coil`, `r1_thermal`, `c_motor`, `r2_thermal`, `ambient`による
RC熱回路網の部品を定義し、銅損、温度依存抵抗を式で作成するために、
`n_th`ノードを先行して接続し定義します。
その後、`sense`と`n_th`を使い、`power`と`r_coil`を宣言しています。

```python
sense = VSRC(self, "0")
c_coil = C(self, values["Cth1"])
r1_thermal = R(self, values["Rth1"])
c_motor = C(self, values["Cth2"])
r2_thermal = R(self, values["Rth2"])
ambient = VSRC(self, values["Tamb"])

# Temperature-dependent voice coil resistance and instantaneous copper loss
n_th = Node(self, (c_coil.p, r1_thermal.p))
resistance = (
    f'{values["Re"]}*(1+{values["Alpha"]}*(V({{0}})-{values["Tref"]}))'
)
current = f"I({sense.refdes})"
power = BI(self, (f"{current}*{current}*{resistance}", [n_th]))

r_coil = BV(self, (f"{current}*{resistance}", [n_th]))

```

2段の熱抵抗・容量ネットワークは以下のように記述します。

```python
Node(self, (n_th, power.m))
Node(self, (r1_thermal.m, c_motor.p, r2_thermal.p))
Node(self, (c_coil.m, c_motor.m, r2_thermal.m, ambient.p))
Node(self, (power.p, ambient.m), "0")

```

ボイスコイル電流検出用電圧源と温度依存抵抗はスピーカモデルの初段に直列接続します。

```python
Node(self, (self.p1, sense.p))
Node(self, (sense.m, r_coil.p))
nin = Node(self, (r_coil.m,))

```


### 2.3 電気インピーダンス

電気端子側は、ボイスコイル抵抗、直列インダクタンス、損失を表す並列RL回路、および共振を
表す並列RLC回路で構成しています。ツイーターには追加の並列RLC回路も設けています。
これにより、直流抵抗だけでは表せない周波数依存性を近似しています。

| 主なモデル値               | ウーファー            | ツイーター |
| ---                       | ---                  | --- |
| 基準温度でのボイスコイル抵抗 | 6.5 Ω                | 5.4 Ω |
| 直列インダクタンス          | 170 µH               | 36 µH |
| 損失回路の並列L / R        | 39 µH / 14 Ω          | 46 µH / 3.6 Ω |
| 共振回路の並列R / L / C    | 26 Ω / 64 mH / 270 µF | 3.1 Ω / 430 µH / 75 µF |
| 追加共振回路               | なし                  | 1.35 Ω / 105 µH / 110 µF |

NASUでは以下のように実装しています。前半は部品の定義で、直列インダクタンス、
損失のRL部品、共振のRLC部品をそれぞれ宣言しています。各部品の定数はパラメータで
設定できるよう辞書(`dictionary`)から代入しています。

後半部はそれらの部品を接続しています。入力ノード `nin`と出力ノード `nout`の間に、
`series`, 並列接続の`l_loss` / `r_loss`、並列接続の `r_mot` / `l_mot` / `c_mot`
が順に直列接続されています。

```python
series = L(self, values["Lseries"])
l_loss = L(self, values["Lloss"])
r_loss = R(self, values["Rloss"])
r_mot = R(self, values["Rmot"])
l_mot = L(self, values["Lmot"])
c_mot = C(self, values["Cmot"])

Node(self, (nin, series.p))
Node(self, (series.m, l_loss.p, r_loss.p))
Node(self, (l_loss.m, r_loss.m, r_mot.p, l_mot.p, c_mot.p))
nout = Node(self, (r_mot.m, l_mot.m, c_mot.m))

```

ツイーターでは、追加の共振回路を入れています。これは、`USE_AUX_RESONANCE`のパラメータ
で条件分岐しています。

```python
if self.USE_AUX_RESONANCE:
    r_aux = R(self, values["Raux"])
    l_aux = L(self, values["Laux"])
    c_aux = C(self, values["Caux"])
    Node(self, (nout, r_aux.p, l_aux.p, c_aux.p))
    Node(self, (r_aux.m, l_aux.m, c_aux.m, self.p2))
else:
    Node(self, (nout, self.p2))

```


### 2.4 音圧出力

モデル初段に挿入しているボイスコイル電流検出値を入力とする Laplace
伝達関数から音圧相当の信号を生成します。ツイーター、ウーファーそれぞれに同じモデルを
適用するために`_add_sound_output`という関数を定義し、その中に回路を入れています。
関数は以下のように宣言します。

```python
def _add_sound_output(parent, sense, output, transfer, bands):

```
関数の入力パラメータは以下の通りです。

| パラメータ名 | 型 | 説明 |
| --- | --- | --- |
| `parent` | `Block` | 回路を挿入するブロック |
| `sense` | `Part` | ボイスコイル電流検出用電圧源 |
| `output` | `Node` | 音圧出力ノード |
| `transfer` | `String` | 基本の伝達関数式 |
| `bands` | `tuple[tuple[float, float, float], ...]` | (周波数, Q値, ゲイン[dB])のタプル |


最初に電流検出値をもとに電流源(`CCCS`)を作成し、Laplace伝達関数の入力とする電圧値に変換するため
基準抵抗`r_current`(1Ω)と、電圧抽出用ノード`n_current`を生成します。

```python
current_out = CCCS(parent, (sense.refdes, "1"))
r_current = R(parent, "1")

n_current = Node(parent, (current_out.m, r_current.p))
```

続いて、`bands`に定義した帯域ごとのリップル補正項を`transfer`に掛け算で追記して
全体の伝達関数を組み立て、`BV`（`laplace`指定）で音圧出力源を生成します。

```python
for frequency, q, gain_db in bands:
    omega = 2 * 3.141592653589793 * frequency
    damping = omega / q
    peak = damping * 10 ** (gain_db / 20)
    transfer += (
        f" * (s*s+{peak:.9g}*s+{omega**2:.9g})"
        f"/(s*s+{damping:.9g}*s+{omega**2:.9g})"
    )
sound = BV(
    parent,
    (
        "V({0})",
        [n_current],
        {"laplace": f"{{{transfer}}}", "window": "0.5", "nfft": "131072"},
    ),
    "BSOUND",
)

```

最後に、1Ωの出力抵抗（`sound_output`）を付加して出力ノードへ接続します。
基準側は`0`（GND）へ落としています。

```python
sound_output = R(parent, "1")
Node(parent, (sound.p, sound_output.p))
Node(parent, (sound_output.m, output))
Node(parent, (current_out.p, r_current.m, sound.m), "0")

```

音圧出力の尺度は **1 V = 1 Pa** です。この出力は音圧レベルそのものではなく、線形な
音圧を表します。実装上は 1 Ω の出力抵抗を持つため、高インピーダンスで受けます。
音圧の実効値を `p` Pa としたとき、基準音圧 20 µPa に対する音圧レベルは次式で
求められます。

```text
SPL [dB SPL] = 20 log10(p / 20 µPa)

```

モデルは軸上振幅特性の近似であり、実測位相、スピーカーボックス、配置、指向性や部屋の
反射を含む実際の音場をそのまま再現するものではありません。

最後に、スピーカモデル側には以下のような関数呼び出しを挿入し、他の回路と接続します。

```python
_add_sound_output(self, sense, self.sound, transfer, bands)

```


## 3. フィルタ設計

フィルタは [クロスオーバー回路](https://github.com/HidekiShirasu/nasu-circuits/blob/main/analog/cross_over/tb_two_way_crossover.py)
に、直列素子と接地側シャント素子を組み合わせた LC ラダーとして実装しました。
以下の値は信号源側から順に示します。
前半のパッシブフィルタ設計は、回路トポロジーのみを定義し、定数はパラメータ化しています。
定数については、クロスオーバ回路を構築するときに説明します。

### 3.1 3次 LCパッシブフィルタ

NASUの記述は、`vin`, `vout`, `gnd`を`Block`の`Pin`と定義した後、
`circuit`内に、3次のローパスフィルタを以下のように記述し、パラメータ入力で部品定数を
入力する形式にしています。

```python
def circuit(self, parameters):
    l1_val, c2_val, l3_val = parameters
    l1 = L(self, l1_val)
    c2 = C(self, c2_val)
    l3 = L(self, l3_val)

    Node(self, (self.vin, l1.p))
    Node(self, (l1.m, c2.p, l3.p))
    Node(self, (l3.m, self.vout))
    Node(self, (c2.m, self.gnd))

```

ハイパスフィルタもLとCを入れ替える形で、同様にパラメータ入力できる`Block`として作成しています。

```python
def circuit(self, parameters):
    c1_val, l2_val, c3_val = parameters
    c1 = C(self, c1_val)
    l2 = L(self, l2_val)
    c3 = C(self, c3_val)

    Node(self, (self.vin, c1.p))
    Node(self, (c1.m, l2.p, c3.p))
    Node(self, (c3.m, self.vout))
    Node(self, (l2.m, self.gnd))

```


### 3.2 4次 LCパッシブフィルタ

3次に比べて1段増やした構成で以下のように記述しています。
NASUの4次ローパスフィルタの記述です。

```python
def circuit(self, parameters):
    l1_val, c2_val, l3_val, c4_val = parameters
    l1 = L(self, l1_val)
    c2 = C(self, c2_val)
    l3 = L(self, l3_val)
    c4 = C(self, c4_val)

    Node(self, (self.vin, l1.p))
    Node(self, (l1.m, c2.p, l3.p))
    Node(self, (l3.m, c4.p, self.vout))
    Node(self, (c2.m, c4.m, self.gnd))

```

NASUの4次ハイパスフィルタの記述です。

```python
def circuit(self, parameters):
    c1_val, l2_val, c3_val, l4_val = parameters
    c1 = C(self, c1_val)
    l2 = L(self, l2_val)
    c3 = C(self, c3_val)
    l4 = L(self, l4_val)

    Node(self, (self.vin, c1.p))
    Node(self, (c1.m, l2.p, c3.p))
    Node(self, (c3.m, l4.p, self.vout))
    Node(self, (l2.m, l4.m, self.gnd))

```

### 3.3 Zobel ネットワーク

ウーファー端子に **7.5 Ω と 3.9 µF の直列回路** を並列接続します。
ボイスコイルのインダクタンスに伴う高域のインピーダンス上昇を抑え、ローパスフィルタから
見た負荷の周波数依存性を緩和することが目的としています。

NASUでは下記のように`p1`, `p2`にRCの直列回路を接続する形で記述しています。
RとCの定数はパラメータ入力として、クロスオーバ回路を構築する際にパラメータ入力します。

```python
r_val, c_val = parameters
r_z = R(self, r_val)
c_z = C(self, c_val)

Node(self, (self.p1, r_z.p))
Node(self, (r_z.m, c_z.p))
Node(self, (c_z.m, self.p2))
```

### 3.4 3次バターワース型クロスオーバフィルタ

3次フィルタは理想的には阻止域で約 18 dB/oct の減衰を持ちます。バターワース特性は、
理想的な条件では通過域の振幅が平坦となる設計です。

これまでに作成した3次ローパスフィルタと3次ハイパスフィルタを接続する形で
クロスオーバフィルタを`Block`に構成します。
バターワース特性にするため以下のように定数を決めました。

| 経路 | 回路構成 |
| --- | --- |
| ウーファー用ローパス | 直列 L 820 µH → シャント C 12 µF → 直列 L 270 µH |
| ツイーター用ハイパス | 直列 C 5.6 µF → シャント L 390 µH → 直列 C 18 µF |

実際のスピーカーは周波数依存のインピーダンスを持つため、抵抗負荷を前提とした理想的な
バターワース応答からは変化します。

入力ピンの`vin`、ウーファー出力ピンの`woofer`、ツイーター出力ピンの`tweeter`と
`gnd`ピンを定義し、`circuit`の中にLPF, HPF, Zobelネットワークに定数を入れて
宣言し、最後にそれぞれを接続しています。


```python
class TwoWayCrossoverBt3(Block):
    """Passive 3rd-order butterworth crossover with woofer Zobel, designed
    for 8 ohms at 2.25 kHz."""

    vin = Pin("IN", 1)
    woofer = Pin("P_WF", 2)
    tweeter = Pin("P_TW", 3)
    gnd = Pin("GND", 4)

    def circuit(self, parameters):
        lpf = PassiveLcLpf3rd(self, ("820u", "12u", "270u"))
        zobel_wf = ZobelNetwork(self, ("7.5", "3.9u"))

        hpf = PassiveLcHpf3rd(self, ("5.6u", "390u", "18u"))

        Node(self, (self.vin, lpf.vin, hpf.vin))
        Node(self, (lpf.vout, zobel_wf.p1, self.woofer))
        Node(self, (hpf.vout, self.tweeter))

        Node(self, (self.gnd, lpf.gnd, zobel_wf.p2, hpf.gnd,))


```

### 3.5 4次 Linkwitz–Rileyフィルタ(LR4)

4次フィルタは理想的には阻止域で約 24 dB/oct の減衰を持ちます。
理想的な Linkwitz-Rileyフィルタではクロスオーバー周波数で各経路が約 −6 dB となり、
位相と音圧を適切にそろえた場合に平坦な合成が期待されます。

| 経路 | 回路構成 |
| --- | --- |
| ウーファー用ローパス | 直列 L 1.0 mH → シャント C 15 µF → 直列 L 560 µH → シャント C 3.3 µF |
| ツイーター用ハイパス | 直列 C 4.7 µF → シャント L 390 µH → 直列 C 10 µF → シャント L 1.5 mH |

ここでは市販標準値へ丸めたパッシブ回路を使用します。部品値、実負荷のインピーダンス、
音響応答および遅延の影響を受けるため、理想 LR4 の −6 dB 交点や平坦な合成が得られたと
決めつけず、シミュレーション結果で確認してください。

```python
class TwoWayCrossoverLr4(Block):
    """Passive LR4 crossover with woofer Zobel, designed for 8 ohms at 2.25 kHz."""

    vin = Pin("IN", 1)
    woofer = Pin("P_WF", 2)
    tweeter = Pin("P_TW", 3)
    gnd = Pin("GND", 4)

    def circuit(self, parameters):
        lpf = PassiveLcLpfLr4(self, ("1.0m", "15u", "560u", "3.3u"))
        zobel_wf = ZobelNetwork(self, ("7.5", "3.9u"))
        hpf = PassiveLcHpfLr4(self, ("4.7u", "390u", "10u", "1.5m"))

        Node(self, (self.vin, lpf.vin, hpf.vin))
        Node(self, (lpf.vout, zobel_wf.p1, self.woofer))
        Node(self, (hpf.vout, self.tweeter))

        Node(self, (self.gnd, lpf.gnd, zobel_wf.p2, hpf.gnd))

```

### 3.6 クロスオーバフィルタ回路図

設計したクロスオーバ回路はコードを生成AIにプロンプトとして渡して作成した回路図を以下に示します。
NASUのコードを生成AIが理解し、正しい回路図を出力しており、コードだけでは見通しが付きにくい
部分を補完できます。

![クロスオーバーフィルタの回路図](images/crossover_filter_schematics.svg)


## 4. 音圧の合成と遅延

[比較用テストベンチ](https://github.com/HidekiShirasu/nasu-circuits/blob/main/analog/cross_over/tb_2way_cross_over_comparison.py)
では、各フィルタにスピーカーモデルを接続し、両者の音圧出力を合成します。ツイーター側
には遅延時間 `td` を与え、ウーファー側と合成する前の伝達関数を次式で表します。

```text
Hdelay(s) = exp(-s × td)

```

これはツイーター側に相対的な遅れを与えるモデルです。周波数 `f` では追加位相は
`-360 × f × td` 度となります。遅延は、音響中心やリスナーまでの距離差による影響を
調べるための簡略化であり、実機の配置を自動的に求めるものではありません。

合成には、2本の 100 kΩ 入力抵抗、100 kΩ 帰還抵抗、有限利得の電圧制御電圧源を
使用しています。理想化すれば出力は次のようになります。

```text
Vmix ≈ -(Vwoofer + delayed(Vtweeter))

```

負号は反転加算回路による全体の極性反転であり、両経路を等重み（1:1）で合成しています。
音圧同士は dB 値を直接足すのではなく、位相を含む線形信号として加算しています。
`dBV` から `dB SPL` へ換算する際は、1 V = 1 Pa 基準に対して
約 +93.98 dB（`20 log10(1 / 20e-6)`）を足す前提で読み替えてください。

## 5. シミュレーションと評価

### 5.1 電気特性

比較用テストベンチでは、10 Hz～20 kHz を 1ディケードあたり 200点で AC 解析しています。

* **インピーダンス**：1 A の AC 電流源を使用し、入力・スピーカー端子電圧を保存して
います。クロスオーバーフィルタの入力インピーダンスは入力電圧を観測すれば電圧を
そのまま複素インピーダンスとして換算できます。
* **端子電圧**：比較用テストベンチの AC 駆動条件に合わせて観測します（単体確認時は
1 V 基準、SPL 比較時は `AC 2.83` 基準など、各テストベンチの記述に従います）。

一例としてインピーダンス測定のソースコードを示します。クラスの`name`で
ネットリストファイル名やシミュレーション実行後の結果ファイル名を定義しています。
ソースの最後にはデータを保存するノードを`self.add_list`構文を使って
必要なノードのみを入れ結果のプロットを探しやすくしています。

```python
class TbCrossoverImpedanceComparison(LTspice):
    """Compare passive Bt3 and LR4 crossover Impedance using the same
    drivers."""

    name = "two_way_crossover_bt3_vs_lr4_impedance"

    def circuit(self):
        v_in_bt3 = ISRC(self, "AC 1")
        v_in_lr4 = ISRC(self, "AC 1")
        crossover_bt3 = TwoWayCrossoverBt3(self)
        crossover_lr4 = TwoWayCrossoverLr4(self)

        tweeter_bt3 = TweeterSpeakerNASU(self)
        woofer_bt3 = WooferSpeakerNASU(self)
        tweeter_lr4 = TweeterSpeakerNASU(self)
        woofer_lr4 = WooferSpeakerNASU(self)

        gnd = Node(self, (v_in_bt3.p, v_in_lr4.p), "0")
        Node(self, (gnd, crossover_bt3.gnd, crossover_lr4.gnd))

        Node(self, (v_in_bt3.m, crossover_bt3.vin), "VIN_BT3")
        Node(self, (v_in_lr4.m, crossover_lr4.vin), "VIN_LR4")

        Node(self, (crossover_bt3.tweeter, tweeter_bt3.p1), "N_TW_BT3")
        Node(self, (crossover_bt3.woofer, woofer_bt3.p1), "N_WF_BT3")
        Node(self, (gnd, tweeter_bt3.p2, woofer_bt3.p2))

        Node(self, (crossover_lr4.tweeter, tweeter_lr4.p1), "N_TW_LR4")
        Node(self, (crossover_lr4.woofer, woofer_lr4.p1), "N_WF_LR4")
        Node(self, (gnd, tweeter_lr4.p2, woofer_lr4.p2))

        NC(tweeter_bt3.sound, woofer_bt3.sound)
        NC(tweeter_lr4.sound, woofer_lr4.sound)

        self.add_list(".save V(VIN_BT3) V(VIN_LR4)")
        self.add_list(".save V(N_TW_BT3) V(N_WF_BT3)")
        self.add_list(".save V(N_TW_LR4) V(N_WF_LR4)")

```

インピーダンスの評価では、入力側の電圧と電流検出の向きに注意してください。また、
スピーカー単体のインピーダンスと、フィルタを含めたアンプから見た入力インピーダンスは
区別してください。


### 5.2 音圧特性と遅延掃引

音圧比較では各入力に `AC 2.83` を指定し、`td` を 0～800 µs の範囲で 5 µs 刻みに
変化させています。保存した各経路および合成出力の周波数特性から、遅延による山や谷の
変化を確認します。

なお、聴感上はクロスオーバー付近の小さな山・谷の大小だけでなく、フィルタのスロープ
（帯域の重なり方）や過渡応答・位相の揃い方が、音の滑らかさやステレオ定位の自然さに
影響しやすい点にも留意してください。



## 6. コードの役割と実行

| ファイル | 主な役割 |
| --- | --- |
| [スピーカーモデル](https://github.com/HidekiShirasu/nasu-circuits/blob/main/analog/cross_over/nasu_speaker_model.py) | インピーダンス、熱、音圧出力のモデルと単体評価 |
| [クロスオーバー回路](https://github.com/HidekiShirasu/nasu-circuits/blob/main/analog/cross_over/tb_two_way_crossover.py) | BT3、LR4、Zobel ネットワークの部品と接続 |
| [比較用テストベンチ](https://github.com/HidekiShirasu/nasu-circuits/blob/main/analog/cross_over/tb_2way_cross_over_comparison.py) | スピーカーを接続した遅延掃引付きの AC 音圧解析 |

各テストベンチは NASU で回路を組み立て、LTspice 用ネットリストを生成して
解析しています。テスト用波形生成やシミュレーション結果のデータ解析のソースは
今回含めていないが、生成AIに適切なプロンプトを入力することで簡単に作成できます。


## 7. まとめ

一般的なスピーカー特性を参考とする電気・音圧モデルに対し、BT3 と LR4 の
パッシブフィルタおよびウーファーの Zobel 補正を組み合わせました。線形音圧を
遅延付きで合成し、遅延の影響を評価できます。

クロスオーバー設計では、周波数特性の平坦さだけでなく、帯域の重なり方による
聴感上の自然さや、過渡応答・遅延がステレオ定位に与える影響も重要になります。
NASU を使って事前に電気特性や遅延感度の傾向を把握しておくことは、実機製作や
その後の試聴・調整を効率よく進めるためにも有用です。


## 前提環境と注意書き

- Python 3.10+ および `nasu`（ネットリスト生成・シミュレータ呼び出し）
- LTspice（AC 解析・過渡解析の実行。環境に応じて `NASU_LTSPICE_CMD` 等を設定）
- 集計・可視化：`spicelib`、`numpy`、`matplotlib`

> Note: LTspice は Analog Devices, Inc. の登録商標です。本リポジトリは独立した検証コードであり、Analog Devices, Inc. 等とは関係ありません。外部シミュレータは各自のライセンス条件に従ってください。


## 参考資料

* スピーカーデータシート：
* [Dayton Audio — DC28F-8 1-1/8" Silk Dome Tweeter](https://www.daytonaudio.com/product/29/dc28f-8-1-1-8-silk-dome-tweeter-8-ohm)
* [Dayton Audio — DSA175-8 6-1/2" Designer Series Aluminum Cone Woofer](https://www.daytonaudio.com/product/1314/dsa175-8-6-1-2-designer-series-aluminum-cone-woofer-8-ohm)


* Linkwitz–Riley フィルタ：
* [Linkwitz Lab — Crossovers](https://www.linkwitzlab.com/crossovers.htm)
* [RANE Commercial — Linkwitz-Riley Crossovers: A Primer (Note 160)](https://www.ranecommercial.com/legacy/note160.html)
* [Wikipedia — Linkwitz–Riley filter](https://en.wikipedia.org/wiki/Linkwitz%E2%80%93Riley_filter)


* Zobel ネットワーク（インピーダンス補正）：
* [Elliott Sound Products — Impedance Compensation](https://sound-au.com/articles/z-compensation.htm)
* [Wavecor — Zobel networks](https://www.wavecor.com/html/zobel_networks.html)
* [Audioholics — The Crossover - Brain of your Loudspeaker System](https://www.audioholics.com/loudspeaker-design/crossover)
* [A Speaker Maker's Journey — Crossover Basics: The Zobel](https://speakermakersjourney.blogspot.com/2016/12/crossover-basics-zobel_8.html)



