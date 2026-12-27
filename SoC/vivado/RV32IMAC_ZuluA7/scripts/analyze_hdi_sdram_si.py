#!/usr/bin/env python3
"""Run isolated-net SDRAM IBIS simulations for the original Zulu HDI board."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ZULU = Path(__file__).resolve().parents[4]
SI = ZULU / "Zulu_A7_no_pmod" / "Rev_4" / "si"
sys.path.insert(0, str(SI / "spice"))

import bus_sim as bus
import ds181_check as limits
import ibis2spice as ibis

PCB = (ZULU / "Zulu_Altium_VS_Code_HDI_Optimized" / "Imported zulu_a7.PrjPcb" /
       "zulu_a7_hdi_optimized.PcbDoc")
PCB_SHA256 = "f97d0f4d6fb9439addf64bd6da2620e2bf3d35228e0cc4b053859f38bdb5e64b"
MODEL_SHA256 = "25b16cabd0d7c95bcc2586525d071f905f59f9180050c13aa8a866827b5bfd27"
FPGA_IBIS = SI / "vivado" / "zulu_a7_no_pmod_u1.ibs"
SDRAM_IBIS = (ZULU / "Asar_feather" / "Rev_2" / "si" / "ibis" /
              "Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def transition_times(time: np.ndarray, voltage: np.ndarray) -> tuple[float, float]:
    rising, falling = [], []
    for (start, direction), end in zip(bus.EDGES, [e[0] for e in bus.EDGES[1:]] + [bus.T_END]):
        mask = (time >= start) & (time < end)
        t, v = time[mask], voltage[mask]
        if direction == "rise":
            first, second = np.flatnonzero(v >= 0.8), np.flatnonzero(v >= 2.0)
        else:
            first, second = np.flatnonzero(v <= 2.0), np.flatnonzero(v <= 0.8)
        if not len(first) or not len(second) or second[0] < first[0]:
            raise RuntimeError(f"No valid {direction} threshold crossings")
        elapsed = float((t[second[0]] - t[first[0]]) * 1e9)
        (rising if direction == "rise" else falling).append(elapsed)
    return max(rising), max(falling)


def excursion_times(time: np.ndarray, voltage: np.ndarray, rail: float) -> tuple[float, float]:
    steps = np.diff(time, append=time[-1])
    under, over = [], []
    for (start, _), end in zip(bus.EDGES, [e[0] for e in bus.EDGES[1:]] + [bus.T_END]):
        window = (time >= start) & (time < end)
        under.append(float(steps[window & (voltage < -0.3)].sum() * 1e9))
        over.append(float(steps[window & (voltage > rail + 0.3)].sum() * 1e9))
    return max(under), max(over)


def ds181_ball_budget(time: np.ndarray, voltage: np.ndarray, rail: float,
                      ui_ns: float) -> tuple[float | None, bool]:
    worst = 0.0
    for edge in limits.windows(time, voltage, rail):
        for peak, duration, table in (
            (edge["peak_over"], edge["t_over_ns"], limits.OVER),
            (edge["peak_under"], edge["t_under_ns"], limits.UNDER),
        ):
            if peak <= 0.20:
                continue
            allowed = limits.allowed(table, peak)
            if not allowed:
                return None, True
            worst = max(worst, duration / ui_ns * 100.0 / allowed)
    return worst, worst > 1.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Aligned original-board routing extraction")
    parser.add_argument("output", type=Path, help="New results JSON; will not be overwritten")
    parser.add_argument("--nets", help="Comma-separated net names; default: all SDRAM nets")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"output already exists: {args.output}")
    if sha256(PCB) != PCB_SHA256:
        parser.error("PCB has changed; re-extract and independently validate the routing model")
    if sha256(args.model) != MODEL_SHA256:
        parser.error("routing model does not match the independently checked PCB extraction")
    model = json.loads(args.model.read_text(encoding="utf-8"))
    nets = args.nets.split(",") if args.nets else bus.NETS
    if not nets or any(net not in bus.NETS for net in nets):
        parser.error("unknown SDRAM net")

    bus.STACK = "fab"
    bus.F.FAB.update(pp_out=0.1016, pp_in_top=0.0714, cu_out=0.036,
                     cu_sig=0.015, er_pp_out=4.32)
    fpga, sdram = ibis.Ibis(str(FPGA_IBIS)), ibis.Ibis(str(SDRAM_IBIS))
    cases = []
    for net in nets:
        directions = ("write", "read") if net.startswith("D") and net[1:].isdigit() else ("write",)
        for direction in directions:
            for corner in ("typ", "max", "min"):
                ui_ns = 10.0 if net == "SDRAM-CLK" else 20.0
                bus.EDGES = [((1 + i * ui_ns) * 1e-9, "rise" if i % 2 == 0 else "fall")
                             for i in range(4)]
                bus.T_END = (2 + 4 * ui_ns) * 1e-9
                limits.EDGES = [edge[0] for edge in bus.EDGES] + [bus.T_END]
                t, die, _, pin, _, _, driver, route = bus.simulate(
                    model, net, direction, corner, fpga, sdram)
                if not route["connected"]:
                    raise RuntimeError(f"{net}: FPGA and SDRAM are disconnected")
                tr, tf = transition_times(t, pin)
                under, over = excursion_times(t, pin, bus.VRAIL[corner])
                ringback = bus.measure(t, pin, bus.VRAIL[corner])["ringback_into_band"]
                mask = t >= bus.EDGES[0][0]
                measurements = {
                    "net": net, "direction": direction, "corner": corner,
                    "rail_v": bus.VRAIL[corner], "driver_model": driver.name,
                    "ui_ns": ui_ns, "fpga_pin": route["u1_pin"],
                    "sdram_pin": route["u3_pin"], "track_length_mm": route["len_mm"],
                    "track_flight_ps": route["delay_ps"], "vias": route["vias"],
                    "receiver_pin_min_v": float(pin[mask].min()),
                    "receiver_pin_max_v": float(pin[mask].max()),
                    "receiver_die_min_v": float(die[mask].min()),
                    "receiver_die_max_v": float(die[mask].max()),
                    "receiver_pin_rise_0p8_to_2p0_ns": tr,
                    "receiver_pin_fall_2p0_to_0p8_ns": tf,
                    "receiver_pin_max_under_minus_0p3_v_ns_per_edge": under,
                    "receiver_pin_max_over_rail_plus_0p3_v_ns_per_edge": over,
                    "receiver_pin_ringback_into_threshold_band_v": ringback,
                }
                if direction == "read":
                    ratio, exceeds = ds181_ball_budget(t, pin, bus.VRAIL[corner], ui_ns)
                    measurements.update(ds181_conservative_ball_ratio=ratio,
                                        ds181_conservative_ball_exceeds=exceeds)
                cases.append(measurements)
                print(f"{net:10} {direction:5} {corner:3} "
                      f"pin {measurements['receiver_pin_min_v']:.3f}.."
                      f"{measurements['receiver_pin_max_v']:.3f} V "
                      f"slew {tr:.3f}/{tf:.3f} ns", flush=True)

    result = {
        "board_sha256": PCB_SHA256, "model_sha256": sha256(args.model),
        "fpga_ibis_sha256": sha256(FPGA_IBIS), "sdram_ibis_sha256": sha256(SDRAM_IBIS),
        "scope": "Isolated nets, ideal planes; no crosstalk, SSN or physical measurements.",
        "cases": cases,
    }
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write("\n")
    print(f"Wrote {len(cases)} cases to {args.output}")


if __name__ == "__main__":
    main()
