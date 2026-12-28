# nasu-circuits

[日本語](README_JP.md)

This repository is an archive of circuit models and testbenches designed and verified with [NASU (Netlist Automation for Schematics-agnostic Unification)](https://github.com/HidekiShirasu/nasu-proj).

It organizes and publishes design examples and experimental code for analog, audio, RF, power, digital, and mixed-signal circuits described in NASU.

---

## Directory Structure

Each circuit is placed in its own directory under a category for its application. When referring to a circuit from a forum or elsewhere, you can link directly to that circuit's directory URL. Directories without circuits are not currently present in the repository; they will be created as circuits are added.

```text
nasu-circuits/
├── audio/          # Speaker models, passive crossovers, analog synthesizers, effects, etc.
├── analog/         # Differential amplifiers, push-pull output stages, bandgap references, general-purpose filters, etc.
├── rf/             # RF buffers, LC tanks, matching networks, noise figure analysis, etc.
├── power/          # Power circuits, regulators, drivers, thermal model verification, etc.
├── digital/        # Logic, counters, clocks, etc.
├── mixed_signal/   # ADCs, DACs, PLLs, PWM, delta-sigma modulators, etc.
├── common/         # Shared helper scripts for waveform generation, FFT, plotting, etc.
├── lib/            # Commonly used libraries, such as device models
├── LICENSE
└── README.md
```

---

## Example Circuits

* **`audio/`**

  * Electrothermal and sound pressure speaker models and a two-way passive crossover (BT3 / LR4 + Zobel)
  * Analog synthesizers and effects
* **`analog/`**

  * Differential amplifier → common-emitter stage → push-pull output stage
  * Bandgap reference (BGR)
* **`rf/`**

  * 25 MHz buffer amplifier and noise figure (NF) testbench

For each circuit's overview, component values, and execution instructions, see the `README.md` in its directory.

---

## Requirements and Setup

* **Python:** Python 3.10 or later
* **NASU:** [HidekiShirasu/nasu-proj](https://github.com/HidekiShirasu/nasu-proj) (`v0.1.0+`)
* **External simulator (for simulations):** `ngspice` and/or `LTspice`. See each circuit's `README.md` for the required simulator.

Create a virtual environment and install `nasu-proj` before running a circuit's testbenches.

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

After activating the virtual environment, run:

```bash
# Install NASU
python -m pip install git+https://github.com/HidekiShirasu/nasu-proj.git

# Check simulator detection
python -m nasu.doctor
```

If a simulator is not detected automatically, set `NASU_NGSPICE_CMD` or `NASU_LTSPICE_CMD` to the executable path. See the `nasu-proj` setup instructions for details.

---

## Disclaimer

The circuits and simulation results in this repository are examples of design and verification with NASU. They do not guarantee the operation or performance of a physical implementation. Before applying them to a physical circuit or product design, perform sufficient verification at your own responsibility.

---

## Use of Generative AI

Generative AI is used in the creation of this repository's code and documentation. The author reviews and tests generated code.

---

## License and Third-Party Software

This repository is licensed under the [MIT License](LICENSE).

This repository does not redistribute external simulator executables or manufacturer-provided SPICE model libraries. `ngspice`, `LTspice`, and `KiCad` are independent software products, each subject to its distributor's license terms.

* [ngspice licensing information](https://github.com/ngspice/ngspice/blob/master/COPYING)
* [LTspice license agreement](https://ltspicehelpmanual.azurewebsites.net/licenseagreementdisclaimer.htm?agt=index)
* [KiCad licensing information](https://www.kicad.org/about/licenses/)

Note: LTspice is a registered trademark of Analog Devices, Inc. This repository is an independent open-source collection and is not affiliated with Analog Devices, the KiCad development team, or the ngspice development team.
