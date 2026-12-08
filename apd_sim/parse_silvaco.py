"""
parse_silvaco.py
Standalone parser for Silvaco TCAD ASCII SSF 2.0 (.log, .str) and DeckBuild Extract (.dat) files.
Supports DC I-V, Optical I-V, Small-Signal Optical AC (ss.phot), C-V, and 2D/1D structure cutlines.
"""

from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation


# Verified Silvaco SSF 2.0 quantity IDs for .log files
SSF_LOG_QTY_MAP: Dict[int, str] = {
    40: "frequency",
    85: "source_photocurrent",   # sometimes 4010 depending on ATLAS version
    86: "available_photocurrent",
    87: "beam_intensity",
    91: "beam1_intensity",
    308: "wavelength",
    354: "angle",
    355: "photocurrent_probe",
    356: "dark_current_probe",
    4000: "beam1_power",
    4010: "source_photocurrent",
    4020: "available_photocurrent",
}

# Verified Silvaco SSF 2.0 nodal quantity IDs emitted by ATLAS 5.26.1.R in .str files
SSF_STR_QTY_MAP: Dict[int, str] = {
    1: "potential",
    2: "conduction_band",
    3: "valence_band",
    4: "qfn",
    5: "qfp",
    10: "doping",
    11: "donor",
    12: "acceptor",
    15: "electron_conc",
    16: "hole_conc",
    20: "efield_x",
    21: "efield_y",
    22: "efield",
    25: "e_mobility",
    26: "h_mobility",
    27: "e_velocity",
    28: "h_velocity",
    30: "recombination",
    31: "u_srh",
    32: "u_auger",
    33: "u_radiative",
    34: "impact_gen",
    35: "photogen",
    36: "opt_intens",
    37: "u_bbt",
    38: "u_trap",
    # ATLAS 5.26.1.R SSF 2.0 IDs verified against A_photo_21V_noimp.str
    69: "acceptor",
    71: "total_doping",
    72: "donor",
    78: "bandgap",
    79: "affinity",
    83: "conduction_band",
    101: "e_velocity",
    102: "h_velocity",
    103: "potential",
    106: "photogen",
    107: "e_mobility",
    108: "h_mobility",
    111: "electron_conc",
    112: "hole_conc",
    114: "valence_band",
    120: "efield",
    121: "efield_x",
    124: "impact_gen",
    143: "e_mobility_alt",
    145: "h_mobility_alt",
    149: "doping",
    208: "efield_y",
    210: "qfp",
    211: "qfn",
    501: "conduction_band",
    502: "valence_band",
    503: "qfn",
    504: "qfp",
    616: "recombination",
    617: "u_srh",
    619: "u_bbt",
    621: "u_auger",
}


def _decode_ssf_log_col(qid: int, electrodes: List[str]) -> str:
    """Decode Silvaco SSF .log quantity ID into a canonical column name."""
    if qid in SSF_LOG_QTY_MAP:
        return SSF_LOG_QTY_MAP[qid]

    # Electrode DC quantities:
    # 2..19 -> V(elec), 20..39 -> I(elec), 601..619 -> Int_V(elec)
    if 2 <= qid <= 19:
        idx = qid - 2
        ename = electrodes[idx] if idx < len(electrodes) else f"elec{idx+1}"
        return f"v_{ename}"
    if 20 <= qid <= 39:
        idx = qid - 20
        ename = electrodes[idx] if idx < len(electrodes) else f"elec{idx+1}"
        return f"i_{ename}"
    if 601 <= qid <= 619:
        idx = qid - 601
        ename = electrodes[idx] if idx < len(electrodes) else f"elec{idx+1}"
        return f"vint_{ename}"

    # Small-signal optical photocurrent (ss.phot):
    # 1010000 + idx -> Re(I_ac) on electrode idx
    # 1011000 + idx -> Im(I_ac) on electrode idx
    if 1010000 <= qid < 1011000:
        idx = qid - 1010000
        ename = electrodes[idx] if idx < len(electrodes) else f"elec{idx+1}"
        return f"re_iac_{ename}"
    if 1011000 <= qid < 1012000:
        idx = qid - 1011000
        ename = electrodes[idx] if idx < len(electrodes) else f"elec{idx+1}"
        return f"im_iac_{ename}"

    # Small-signal electrical admittance/capacitance:
    # 2000000 + a*1000 + b -> C(a, b) (verified from Q 2000001 "F/um")
    # 3000000 + a*1000 + b -> G(a, b) (verified from Q 3000001 "Mhos/um")
    if 2000000 <= qid < 3000000:
        rem = qid - 2000000
        a, b = divmod(rem, 1000)
        ea = electrodes[a] if a < len(electrodes) else f"e{a}"
        eb = electrodes[b] if b < len(electrodes) else f"e{b}"
        return f"c_{ea}_{eb}"
    if 3000000 <= qid < 4000000:
        rem = qid - 3000000
        a, b = divmod(rem, 1000)
        ea = electrodes[a] if a < len(electrodes) else f"e{a}"
        eb = electrodes[b] if b < len(electrodes) else f"e{b}"
        return f"g_{ea}_{eb}"

    return f"q_{qid}"


@dataclass
class SilvacoLog:
    electrodes: List[str]
    col_ids: List[int]
    col_names: List[str]
    data: np.ndarray

    def has(self, name: str) -> bool:
        return name in self.col_names

    def col(self, name: str) -> np.ndarray:
        idx = self.col_names.index(name)
        return self.data[:, idx]


def parse_log(filepath: str) -> SilvacoLog:
    """Parse a Silvaco SSF 2.0 ASCII .log file."""
    electrodes: List[str] = []
    col_ids: List[int] = []
    rows: List[List[float]] = []

    with open(filepath, "r", encoding="utf-8", errors="ignore") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("v "):
                continue
            if line.startswith("f "):
                tokens = shlex.split(line)
                # f <count> "name1" "name2" ...
                electrodes = tokens[2:]
            elif line.startswith("p "):
                parts = line.split()
                # p <ncols> <id1> <id2> ...
                col_ids = [int(x) for x in parts[2:]]
            elif line.startswith("d "):
                parts = line.split()[1:]
                if parts:
                    rows.append([float(x) for x in parts])

    if not col_ids or not rows:
        raise ValueError(f"Empty or invalid Silvaco log: {filepath}")

    col_names: List[str] = []
    seen: Dict[str, int] = {}
    for qid in col_ids:
        base = _decode_ssf_log_col(qid, electrodes)
        if base in seen:
            seen[base] += 1
            col_names.append(f"{base}_{seen[base]}")
        else:
            seen[base] = 0
            col_names.append(base)

    arr = np.asarray(rows, dtype=np.float64)
    if arr.shape[1] != len(col_names):
        raise ValueError(
            f"Column mismatch in {filepath}: header={len(col_names)}, data={arr.shape[1]}"
        )
    return SilvacoLog(electrodes=electrodes, col_ids=col_ids, col_names=col_names, data=arr)


def extract_iv(log_path: str, electrode: str = "anode") -> Tuple[np.ndarray, np.ndarray]:
    """Return (|V_reverse| in V, |I| in A) sorted by |V|."""
    lg = parse_log(log_path)
    v_key = f"v_{electrode}"
    i_key = f"i_{electrode}"
    if not lg.has(v_key) or not lg.has(i_key):
        # fallback to first voltage/current pair
        v_key = next(c for c in lg.col_names if c.startswith("v_"))
        i_key = next(c for c in lg.col_names if c.startswith("i_"))
    v = np.abs(lg.col(v_key))
    i = np.abs(lg.col(i_key))
    order = np.argsort(v)
    return v[order], i[order]


def extract_ac_phot(
    log_path: str, electrode: str = "anode"
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (freq_hz, mag_A, phase_deg) from ss.phot log."""
    lg = parse_log(log_path)
    freq = lg.col("frequency")
    re_key = f"re_iac_{electrode}"
    im_key = f"im_iac_{electrode}"
    if not lg.has(re_key) or not lg.has(im_key):
        re_key = next(c for c in lg.col_names if c.startswith("re_iac_"))
        im_key = next(c for c in lg.col_names if c.startswith("im_iac_"))
    re_val = lg.col(re_key)
    im_val = lg.col(im_key)
    mag = np.hypot(re_val, im_val)
    phase = np.degrees(np.arctan2(im_val, re_val))
    order = np.argsort(freq)
    return freq[order], mag[order], phase[order]


def extract_cv(
    log_path: str, elec_v: str = "anode", elec_other: str = "cathode"
) -> Tuple[np.ndarray, np.ndarray]:
    """Return (|V|, Capacitance in F) from 1 MHz AC C-V log."""
    lg = parse_log(log_path)
    v = np.abs(lg.col(f"v_{elec_v}"))
    c_key = f"c_{elec_v}_{elec_other}"
    if not lg.has(c_key):
        c_key = next(c for c in lg.col_names if c.startswith("c_") and elec_v != elec_other)
    cap = np.abs(lg.col(c_key))
    order = np.argsort(v)
    return v[order], cap[order]


def find_3db_bw(freqs_hz: np.ndarray, mag: np.ndarray, ref_hz: float = 1e8) -> float:
    """Compute -3 dB optical-to-electrical bandwidth in GHz (relative to ref_hz)."""
    if len(freqs_hz) < 2:
        return float("nan")
    mag_ref = float(np.interp(ref_hz, freqs_hz, mag))
    if mag_ref <= 0:
        return float("nan")
    resp_db = 20.0 * np.log10(np.maximum(mag, 1e-30) / mag_ref)
    for k in range(len(freqs_hz) - 1):
        if resp_db[k] >= -3.0 and resp_db[k + 1] < -3.0:
            # log-frequency linear interpolation
            f1, f2 = np.log10(freqs_hz[k]), np.log10(freqs_hz[k + 1])
            y1, y2 = resp_db[k], resp_db[k + 1]
            frac = (-3.0 - y1) / (y2 - y1)
            f3db = 10.0 ** (f1 + frac * (f2 - f1))
            return float(f3db / 1e9)
    return float(freqs_hz[-1] / 1e9) if resp_db[-1] >= -3.0 else float("nan")


def parse_dat(filepath: str) -> Tuple[np.ndarray, np.ndarray]:
    """Parse DeckBuild Extract / TonyPlot 2-column ASCII .dat file."""
    xs, ys = [], []
    with open(filepath, "r", encoding="utf-8", errors="ignore") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith('"'):
                continue
            parts = line.split()
            if len(parts) >= 2:
                try:
                    xs.append(float(parts[0]))
                    ys.append(float(parts[1]))
                except ValueError:
                    continue
    return np.asarray(xs, dtype=np.float64), np.asarray(ys, dtype=np.float64)


@dataclass
class SilvacoStructure:
    x: np.ndarray
    y: np.ndarray
    triangles: np.ndarray        # (M, 3) 0-based vertex indices
    tri_regions: np.ndarray      # (M,) 1-based region ID per triangle
    regions: Dict[int, str]      # region_id -> material name
    semicond_regions: List[int]
    fields: Dict[str, np.ndarray] = field(default_factory=dict)

    def get_field(self, name: str) -> Optional[np.ndarray]:
        if name in self.fields:
            return self.fields[name]
        # compute magnitude if ex/ey present
        if name == "efield" and "efield_x" in self.fields and "efield_y" in self.fields:
            return np.hypot(self.fields["efield_x"], self.fields["efield_y"])
        return None

    def cutline_horizontal(
        self, y_val: float, field_name: str = "efield",
        semiconductor_only: bool = True, n_pts: int = 300
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Extract 1D horizontal cutline (r in um, field value) at depth y_val."""
        vals = self.get_field(field_name)
        if vals is None:
            raise KeyError(f"Field '{field_name}' not found. Available: {list(self.fields)}")

        mask = (
            np.isin(self.tri_regions, self.semicond_regions)
            if semiconductor_only and self.semicond_regions
            else np.ones(len(self.triangles), dtype=bool)
        )
        tris = self.triangles[mask]
        if len(tris) == 0:
            raise ValueError("No matching triangles for horizontal cutline.")

        # Determine semiconductor x span near y_val
        near = np.abs(self.y[tris].mean(axis=1) - y_val) < 0.05
        if np.any(near):
            rmax = float(np.max(self.x[tris[near]]))
        else:
            rmax = float(np.max(self.x[tris]))

        tri_obj = Triangulation(self.x, self.y, tris)
        interp = LinearTriInterpolator(tri_obj, vals)
        xs = np.linspace(0.0, rmax, n_pts)
        ys = np.full_like(xs, y_val)
        zq = interp(xs, ys)
        valid = ~np.ma.getmaskarray(zq)
        return xs[valid], np.asarray(zq[valid], dtype=np.float64)

    def cutline_vertical(
        self, x_val: float, field_name: str,
        y_min: Optional[float] = None, y_max: Optional[float] = None, n_pts: int = 400
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Extract 1D vertical cutline (depth y in um, field value) at radius x_val."""
        vals = self.get_field(field_name)
        if vals is None:
            raise KeyError(f"Field '{field_name}' not found. Available: {list(self.fields)}")

        mask = (
            np.isin(self.tri_regions, self.semicond_regions)
            if self.semicond_regions
            else np.ones(len(self.triangles), dtype=bool)
        )
        tris = self.triangles[mask]
        y0 = float(np.min(self.y[tris])) if y_min is None else y_min
        y1 = float(np.max(self.y[tris])) if y_max is None else y_max

        tri_obj = Triangulation(self.x, self.y, tris)
        interp = LinearTriInterpolator(tri_obj, vals)
        ys = np.linspace(y0, y1, n_pts)
        xs = np.full_like(ys, x_val)
        zq = interp(xs, ys)
        valid = ~np.ma.getmaskarray(zq)
        return ys[valid], np.asarray(zq[valid], dtype=np.float64)


def parse_str(filepath: str) -> SilvacoStructure:
    """Parse a Silvaco SSF 2.0 ASCII .str structure file."""
    coords: List[Tuple[float, float]] = []
    node_ids: List[int] = []
    tris: List[Tuple[int, int, int]] = []
    tri_regs: List[int] = []
    regions: Dict[int, str] = {}
    sol_qids: List[int] = []
    sol_rows: Dict[int, List[float]] = {}
    # SSF 2.0 material names AND numeric material codes (2=Si3N4, 6=Aluminum, 91=electrode)
    insulators = {"si3n4", "sio2", "oxide", "nitride", "aluminum", "metal", "air", "vacuum", "2", "6", "91"}

    with open(filepath, "r", encoding="utf-8", errors="ignore") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("v "):
                continue
            tag = line[0]
            if tag == "c" and line[1:2] == " ":
                parts = line.split()
                # c <node_idx> <x> <y> [z]
                nid = int(parts[1])
                node_ids.append(nid)
                coords.append((float(parts[2]), float(parts[3])))
            elif tag == "t" and line[1:2] == " ":
                parts = line.split()
                # t <tri_idx> <region_id> <n1> <n2> <n3> ...
                reg = int(parts[2])
                n1, n2, n3 = int(parts[3]), int(parts[4]), int(parts[5])
                tris.append((n1, n2, n3))
                tri_regs.append(reg)
            elif tag == "r" and line[1:2] == " ":
                tokens = shlex.split(line)
                # r <reg_id> <mat_code> <mat_name> ...
                rid = int(tokens[1])
                mname = tokens[3] if len(tokens) > 3 else tokens[2]
                regions[rid] = mname
            elif tag == "s" and line[1:2] == " ":
                parts = line.split()
                sol_qids = [int(x) for x in parts[2:]]
            elif tag == "n" and line[1:2] == " ":
                parts = line.split()
                nid = int(parts[1])
                if len(parts) >= 2 + len(sol_qids):
                    row_vals = [float(x) for x in parts[2 : 2 + len(sol_qids)]]
                    # Interface nodes may appear multiple times (insulator vs semiconductor); prefer semiconductor
                    mat_tok = parts[2]
                    if nid not in sol_rows or mat_tok not in ("2", "6", "91"):
                        sol_rows[nid] = row_vals

    if not coords or not tris:
        raise ValueError(f"Could not parse mesh coordinates/triangles in {filepath}")

    # Map node IDs (often 1-based) to 0-based array indices
    id_to_idx = {nid: idx for idx, nid in enumerate(node_ids)}
    tri_arr = np.asarray(
        [[id_to_idx[a], id_to_idx[b], id_to_idx[c]] for a, b, c in tris],
        dtype=np.int32,
    )
    x = np.asarray([c[0] for c in coords], dtype=np.float64)
    y = np.asarray([c[1] for c in coords], dtype=np.float64)
    tri_reg_arr = np.asarray(tri_regs, dtype=np.int32)

    semicond_regs = [
        rid for rid, mat in regions.items() if mat.strip().lower() not in insulators
    ]

    fields: Dict[str, np.ndarray] = {}
    if sol_qids and sol_rows:
        # ATLAS 5.26.1.R emits 1-based 'c ' node IDs and 0-based 'n ' solution IDs
        offset = min(node_ids) - min(sol_rows.keys())
        mat_vals = np.zeros((len(coords), len(sol_qids)), dtype=np.float64)
        for nid, vals in sol_rows.items():
            idx = id_to_idx.get(nid + offset)
            if idx is not None and len(vals) == len(sol_qids):
                mat_vals[idx, :] = vals
        for k, qid in enumerate(sol_qids):
            fname = SSF_STR_QTY_MAP.get(qid, f"q_{qid}")
            fields[fname] = mat_vals[:, k]

    return SilvacoStructure(
        x=x,
        y=y,
        triangles=tri_arr,
        tri_regions=tri_reg_arr,
        regions=regions,
        semicond_regions=semicond_regs,
        fields=fields,
    )


def _run_unit_tests() -> None:
    """Self-test against Silvaco's bundled example .log files if present."""
    samples = [
        r"D:\sedatools\examples\deckbuild\4.2.2.R\optoelectronics\optoex02\optoex02.log",
        r"D:\sedatools\examples\deckbuild\4.2.2.R\optoelectronics\optoex04\optoex04.log",
        r"D:\sedatools\examples\deckbuild\4.2.2.R\bjt\bjtex01\bjtex01_2.log",
    ]
    for path in samples:
        if not os.path.exists(path):
            print(f"[SKIP] Missing sample: {path}")
            continue
        lg = parse_log(path)
        print(f"[OK] {os.path.basename(path)}: rows={len(lg.data)}, cols={lg.col_names}")
        if "optoex04" in path:
            f, mag, ph = extract_ac_phot(path, "anode")
            bw = find_3db_bw(f, mag, ref_hz=1e5)
            print(f"     optoex04 AC points={len(f)}, mag[0]={mag[0]:.3e} A, f_-3dB={bw:.3f} GHz")
        elif "optoex02" in path:
            p_opt = lg.col("beam1_power")
            i_an = np.abs(lg.col("i_anode"))
            print(f"     optoex02 P_opt range=[{p_opt.min():.3f}, {p_opt.max():.3f}], I_anode range=[{i_an.min():.3e}, {i_an.max():.3e}]")


if __name__ == "__main__":
    _run_unit_tests()
