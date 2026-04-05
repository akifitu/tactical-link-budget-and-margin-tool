# Mission Scenario: Trans-Ridge Infantry Communications

## Mission Context

**Scenario:** A radio operator attached to Alpha Company, 2nd Infantry Battalion,
must plan and validate a tactical communications link between two infantry units
operating on opposite sides of a mountainous ridge in the Carpathian highlands.

**Operational Requirement:** Before first-light movement across the ridge,
the radio operator must verify that voice communications and low-rate
SITAWARE position reports can be maintained continuously across the obstacle.
Loss of communications during crossing is unacceptable — the link must be
established and verified before the order to move is given.

---

## Scenario Parameters

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Link distance | 8 km | Measured over terrain (not straight-line) |
| Frequency | 400 MHz (UHF) | Best diffraction around terrain obstacles |
| Tx power | 37 dBm (5 W) | Harris AN/PRC-152A manpack radio |
| Tx/Rx antenna gain | 3 dBi | Manpack whip; terrain limits pointing options |
| Bandwidth | 25 kHz | SINCGARS-compatible narrowband voice channel |
| Terrain loss | 12 dB | Knife-edge diffraction over intervening 400 m ridge |
| Required SNR | 10.5 dB | BPSK voice waveform at BER ≤ 1×10⁻⁶ |
| Required margin | 6 dB | Field operations minimum (SR-007) |
| Fade margin | 6 dB | Mountain terrain: atmospheric layering, terrain bounce |

---

## Link Budget Analysis

The link budget for this scenario is computed using the standard RF chain:

```
EIRP = P_tx + G_tx - L_cable
     = 37.0 + 3.0 - 0.5
     = 39.5 dBm

FSPL = 20·log10(8.0) + 20·log10(400) + 32.44
     = 18.06 + 52.04 + 32.44
     = 102.54 dB

Rx Power = EIRP + G_rx - FSPL - L_cable_rx - L_misc
         = 39.5 + 3.0 - 102.54 - 0.5 - 12.0
         = -72.54 dBm

Noise Floor = kTB + NF
            = -228.6 + 24.62 + 43.98 + 7.0 + 30   [kHz bandwidth]
            ≈ -123.0 dBm

SNR = Rx Power - Noise Floor
    = -72.54 - (-123.0)
    = 50.46 dB

Link Margin = SNR - SNR_required - Fade_margin
            = 50.46 - 10.5 - 6.0
            = 33.96 dB
```

**Verdict: PASS** (margin 33.96 dB >> 6 dB threshold)

The extremely narrow bandwidth (25 kHz) is the key factor that enables this link
to pass despite the high terrain loss. The narrowband channel provides a very
low noise floor (≈ −123 dBm), which dominates the link margin calculation.

---

## Design Trade-off Analysis

### Why 400 MHz?

Lower frequencies diffract more effectively around terrain obstacles.
The diffraction geometry for a knife-edge obstacle follows the Fresnel zone
theory. At 400 MHz, the first Fresnel zone radius at the ridge midpoint (4 km
from each end) is approximately:

```
r1 = sqrt(λ · d1 · d2 / (d1 + d2))
   = sqrt(0.75 m × 4000 m × 4000 m / 8000 m)
   = sqrt(1500)
   ≈ 38.7 m
```

A ridge that clears the first Fresnel zone by only a small margin at 400 MHz
would block a VHF (150 MHz) or UHF (900 MHz) link far more severely.

### Why Narrowband?

The 25 kHz SINCGARS channel provides a thermal noise floor of approximately
−123 dBm at 290 K with a 7 dB noise figure. Widening the channel to 1 MHz
(tactical data) would raise the noise floor by 16 dB, reducing margin
from ~34 dB to ~18 dB — still passing, but with less reserve.

### What if the Link Failed?

If the link margin had been insufficient (< 6 dB), the radio operator would
apply the following priority-ordered mitigations:

**Priority 1: Reposition to ridge crest (highest impact)**
- Eliminates the 12 dB terrain diffraction loss entirely
- Transforms a blocked path into a line-of-sight link
- Does not require any equipment change
- Tactical constraint: ridge crest may be an exposed position

**Priority 2: Deploy a ridge-crest relay**
- Place a small repeater or retransmitter on the ridge
- Splits the 8 km path into two 4 km sub-horizon links
- Each 4 km sub-link has FSPL = 96.5 dB vs 102.5 dB for 8 km
- Eliminates terrain loss on each segment
- Net improvement: ~18 dB

**Priority 3: Increase antenna gain**
- Replace 3 dBi whip with 6 dBi Yagi on a short mast
- Adds 3 dBi at both ends = 6 dB improvement
- Requires mast erection time (5–10 minutes per end)

**Priority 4: Increase transmit power**
- Escalate to 10 W radio (Harris AN/PRC-117G): +3 dB
- Subject to EMCON policy and radio availability

**Priority 5: HF sky-wave backup**
- HF 3–30 MHz sky-wave propagation as a non-line-of-sight backup
- Range: hundreds to thousands of km at appropriate frequencies
- Trade-off: lower data rate, sky-wave propagation variability

---

## Comparison: All Three Tactical Scenarios

| Scenario | Freq | Distance | Terrain Loss | Expected Verdict |
|----------|------|----------|-------------|-----------------|
| Urban | 2.4 GHz | 2 km | 3 dB (clutter) | Depends on margin |
| Rural | 900 MHz | 15 km | 2 dB (low obstruction) | PASS (high power, good gain) |
| Mountainous | 400 MHz | 8 km | 12 dB (knife-edge) | PASS (narrowband advantage) |

The tool computes all three scenarios and presents them in a comparative
HTML report. See `results/sample_report.html` for the pre-generated output.

---

## Systems Engineering Traceability

This mission scenario is the operational basis for:

| Requirement | Derivation |
|-------------|-----------|
| SN-001 (Link Feasibility Assessment) | Radio operator needs go/no-go before movement |
| SN-004 (Design Recommendations) | Operator not an RF engineer; needs guidance |
| SR-007 (Pass/Fail at 6 dB) | 6 dB is the field operations minimum margin |
| SR-008 (Recommendations Engine) | Must guide operator to corrective action |
| SUB-005 (Recommendation Rules) | Tiered guidance based on margin deficit magnitude |

---

## References

1. ITU-R P.526-15: Propagation by diffraction
2. Rappaport, T.S.: Wireless Communications: Principles and Practice, 2nd Ed.
3. MIL-STD-188-110C: Interoperability and Performance Standards for Data Modems
4. FM 6-02.53: Tactical Radio Operations (U.S. Army)
5. Harris Corporation: AN/PRC-152A Technical Manual
