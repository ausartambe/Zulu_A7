"""End-to-end wetting of every two-pad 0201/0402 part on the exported Gerbers (copper inside each pad's mask opening,
in pad areas), as the release review measured it. Prints the parts whose two ends differ by 0.15 pad areas or more.
python -B neck_wet.py [gerber dir]  (default: the Altium output folder).

measure() is also the assembly generator's gate (generate_pcbway_assembly.check_unequal_0201): the 0201 parts it finds
at 0.20 pad areas or more must be exactly UNEQUAL_0201, the list the assembly notes name.
2026-12-25 neck check (COP-1 / N1 / PKG-1): the first wet_gerber.parse() dropped every 0.20 mm draw, so this script
reported R113 at 0.23 (really 0.12) and missed C123 (0.22); fixed in wet_gerber.parse()."""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wet_gerber as wet          # noqa: E402
import neck_plan as NP            # noqa: E402
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
GERBERS = os.path.join(ROOT, "Asar_feather.PrjPcb", "Project Outputs for asar_feather")
CUT = 0.20                         # pad areas: the assembly notes' "also exposed" threshold


def packages(bom_rows):
    """{designator: '0201' | '0402'} from BOM rows (PCBWay columns Designator, Package/Footprint)."""
    pk = {}
    for r in bom_rows:
        for k in ("0201", "0402"):
            if k in r["Package/Footprint"]:
                for x in r["Designator"].split(","):
                    pk[x.strip()] = k
    return pk


def measure(gerber_dir, B, pk):
    """[(imbalance, ref, package, side, [pad 1, pad 2])], largest first; values in pad areas, not rounded (fix check
    T4: rounding each pad before subtracting moved the 0.20 cut by up to 0.01; round only for printing).
    Every part of pk must be measured: a part without exactly two pads on one side, or a pad without exactly one mask
    flash at its centre, stops the measure (fix check T1: such parts were left out without a word)."""
    res = []
    for side, cu_ext, mk_ext in (("Bottom", "GBL", "GBS"), ("Top", "GTL", "GTS")):
        cu = [p + (wet.bbox(p),) for p in wet.parse(os.path.join(gerber_dir, "asar_feather." + cu_ext))]
        mk = [p for p in wet.parse(os.path.join(gerber_dir, "asar_feather." + mk_ext)) if p[0] == "flash"]
        for ref in sorted(pk):
            pads = [q for q in B["pads"] if q["ref"] == ref and q["layer"] == side]
            if not pads:
                continue
            if len(pads) != 2:
                raise ValueError("%s: %d pads on %s, expected 2" % (ref, len(pads), side))
            vals = []
            for p in sorted(pads, key=lambda q: q["pad"]):
                o = [f for f in mk if abs(f[3] - p["x"]) < 0.005 and abs(f[4] - p["y"]) < 0.005]
                if len(o) != 1:
                    raise ValueError("%s-%s: %d mask flashes at its centre on %s, expected 1 (stale Gerbers?)"
                                     % (ref, p["pad"], len(o), mk_ext))
                sh, par = o[0][2]
                if sh not in ("R", "C"):
                    raise ValueError("%s-%s: mask opening of shape %s" % (ref, p["pad"], sh))
                w, h = (par[0], par[1]) if len(par) > 1 else (par[0], par[0])
                img = wet.render(cu, p["x"] - w / 2, p["y"] - h / 2, p["x"] + w / 2, p["y"] + h / 2)
                sx, sy, _ = p["size"][side]
                vals.append(float(img.mean()) * w * h / (sx * sy))
            res.append((abs(vals[0] - vals[1]), ref, pk[ref], side, vals))
    got = {r[1] for r in res}
    if got != set(pk):
        raise ValueError("parts not measured: %s" % sorted(set(pk) - got))
    res.sort(reverse=True)
    return res


def unequal(res, package="0201", cut=CUT):
    return sorted(r[1] for r in res if r[0] >= cut and r[2] == package)


if __name__ == "__main__":
    import package_fabrication_release as R  # noqa: E402
    d = sys.argv[1] if len(sys.argv) > 1 else GERBERS
    B = NP.ff.read_board(R.PCB)
    bom = list(csv.DictReader(open(os.path.join(ROOT, "assembly", "Asar_Feather_Rev4_PCBWay_BOM.csv"),
                                   encoding="utf-8-sig")))
    res = measure(d, B, packages(bom))
    for r in res:
        if r[0] >= 0.15:
            print("%.2f %-5s %s %-6s pads 1,2 = [%.2f, %.2f]" % (r[0], r[1], r[2], r[3], r[4][0], r[4][1]))
    print("parts measured:", len(res), "; %.2f or more:" % CUT, sum(r[0] >= CUT for r in res))
