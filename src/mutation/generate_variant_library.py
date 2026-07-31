"""Metadata-only interface for user-defined variant-library generation."""

from collections.abc import Mapping, Sequence

import pandas as pd


def generate_variant_library(positions: Mapping[str, Sequence[str]]) -> pd.DataFrame:
    """Generate a simple, metadata-only candidate table from allowed variants.

    Parameters
    ----------
    positions : mapping of str to sequence of str
        User-defined position labels mapped to allowed replacement labels. For
        example, ``{"site_001": ["A", "V"]}``. This function does not infer
        mutation sites, generate protein sequences, model structures, or claim
        a design outcome.

    Returns
    -------
    pandas.DataFrame
        A table with synthetic stable candidate IDs, position labels, and allowed
        replacement labels.

    Raises
    ------
    TypeError
        If ``positions`` is not a mapping.
    ValueError
        If a position label is empty or has no allowed replacements.

    Third-party dependencies
    ------------------------
    Requires pandas only. No ProteinMPNN, AlphaFold, or other design software is
    invoked by this metadata helper.
    """
    if not isinstance(positions, Mapping):
        raise TypeError("positions must be a mapping of position labels to replacements")
    rows: list[dict[str, str]] = []
    for position, replacements in positions.items():
        if not str(position).strip() or not replacements:
            raise ValueError("each position needs a non-empty label and replacements")
        for replacement in replacements:
            if not str(replacement).strip():
                raise ValueError("replacement labels must be non-empty")
            rows.append({"position": str(position), "replacement": str(replacement)})
    frame = pd.DataFrame(rows, columns=["position", "replacement"])
    frame.insert(0, "candidate_id", [f"candidate_{index:03d}" for index in range(1, len(frame) + 1)])
    return frame
