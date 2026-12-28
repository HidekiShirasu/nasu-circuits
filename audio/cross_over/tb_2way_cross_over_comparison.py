"""tb_2way_cross_over_comparison.py: Testbench for 2-way cross-over comparison.
"""

from nasu.core import Block, Node, Pin, NC
from nasu.ltspice import LTspice, R, VSRC, VCVS, CCVS
from nasu.ltspice_b_sources import BV
from nasu_speaker_model import TweeterSpeakerNASU, WooferSpeakerNASU
from tb_two_way_crossover import TwoWayCrossoverBt3, TwoWayCrossoverLr4

class TwoWayCrossoverBt3WithSpeakers(Block):
    """Simulate 2-way Impedance with 3rd order butterworth filters and
    woofer Zobel."""

    p_in = Pin("IN", 1)
    p_tweeter = Pin("TWEETER", 2)
    p_woofer = Pin("WOOFER", 3)
    p_tweeter_sound = Pin("TWEETER_SOUND", 4)
    p_woofer_sound = Pin("WOOFER_SOUND", 5)
    p_mixout = Pin("MIX_OUT", 6)
    gnd = Pin("GND", 7)

    p_cmeas_t = Pin("CMEAS_T", 8) #current measurement for tweeter
    p_cmeas_w = Pin("CMEAS_W", 9) #current measurement for woofer

    def circuit(self, parameters=()):

        td = parameters[0].get("td", 1e-9)

        tweeter = TweeterSpeakerNASU(self)
        woofer = WooferSpeakerNASU(self)
        r_tw_spl = R(self, "1G", "R_TW_SPL")
        r_wf_spl = R(self, "1G", "R_WF_SPL")

        sum = VCVS(self, "1Meg")
        rsum_t = R(self, "100k")
        rsum_w = R(self, "100k")
        rsum_fb = R(self, "100k")
        rsum_l = R(self, "1G")

        cmeas_v_t = VSRC(self, "0")
        cmeas_v_w = VSRC(self, "0")

        cmeas_t = CCVS(self, f"{cmeas_v_t} 1")
        cmeas_w = CCVS(self, f"{cmeas_v_w} 1")

        cross_over = TwoWayCrossoverBt3(self)

        gnd = Node(self, (self.gnd, r_tw_spl.m, r_wf_spl.m), "0")
        Node(self, (gnd, cmeas_t.m, cmeas_w.m))

        Node(self, (self.p_in, cross_over.vin))
        Node(self, (cross_over.tweeter, cmeas_v_t.p), "N_TW_Z")
        Node(self, (cross_over.woofer, cmeas_v_w.p), "N_WF_Z")
        n_tw_z = Node(self, (cmeas_v_t.m, tweeter.p1))
        n_wf_z = Node(self, (cmeas_v_w.m, woofer.p1))

        Node(self, (gnd, tweeter.p2, woofer.p2, cross_over.gnd))

        # sound node
        n_tw_spl = Node(self, (tweeter.sound, r_tw_spl.p))
        n_wf_spl = Node(self, (woofer.sound, r_wf_spl.p))
        Node(self, (gnd, r_tw_spl.m, r_wf_spl.m))

        dly = BV(self, ("V({0})", [n_tw_spl], {"laplace": f"exp(-s*{td})", "window": "0.5", "nfft": "131072"}))
        Node(self, (dly.m, gnd))

        Node(self, (dly.p, rsum_t.p))
        Node(self, (n_wf_spl, rsum_w.p))
        Node(self, (sum.inm, rsum_t.m, rsum_w.m, rsum_fb.m))
        nout = Node(self, (sum.p, rsum_fb.p), 'MIX_OUT')
        Node(self, (gnd, sum.inp, sum.m))

        #output load
        Node(self, (nout, rsum_l.p))
        Node(self, (gnd, rsum_l.m))

        # connect block pins to nodes
        Node(self, (self.p_tweeter, n_tw_z))
        Node(self, (self.p_woofer, n_wf_z))
        Node(self, (self.p_tweeter_sound, n_tw_spl))
        Node(self, (self.p_woofer_sound, n_wf_spl))
        Node(self, (self.p_mixout, nout))
        Node(self, (self.gnd, gnd))
        Node(self, (self.p_cmeas_t, cmeas_t.p))
        Node(self, (self.p_cmeas_w, cmeas_w.p))


class TwoWayCrossoverLr4WithSpeakers(Block):
    """Simulate 2-way Impedance with Linkwitz-Riley filters and woofer Zobel."""

    p_in = Pin("IN", 1)
    p_tweeter = Pin("TWEETER", 2)
    p_woofer = Pin("WOOFER", 3)
    p_tweeter_sound = Pin("TWEETER_SOUND", 4)
    p_woofer_sound = Pin("WOOFER_SOUND", 5)
    p_mixout = Pin("MIX_OUT", 6)
    gnd = Pin("GND", 7)

    p_cmeas_t = Pin("CMEAS_T", 8) #current measurement for tweeter
    p_cmeas_w = Pin("CMEAS_W", 9) #current measurement for woofer

    def circuit(self, parameters=()):

        td = parameters[0].get("td", 1e-9)

        tweeter = TweeterSpeakerNASU(self)
        woofer = WooferSpeakerNASU(self)
        r_tw_spl = R(self, "1G", "R_TW_SPL")
        r_wf_spl = R(self, "1G", "R_WF_SPL")

        sum = VCVS(self, "1Meg")
        rsum_t = R(self, "100k")
        rsum_w = R(self, "100k")
        rsum_fb = R(self, "100k")
        rsum_l = R(self, "1G")

        cmeas_v_t = VSRC(self, "0")
        cmeas_v_w = VSRC(self, "0")

        cmeas_t = CCVS(self, f"{cmeas_v_t} 1")
        cmeas_w = CCVS(self, f"{cmeas_v_w} 1")

        cross_over = TwoWayCrossoverLr4(self)

        gnd = Node(self, (self.gnd, r_tw_spl.m, r_wf_spl.m), "0")
        Node(self, (gnd, cmeas_t.m, cmeas_w.m))

        Node(self, (self.p_in, cross_over.vin))
        Node(self, (cross_over.tweeter, cmeas_v_t.p), "N_TW_Z")
        Node(self, (cross_over.woofer, cmeas_v_w.p), "N_WF_Z")
        n_tw_z = Node(self, (cmeas_v_t.m, tweeter.p1))
        n_wf_z = Node(self, (cmeas_v_w.m, woofer.p1))

        Node(self, (gnd, tweeter.p2, woofer.p2, cross_over.gnd))

        # sound node
        n_tw_spl = Node(self, (tweeter.sound, r_tw_spl.p))
        n_wf_spl = Node(self, (woofer.sound, r_wf_spl.p))
        Node(self, (gnd, r_tw_spl.m, r_wf_spl.m))

        dly = BV(self, ("V({0})", [n_tw_spl], {"laplace": f"exp(-s*{td})", "window": "0.5", "nfft": "131072"}))
        Node(self, (dly.m, gnd))

        Node(self, (dly.p, rsum_t.p))
        Node(self, (n_wf_spl, rsum_w.p))
        Node(self, (sum.inm, rsum_t.m, rsum_w.m, rsum_fb.m))
        nout = Node(self, (sum.p, rsum_fb.p), 'MIX_OUT')
        Node(self, (gnd, sum.inp, sum.m))

        #output load
        Node(self, (nout, rsum_l.p))
        Node(self, (gnd, rsum_l.m))

        # connect block pins to nodes
        Node(self, (self.p_tweeter, n_tw_z))
        Node(self, (self.p_woofer, n_wf_z))
        Node(self, (self.p_tweeter_sound, n_tw_spl))
        Node(self, (self.p_woofer_sound, n_wf_spl))
        Node(self, (self.p_mixout, nout))
        Node(self, (self.gnd, gnd))
        Node(self, (self.p_cmeas_t, cmeas_t.p))
        Node(self, (self.p_cmeas_w, cmeas_w.p))



class TbComparisonSPL(LTspice):
    """Compare the improved and original 2-way cross over circuits.
    Simulate SPL (dBSPL at 2.83 Vrms)
    Output voltage is 1V = 1Pa, Plot V(out)/20u to get dBSPL.
    """

    def circuit(self):
        tb_bt3 = TwoWayCrossoverBt3WithSpeakers(self, {"td": "{td}"})
        tb_lr4 = TwoWayCrossoverLr4WithSpeakers(self, {"td": "{td}"})

        vin_bt3 = VSRC(self, "AC 2.83")
        vin_lr4 = VSRC(self, "AC 2.83")

        ngnd = Node(self, (tb_bt3.gnd, tb_lr4.gnd), '0')

        Node(self, (vin_bt3.p, tb_bt3.p_in))
        Node(self, (vin_bt3.m, ngnd))
        Node(self, (vin_lr4.p, tb_lr4.p_in))
        Node(self, (vin_lr4.m, ngnd))

        # connect monitor nodes to load resistors
        for pin, name in [
            [tb_bt3.p_tweeter_sound, 'TWEETER_SOUND_BT3'],
            [tb_bt3.p_woofer_sound, 'WOOFER_SOUND_BT3'],
            [tb_bt3.p_mixout, 'MIXOUT_BT3'],
            [tb_lr4.p_tweeter_sound, 'TWEETER_SOUND_LR4'],
            [tb_lr4.p_woofer_sound, 'WOOFER_SOUND_LR4'],
            [tb_lr4.p_mixout, 'MIXOUT_LR4'],
        ]:
            rl = R(self, "1G")
            Node(self, (pin, rl.p), name)
            Node(self, (rl.m, ngnd))

        NC(tb_bt3.p_tweeter, tb_bt3.p_woofer, tb_bt3.p_cmeas_t, tb_bt3.p_cmeas_w)
        NC(tb_lr4.p_tweeter, tb_lr4.p_woofer, tb_lr4.p_cmeas_t, tb_lr4.p_cmeas_w)

        self.add_list(".param td = 100u")
        self.add_list(".step param td 0 800u 5u")
        self.add_list(".save V(TWEETER_SOUND_BT3) V(WOOFER_SOUND_BT3)")
        self.add_list(".save V(MIXOUT_BT3)")
        self.add_list(".save V(TWEETER_SOUND_LR4) V(WOOFER_SOUND_LR4)")
        self.add_list(".save V(MIXOUT_LR4)")


if __name__ == "__main__":
    tb = TbComparisonSPL()
    tb.name = "Cross_Over_Comparison_SPL"
    tb.ac("DEC", 200, "10", "20k")


