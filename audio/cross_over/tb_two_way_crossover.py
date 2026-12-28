"""tb_two_way_crossover.py: Verify 18dB/oct commercial LC crossover +
Zobel on real speaker models.
"""

from nasu.core import Block, Node, Pin, NC
from nasu.ltspice import C, L, LTspice, R, VSRC, ISRC, VCVS
from nasu_speaker_model import TweeterSpeakerNASU, WooferSpeakerNASU


class PassiveLcLpf3rd(Block):
    """3rd-order (18 dB/oct) passive LC low-pass filter (L - C - L)."""

    vin = Pin("VIN", 1)
    vout = Pin("VOUT", 2)
    gnd = Pin("GND", 3)

    def circuit(self, parameters):
        l1_val, c2_val, l3_val = parameters
        l1 = L(self, l1_val)
        c2 = C(self, c2_val)
        l3 = L(self, l3_val)

        Node(self, (self.vin, l1.p))
        Node(self, (l1.m, c2.p, l3.p))
        Node(self, (l3.m, self.vout))
        Node(self, (c2.m, self.gnd))


class PassiveLcHpf3rd(Block):
    """3rd-order (18 dB/oct) passive LC high-pass filter (C - L - C)."""

    vin = Pin("VIN", 1)
    vout = Pin("VOUT", 2)
    gnd = Pin("GND", 3)

    def circuit(self, parameters):
        c1_val, l2_val, c3_val = parameters
        c1 = C(self, c1_val)
        l2 = L(self, l2_val)
        c3 = C(self, c3_val)

        Node(self, (self.vin, c1.p))
        Node(self, (c1.m, l2.p, c3.p))
        Node(self, (c3.m, self.vout))
        Node(self, (l2.m, self.gnd))


class ZobelNetwork(Block):
    """Zobel impedance compensation network (series R + C in shunt)."""

    p1 = Pin("VIN", 1)
    p2 = Pin("VOUT", 2)

    def circuit(self, parameters):
        r_val, c_val = parameters
        r_z = R(self, r_val)
        c_z = C(self, c_val)

        Node(self, (self.p1, r_z.p))
        Node(self, (r_z.m, c_z.p))
        Node(self, (c_z.m, self.p2))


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


class PassiveLcLpfLr4(Block):
    """4th-order Linkwitz-Riley passive low-pass ladder for an 8-ohm load."""

    vin = Pin("VIN", 1)
    vout = Pin("VOUT", 2)
    gnd = Pin("GND", 3)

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


class PassiveLcHpfLr4(Block):
    """4th-order Linkwitz-Riley passive high-pass ladder for an 8-ohm load."""

    vin = Pin("VIN", 1)
    vout = Pin("VOUT", 2)
    gnd = Pin("GND", 3)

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


class TbCrossoverSPLComparison(LTspice):
    """Compare passive BT3 and LR4 crossover SPL using the same drivers."""

    name = "two_way_crossover_bt3_vs_lr4_spl"

    def circuit(self):
        v_in = VSRC(self, "AC 2.83", "VIN_SRC")
        crossover_bt3 = TwoWayCrossoverBt3(self)
        crossover_lr4 = TwoWayCrossoverLr4(self)

        tweeter_bt3 = TweeterSpeakerNASU(self)
        woofer_bt3 = WooferSpeakerNASU(self)
        tweeter_lr4 = TweeterSpeakerNASU(self)
        woofer_lr4 = WooferSpeakerNASU(self)

        gnd = Node(self, (v_in.m, crossover_bt3.gnd, crossover_lr4.gnd), "0")

        Node(self, (v_in.p, crossover_bt3.vin, crossover_lr4.vin))

        Node(self, (crossover_bt3.tweeter, tweeter_bt3.p1))
        Node(self, (crossover_bt3.woofer, woofer_bt3.p1))
        Node(self, (gnd, tweeter_bt3.p2, woofer_bt3.p2))

        Node(self, (crossover_lr4.tweeter, tweeter_lr4.p1))
        Node(self, (crossover_lr4.woofer, woofer_lr4.p1))
        Node(self, (gnd, tweeter_lr4.p2, woofer_lr4.p2))

        sound_nodes = {}
        for pin, name in [
            (tweeter_bt3.sound, "TWEETER_SOUND_BT3"),
            (woofer_bt3.sound, "WOOFER_SOUND_BT3"),
            (tweeter_lr4.sound, "TWEETER_SOUND_LR4"),
            (woofer_lr4.sound, "WOOFER_SOUND_LR4"),
        ]:
            load = R(self, "1G")
            sound_nodes[name] = Node(self, (pin, load.p), name)
            Node(self, (load.m, gnd))

        for suffix in ("BT3", "LR4"):
            summer = VCVS(self, "1Meg")
            r_tweeter = R(self, "100k")
            r_woofer = R(self, "100k")
            r_feedback = R(self, "100k")
            output_load = R(self, "1G")
            Node(self, (sound_nodes[f"TWEETER_SOUND_{suffix}"], r_tweeter.p))
            Node(self, (sound_nodes[f"WOOFER_SOUND_{suffix}"], r_woofer.p))
            Node(self, (summer.inm, r_tweeter.m, r_woofer.m, r_feedback.m))
            Node(self, (gnd, summer.inp, summer.m, output_load.m))
            mixout = Node(self, (summer.p, r_feedback.p), f"MIXOUT_{suffix}")
            Node(self, (mixout, output_load.p))

        self.add_list(
            ".save V(TWEETER_SOUND_BT3) V(WOOFER_SOUND_BT3) "
            "V(MIXOUT_BT3)"
        )
        self.add_list(
            ".save V(TWEETER_SOUND_LR4) V(WOOFER_SOUND_LR4) "
            "V(MIXOUT_LR4)"
        )


if __name__ == "__main__":

    tb = TbCrossoverImpedanceComparison()
    tb.ac("DEC", 200, "10", "20k")

    tb = TbCrossoverSPLComparison()
    tb.ac("DEC", 200, "10", "20k")


