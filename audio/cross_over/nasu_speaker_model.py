"""nasu_speaker_model.py: NASU speaker model

Block Class:
    TweeterSpeakerNASU: Electrothermal tweeter model with approximate on-axis
                        sound pressure output.
    WooferSpeakerNASU: Electrothermal woofer model with approximate on-axis
                        sound pressure output.

Test Bench:
    TbSpeakerImpedanceModel: Test bench for speaker impedance measurement.
    TbSpeakerSPLModel: Test bench for speaker sound pressure level measurement.

"""

from nasu.core import Block, Node, Pin
from nasu.ltspice import C, CCCS, ISRC, L, LTspice, R, VSRC
from nasu.ltspice_b_sources import BI, BV


def _add_sound_output(parent, sense, output, transfer, bands):
    """Connect a current-sensed, ground-referenced pressure output."""
    current_out = CCCS(parent, (sense.refdes, "1"))
    r_current = R(parent, "1")

    n_current = Node(parent, (current_out.m, r_current.p))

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

    sound_output = R(parent, "1")
    Node(parent, (sound.p, sound_output.p))
    Node(parent, (sound_output.m, output))
    Node(parent, (current_out.p, r_current.m, sound.m), "0")


class _ElectrothermalSpeakerBase(Block):
    """Shared electrothermal speaker model with 2-stage Cauer thermal network
    and approximate on-axis sound pressure output.
    """

    p1 = Pin("1", 1)
    p2 = Pin("2", 2)
    sound = Pin("SOUND", 3)

    DEFAULT_VALUES = {}
    DEFAULT_BANDS = ()
    DEFAULT_TRANSFER = "1"
    USE_AUX_RESONANCE = False

    def circuit(self, parameters=()):
        values = dict(self.DEFAULT_VALUES)
        if len(parameters) >= 1 and parameters[0]:
            values.update(parameters[0])

        bands = parameters[1] if len(parameters) >= 2 and parameters[1] else self.DEFAULT_BANDS
        transfer = parameters[2] if len(parameters) >= 3 and parameters[2] else self.DEFAULT_TRANSFER

        # Electrical and thermal component definitions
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

        # 2-stage Cauer thermal network connections
        Node(self, (n_th, power.m))
        Node(self, (r1_thermal.m, c_motor.p, r2_thermal.p))
        Node(self, (c_coil.m, c_motor.m, r2_thermal.m, ambient.p))
        Node(self, (power.p, ambient.m), "0")

        Node(self, (self.p1, sense.p))
        Node(self, (sense.m, r_coil.p))
        nin = Node(self, (r_coil.m,))

        # Electrical network connections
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

        if self.USE_AUX_RESONANCE:
            r_aux = R(self, values["Raux"])
            l_aux = L(self, values["Laux"])
            c_aux = C(self, values["Caux"])
            Node(self, (nout, r_aux.p, l_aux.p, c_aux.p))
            Node(self, (r_aux.m, l_aux.m, c_aux.m, self.p2))
        else:
            Node(self, (nout, self.p2))

        # Current-sensed sound pressure output connections
        _add_sound_output(self, sense, self.sound, transfer, bands)


class TweeterSpeakerNASU(_ElectrothermalSpeakerBase):
    """Electrothermal tweeter model with approximate on-axis sound pressure.

    Pin:
        p1: Positive electrical terminal.
        p2: Negative electrical terminal.
        sound: Ground-referenced sound pressure output in Pa (1 V = 1 Pa).

    p1/p2 are electrical terminals; sound is ground-referenced in Pa
    (1 V = 1 Pa). Its 1-ohm output requires a high-impedance load.
    The model is fitted to a typical 0-degree on-axis frequency response
    magnitude.
    """

    USE_AUX_RESONANCE = True

    DEFAULT_VALUES = {
        "Re": "5.4",
        "Lseries": "36u", "Lloss": "46u", "Rloss": "3.6",
        "Rmot": "3.1", "Lmot": "430u", "Cmot": "75u",
        "Raux": "1.35", "Laux": "105u", "Caux": "110u",
        "Alpha": "0.00385", "Tref": "25", "Tamb": "25",
        "Rth1": "4.5", "Rth2": "7.5",
        "Cth1": "0.35", "Cth2": "200",
    }

    DEFAULT_BANDS = (
        (300, 1.0, -4), (500, 1.0, -2),
        (1000, 1.0, -3), (1600, 3.0, 1),
        (3200, 5.0, -2), (4700, 5.0, -2),
        (5400, 5.0, 2), (7700, 5.0, 2),
        (8600, 5.0, -2), (12000, 5.0, 5),
        (17000, 5.0, 2), (20000, 5.0, -5),
    )

    DEFAULT_TRANSFER = (
        "1.65 * s*s/((s+3160)*(s+3140)) * "
        "(1+s/94200)/(1+s/31400)"
    )


class WooferSpeakerNASU(_ElectrothermalSpeakerBase):
    """Electrothermal woofer model with approximate on-axis sound pressure.

    Pin:
        p1: Positive electrical terminal.
        p2: Negative electrical terminal.
        sound: Ground-referenced sound pressure output in Pa (1 V = 1 Pa).

    p1/p2 are electrical terminals. sound is a ground-referenced pressure
    signal in Pa (1 V = 1 Pa), not a logarithmic SPL or a speaker terminal.
    Its 1-ohm output impedance allows unused outputs to share NASU's OPEN net;
    use a high-impedance load for the specified pressure scale.
    The linear small-signal model is fitted to a typical 0-degree on-axis
    frequency response magnitude; it does not reproduce measured phase, room
    or enclosure.
    """

    USE_AUX_RESONANCE = False

    # Nominal woofer electrical parameters combined with a 2-stage Cauer thermal network
    DEFAULT_VALUES = {
        "Re": "6.5", "Lseries": "170u", "Lloss": "39u",
        "Rloss": "14", "Rmot": "26", "Lmot": "64m",
        "Cmot": "270u", "Alpha": "0.00385", "Tref": "25",
        "Tamb": "25", "Rth1": "2.0", "Rth2": "3.5",
        "Cth1": "2.0", "Cth2": "800",
    }

    DEFAULT_BANDS = (
        (40, 3.0, 8.0), (100, 2.0, 8),
        (200, 1.0, 8), (400, 1.0, 1.39607),
        (700, 1.0, 5), (1100, 1.4, -2.934),
        (1500, 2.0, 16), (2200, 3.0, -3),
        (3000, 3, 5), (4800, 7.0, 12),
        (5100, 10.0, -5), (6700, 8.0, 9),
        (7800, 7.0, -5), (8500, 8.0, 11),
        (10100, 8.0, -4), (11000, 10.0, 7),
        (12000, 10.0, -8), (15000, 10.0, -7),
        (17000, 8.0, -12), (19500, 6, -7),
    )

    DEFAULT_TRANSFER = (
        "0.280 * s/(s+246) * "
        "(1+s/62800)/(1+s/628000)"
    )


class TbSpeakerImpedanceModel(LTspice):
    """Speaker impedance testbench for the tweeter and woofer models."""

    def circuit(self):
        # Use 1 A AC current sources so terminal voltage directly represents impedance (1 V = 1 ohm)
        tweeter_source = ISRC(self, "AC=1")
        tweeter = TweeterSpeakerNASU(self)
        woofer_source = ISRC(self, "AC=1")
        woofer = WooferSpeakerNASU(self)
        woofer_sound = R(self, "1G", "ROUT_WOOFER_SOUND")
        tweeter_sound = R(self, "1G", "ROUT_TWEETER_SOUND")

        gnd = Node(self, (tweeter_source.p, tweeter.p2), "0")
        Node(self, (gnd, woofer_source.p, woofer.p2))
        Node(self, (tweeter_source.m, tweeter.p1), "N_TWEETER_NASU")
        Node(self, (woofer_source.m, woofer.p1), "N_WOOFER_NASU")

        Node(self, (woofer_sound.p, woofer.sound))
        Node(self, (tweeter_sound.p, tweeter.sound))
        Node(self, (woofer_sound.m, tweeter_sound.m, gnd))

        self.add_list(".save V(N_TWEETER_NASU) V(N_WOOFER_NASU)")


class TbSpeakerSPLModel(LTspice):
    """Speaker SPL testbench for the tweeter and woofer models."""

    def circuit(self):
        tweeter_source = VSRC(self, "AC=2.83")
        tweeter = TweeterSpeakerNASU(self)
        woofer_source = VSRC(self, "AC=2.83")
        woofer = WooferSpeakerNASU(self)
        woofer_sound = R(self, "1G", "ROUT_WOOFER_SOUND")
        tweeter_sound = R(self, "1G", "ROUT_TWEETER_SOUND")

        gnd = Node(self, (tweeter_source.p, tweeter.p2), "0")
        Node(self, (gnd, woofer_source.p, woofer.p2))
        Node(self, (tweeter_source.m, tweeter.p1))
        Node(self, (woofer_source.m, woofer.p1))

        Node(self, (woofer_sound.p, woofer.sound), "N_WOOFER_SOUND")
        Node(self, (tweeter_sound.p, tweeter.sound), "N_TWEETER_SOUND")
        Node(self, (woofer_sound.m, tweeter_sound.m, gnd))

        self.add_list(".save V(N_WOOFER_SOUND) V(N_TWEETER_SOUND)")


if __name__ == "__main__":
    tb_impedance = TbSpeakerImpedanceModel()
    tb_impedance.name = "NASU Speaker Impedance Testbench"
    tb_impedance.ac("DEC", 200, "1", "20k")

    tb_spl = TbSpeakerSPLModel()
    tb_spl.name = "NASU Speaker SPL Testbench"
    tb_spl.ac("DEC", 200, "1", "20k")