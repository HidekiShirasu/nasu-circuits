# Design and Simulation of a Two-Way Crossover Filter

[日本語](README_JP.md)

This project uses NASU to design and simulate passive LC crossover filters for a two-way speaker system.

## 1. Purpose and Configuration

The project first models a woofer and a tweeter using commercial speaker datasheets as references, then designs crossover filters suited to those models. The simulations include the speakers' electrical loads and sound pressure responses. Two filter designs are compared:

- **BT3**: third-order Butterworth low-pass and high-pass filters (18 dB/oct).
- **LR4**: fourth-order Linkwitz–Riley low-pass and high-pass filters (24 dB/oct).

The nominal design load is 8 Ω, and the target crossover frequency is approximately 2.25 kHz, based on the selected speaker models. A Zobel network compensates for the woofer's generally rising high-frequency impedance. Component values are rounded to commercially available standard values.

With the speaker models connected, the simulations examine voltage, impedance, individual sound pressures, and combined sound pressure. Because the models do not reproduce measured phase and actual installation conditions can vary considerably, the relative delay `td` is varied to examine interference and dips around the crossover frequency.

```text
                  ┌─ Low-pass  ─ Woofer model ─────────┐
Input ────────────┤                                    ├─ Sound pressure sum
                  └─ High-pass ─ Tweeter model ─ Delay ┘
                      Zobel compensation on woofer side
```

This design illustrates circuit design with NASU and does not guarantee real-world operation. Verify the design independently before applying it to an actual circuit.

## 2. Speaker Modeling

### 2.1 From Datasheets to Models

The equivalent models have electrical terminals and a sound pressure output. They approximate electrical impedance and on-axis sound pressure frequency responses using typical woofer and tweeter datasheets as references.

The model values are fitted to impedance and sound pressure data available from the datasheets. Agreement with actual devices and consistency with a physical model have not been evaluated.

The [speaker model](nasu_speaker_model.py) uses a common electrothermal model for the woofer and tweeter, with different parameters and sound pressure transfer functions.

### 2.2 Temperature Dependence

To represent heating caused by speaker current, the model starts with a temperature-dependent resistance. The following first-order approximation models resistance changes during prolonged use:

```text
R(T) = Re × {1 + α × (T - Tref)}
P(t) = I(t)² × R(T)
```

`Re` is the resistance at reference temperature, `α` is the temperature coefficient, and `Tref` is the reference temperature. The implementation uses `α = 0.00385 / °C` and `Tref = 25 °C`. Copper loss `P(t)` feeds a two-stage thermal resistance-capacitance network that approximates coil and motor temperature changes and feeds coil temperature back into the resistance.

| Symbol | Meaning | Corresponding NASU code |
| --- | --- | --- |
| `Re`, `Alpha`, `Tref` | Reference resistance, temperature coefficient, and reference temperature | `values["Re"]`, `values["Alpha"]`, `values["Tref"]` |
| `T` | Coil temperature | `V(n_th)` (`{0}` is expanded using `[n_th]`) |
| `t` | Time | No explicit variable; the `.tran` analysis time axis |
| `I(t)` | Voice-coil current | `current = f"I({sense.refdes})"` |
| `R(T)` | Temperature-dependent resistance | `r_coil` (embedded in the `BV` expression) |
| `P(t)` | Copper loss (thermal input) | `power` (a `BI` source feeding `n_th`) |

First, a 0 V voltage source (`sense`) measures voice-coil current. The components `c_coil`, `r1_thermal`, `c_motor`, `r2_thermal`, and `ambient` form the thermal RC network. The `n_th` node is defined before the copper-loss and temperature-dependent resistance expressions, which use `sense` and `n_th`:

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

The two-stage thermal network is connected as follows:

```python
Node(self, (n_th, power.m))
Node(self, (r1_thermal.m, c_motor.p, r2_thermal.p))
Node(self, (c_coil.m, c_motor.m, r2_thermal.m, ambient.p))
Node(self, (power.p, ambient.m), "0")
```

The current-sensing voltage source and temperature-dependent resistance are connected in series at the speaker model's input:

```python
Node(self, (self.p1, sense.p))
Node(self, (sense.m, r_coil.p))
nin = Node(self, (r_coil.m,))
```

### 2.3 Electrical Impedance

The electrical network consists of voice-coil resistance, series inductance, a parallel RL loss circuit, and a parallel RLC resonance circuit. The tweeter has an additional parallel RLC circuit. Together, they approximate frequency dependence that cannot be represented by DC resistance alone.

| Main model values | Woofer | Tweeter |
| --- | --- | --- |
| Voice-coil resistance at reference temperature | 6.5 Ω | 5.4 Ω |
| Series inductance | 170 µH | 36 µH |
| Parallel L / R loss circuit | 39 µH / 14 Ω | 46 µH / 3.6 Ω |
| Parallel R / L / C resonance circuit | 26 Ω / 64 mH / 270 µF | 3.1 Ω / 430 µH / 75 µF |
| Additional resonance circuit | None | 1.35 Ω / 105 µH / 110 µF |

The components take their values from a parameter dictionary. Between input node `nin` and output node `nout`, `series`, the parallel `l_loss` / `r_loss` circuit, and the parallel `r_mot` / `l_mot` / `c_mot` circuit are connected in series:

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

The tweeter's additional resonance circuit is enabled by `USE_AUX_RESONANCE`:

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

### 2.4 Sound Pressure Output

A Laplace transfer function uses the sensed voice-coil current to generate a signal representing sound pressure. The `_add_sound_output` helper supplies this circuit to both speaker models:

```python
def _add_sound_output(parent, sense, output, transfer, bands):
```

| Parameter | Type | Description |
| --- | --- | --- |
| `parent` | `Block` | Block containing the circuit |
| `sense` | `Part` | Voltage source sensing voice-coil current |
| `output` | `Pin` | Sound pressure output connection |
| `transfer` | `str` | Base transfer function expression |
| `bands` | `tuple[tuple[float, float, float], ...]` | Tuples of frequency, Q, and gain in dB |

A current-controlled current source (`CCCS`), a 1 Ω reference resistor `r_current`, and node `n_current` convert the sensed current into a voltage for the Laplace transfer function:

```python
current_out = CCCS(parent, (sense.refdes, "1"))
r_current = R(parent, "1")

n_current = Node(parent, (current_out.m, r_current.p))
```

The band-specific ripple correction factors from `bands` are multiplied into `transfer`. A behavioral voltage source (`BV`) with a Laplace specification generates the output:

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

A 1 Ω output resistor connects the source to the output, and the reference side is grounded:

```python
sound_output = R(parent, "1")
Node(parent, (sound.p, sound_output.p))
Node(parent, (sound_output.m, output))
Node(parent, (current_out.p, r_current.m, sound.m), "0")
```

The output scale is **1 V = 1 Pa**. It represents linear sound pressure, not sound pressure level itself. Use a high-impedance load because the output has a 1 Ω series resistance. For an RMS sound pressure `p` in Pa, the sound pressure level relative to 20 µPa is:

```text
SPL [dB SPL] = 20 log10(p / 20 µPa)
```

The model approximates on-axis magnitude response. It does not reproduce the measured phase or the actual sound field, including the speaker enclosure, placement, directivity, or room reflections.

The speaker model calls the helper as follows:

```python
_add_sound_output(self, sense, self.sound, transfer, bands)
```

## 3. Filter Design

The [crossover circuit](tb_two_way_crossover.py) implements LC ladders combining series components and shunt components connected to ground. Component values below are listed in order from the signal source. The filter blocks define the topology and accept component values as parameters; the crossover blocks supply those values.

### 3.1 Third-Order Passive LC Filters

After defining `vin`, `vout`, and `gnd` as `Block` pins, the third-order low-pass filter is parameterized as follows:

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

The high-pass filter is similarly parameterized, with inductors and capacitors exchanged:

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

### 3.2 Fourth-Order Passive LC Filters

The fourth-order filters add one stage to the third-order topology. The low-pass filter is:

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

The high-pass filter is:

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

### 3.3 Zobel Network

A **7.5 Ω resistor and 3.9 µF capacitor in series** are connected across the woofer terminals. This network reduces the high-frequency impedance rise caused by voice-coil inductance, making the load seen by the low-pass filter less frequency-dependent.

The resistor and capacitor values are supplied when constructing the crossover:

```python
r_val, c_val = parameters
r_z = R(self, r_val)
c_z = C(self, c_val)

Node(self, (self.p1, r_z.p))
Node(self, (r_z.m, c_z.p))
Node(self, (c_z.m, self.p2))
```

### 3.4 Third-Order Butterworth Crossover

An ideal third-order filter attenuates the stopband at approximately 18 dB/oct. Under ideal conditions, a Butterworth design has a flat passband magnitude.

The low-pass and high-pass blocks are combined into a crossover block using these component values:

| Path | Circuit configuration |
| --- | --- |
| Woofer low-pass | Series L 820 µH → shunt C 12 µF → series L 270 µH |
| Tweeter high-pass | Series C 5.6 µF → shunt L 390 µH → series C 18 µF |

Actual speaker impedance varies with frequency, so the response differs from the ideal Butterworth response designed for a resistive load.

The block defines input `vin`, outputs `woofer` and `tweeter`, and `gnd`, then instantiates and connects the filters and Zobel network:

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

### 3.5 Fourth-Order Linkwitz–Riley Filter (LR4)

An ideal fourth-order filter attenuates the stopband at approximately 24 dB/oct. In an ideal Linkwitz–Riley crossover, each path is approximately −6 dB at the crossover frequency; when phase and sound pressure are appropriately aligned, a flat combined response is expected.

| Path | Circuit configuration |
| --- | --- |
| Woofer low-pass | Series L 1.0 mH → shunt C 15 µF → series L 560 µH → shunt C 3.3 µF |
| Tweeter high-pass | Series C 4.7 µF → shunt L 390 µH → series C 10 µF → shunt L 1.5 mH |

This passive circuit uses values rounded to commercially available standards. Component values, actual load impedance, acoustic response, and delay affect the result. Do not assume an ideal LR4 −6 dB intersection or flat sum; check the simulation results.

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

### 3.6 Crossover Schematics

The following schematics were generated by providing the NASU code to generative AI. They complement the code by illustrating the filter connections.

![Crossover filter schematics](images/crossover_filter_schematics.svg)

## 4. Sound Pressure Summation and Delay

The [comparison testbench](tb_2way_cross_over_comparison.py) connects speaker models to each filter and sums their sound pressure outputs. Before summation with the woofer, the tweeter output receives a delay `td`:

```text
Hdelay(s) = exp(-s × td)
```

This introduces a relative delay on the tweeter path. At frequency `f`, the additional phase is `-360 × f × td` degrees. The delay is a simplified way to examine differences in acoustic centers or distances to the listener; it does not automatically determine a physical arrangement.

The summing circuit uses two 100 kΩ input resistors, a 100 kΩ feedback resistor, and a finite-gain voltage-controlled voltage source. Ideally, its output is:

```text
Vmix ≈ -(Vwoofer + delayed(Vtweeter))
```

The minus sign is an overall polarity inversion from the inverting summer; the paths are summed with equal weights (1:1). Sound pressure is summed as a linear signal including phase, not by adding dB values.

For the 1 V = 1 Pa scale, convert `dBV` to `dB SPL` by adding approximately 93.98 dB (`20 log10(1 / 20e-6)`), assuming RMS values.

## 5. Simulation and Evaluation

### 5.1 Electrical Characteristics

The comparison testbenches perform AC analysis from 10 Hz to 20 kHz at 200 points per decade.

- **Impedance:** A 1 A AC current source is used, and input and speaker terminal voltages are saved. The input voltage divided by the 1 A input current gives the crossover's complex input impedance.
- **Terminal voltage:** Observe the voltage under each testbench's AC drive conditions, for example a 1 V reference for standalone checks or `AC 2.83` for SPL comparisons.

The following impedance testbench example uses the class `name` for the netlist and result filenames. The `.save` directives added through `self.add_list` select the nodes to save:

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

Pay attention to voltage and current reference directions when evaluating impedance. Distinguish the impedance of an individual speaker from the crossover input impedance seen by the amplifier.

### 5.2 Sound Pressure Response and Delay Sweep

The sound pressure comparison uses `AC 2.83` at each input and sweeps `td` from 0 to 800 µs in 5 µs increments. The saved individual and combined frequency responses show how peaks and dips change with delay.

Listening impressions can also depend on filter slopes and band overlap, transient response, and phase alignment, not just small peaks and dips near the crossover. These factors can influence perceived smoothness and stereo imaging.

## 6. Code and Execution

| File | Purpose |
| --- | --- |
| [Speaker model](nasu_speaker_model.py) | Impedance, thermal, and sound pressure models and standalone evaluation |
| [Crossover circuit](tb_two_way_crossover.py) | BT3 and LR4 filters and Zobel network components and connections |
| [Comparison testbench](tb_2way_cross_over_comparison.py) | AC sound pressure analysis with speaker models and a delay sweep |

Each testbench builds circuits with NASU, generates an LTspice netlist, and runs analysis. Source code for generating test waveforms or analyzing simulation results is not included; generative AI can help create such code from appropriate prompts.

## 7. Summary

BT3 and LR4 passive filters and woofer Zobel compensation are combined with electrical and sound pressure models based on typical speaker characteristics. Linear sound pressures are summed with a relative delay to evaluate its effects.

In crossover design, perceived smoothness from band overlap and the effects of transient response and delay on stereo imaging are important alongside frequency response flatness. Using NASU to examine electrical characteristics and sensitivity to delay in advance can help guide subsequent construction, listening, and adjustment.

## Requirements and Notes

- Python 3.10+ and `nasu` for netlist generation and simulator invocation.
- LTspice for AC and transient analysis; set `NASU_LTSPICE_CMD` if needed for your environment.
- For aggregation and visualization: `spicelib`, `numpy`, and `matplotlib`.

> Note: LTspice is a registered trademark of Analog Devices, Inc. This repository is independent and is not affiliated with Analog Devices, Inc. or the other software distributors. External simulators are subject to their respective license terms.

## References

Speaker datasheets:

- [Dayton Audio — DC28F-8 1-1/8" Silk Dome Tweeter](https://www.daytonaudio.com/product/29/dc28f-8-1-1-8-silk-dome-tweeter-8-ohm)
- [Dayton Audio — DSA175-8 6-1/2" Designer Series Aluminum Cone Woofer](https://www.daytonaudio.com/product/1314/dsa175-8-6-1-2-designer-series-aluminum-cone-woofer-8-ohm)

Linkwitz–Riley filters:

- [Linkwitz Lab — Crossovers](https://www.linkwitzlab.com/crossovers.htm)
- [RANE Commercial — Linkwitz-Riley Crossovers: A Primer (Note 160)](https://www.ranecommercial.com/legacy/note160.html)
- [Wikipedia — Linkwitz–Riley filter](https://en.wikipedia.org/wiki/Linkwitz%E2%80%93Riley_filter)

Zobel networks (impedance compensation):

- [Elliott Sound Products — Impedance Compensation](https://sound-au.com/articles/z-compensation.htm)
- [Wavecor — Zobel networks](https://www.wavecor.com/html/zobel_networks.html)
- [Audioholics — The Crossover - Brain of your Loudspeaker System](https://www.audioholics.com/loudspeaker-design/crossover)
- [A Speaker Maker's Journey — Crossover Basics: The Zobel](https://speakermakersjourney.blogspot.com/2016/12/crossover-basics-zobel_8.html)
