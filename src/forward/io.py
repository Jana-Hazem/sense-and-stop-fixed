"""Load the shared forward operators without importing experiment runners."""
from pathlib import Path

import numpy as np
from scipy.sparse import load_npz


def load_A(path):
    return load_npz(Path(path)).tocsr()


def load_hrows(path, n_sources):
    """Return (row_lookup, format) for bipolar or monopolar lead fields.

    Bipolar files are preferred. When only the monopolar ``H`` matrix exists,
    channel rows are formed as first-electrode minus second-electrode rows.
    """
    z = np.load(Path(path), allow_pickle=True)
    if "H_bip" in z.files:
        H = np.asarray(z["H_bip"], dtype=float)
        channels = [str(x) for x in z["channels"]]
        if H.shape != (len(channels), n_sources):
            raise ValueError(f"H_bip shape {H.shape} does not match channels/sources")
        lookup = {name: H[i] for i, name in enumerate(channels)}
        return lookup.get, "bipolar"
    if "H" not in z.files or "channels" not in z.files:
        raise ValueError(f"{path} contains neither H_bip nor a monopolar H/channels pair")
    H = np.asarray(z["H"], dtype=float)
    electrodes = [str(x) for x in z["channels"]]
    if H.shape != (len(electrodes), n_sources):
        raise ValueError(f"H shape {H.shape} does not match electrodes/sources")
    lookup = {name.casefold(): H[i] for i, name in enumerate(electrodes)}

    def row(channel):
        if channel in lookup:
            return lookup[channel]
        bits = channel.split("-")
        if len(bits) != 2 or bits[0].casefold() not in lookup or bits[1].casefold() not in lookup:
            raise KeyError(channel)
        return lookup[bits[0].casefold()] - lookup[bits[1].casefold()]

    return row, "monopolar-derived-bipolar"
