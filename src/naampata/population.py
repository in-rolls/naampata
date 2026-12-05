"""Query the Bihar surname counts used by Naampata."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import TYPE_CHECKING

import pyarrow as pa
import pyarrow.dataset as ds

if TYPE_CHECKING:
    from collections.abc import Mapping

_LEVELS = {
    "state": (),
    "district": ("district",),
    "block": ("district", "block"),
    "panchayat": ("district", "block", "panchayat"),
    "locality": ("district", "block", "panchayat", "locality"),
    "hamlet": ("district", "block", "panchayat", "locality", "hamlet"),
    "polling_part": ("district", "ac", "part"),
}


def _text(value: str) -> str:
    return unicodedata.normalize("NFC", value.strip().casefold())


def _read(
    path: Path, filters: Mapping[str, str | int], names: list[str] | None = None
) -> pa.Table:
    expression = (
        None
        if names is None
        else ds.field("surname").isin(pa.array(names, type=pa.string()))
    )
    for key, value in filters.items():
        condition = ds.field(key) == value
        expression = condition if expression is None else expression & condition
    return ds.dataset(path, format="parquet").to_table(filter=expression)


def _geography(
    source: str, level: str, where: Mapping[str, str | int], available: tuple[str, ...]
) -> dict[str, str | int]:
    if source not in {"roll", "mahadalit"} or level not in _LEVELS:
        raise ValueError(f"Unknown source or level: {source}, {level}")
    if (source, level) in {("roll", "hamlet"), ("mahadalit", "polling_part")}:
        raise ValueError(f"{level} is unavailable for {source}")
    if level not in available:
        raise ValueError(
            f"{level} is unavailable in this pack. Available: {', '.join(available)}"
        )
    unknown = set(where).difference(_LEVELS[level])
    if unknown:
        raise ValueError(f"Invalid {level} filters: {sorted(unknown)}")
    return {
        key: _text(value) if isinstance(value, str) else value
        for key, value in where.items()
    }


class Population:
    """Read thresholded counts from a local data pack."""

    def __init__(self, directory: str | Path) -> None:
        """Open an extracted pack and check its schema version.

        Args:
            directory: Directory containing the data manifest and Parquet tables.

        Raises:
            ValueError: The pack has an unsupported schema.
        """
        self.directory = Path(directory)
        self.metadata = json.loads(
            (self.directory / "manifest.json").read_text(encoding="utf-8")
        )
        if self.metadata.get("schema_version") != 1:
            raise ValueError("Unsupported Naampata population data schema")

    def levels(self, source: str) -> tuple[str, ...]:
        """List the geographic levels supplied by this pack for one source.

        Args:
            source: Either roll or mahadalit.

        Returns:
            Level names in geographic order.

        Raises:
            ValueError: Unknown source.
        """
        if source not in self.metadata["coverage"]:
            raise ValueError(f"Unknown source: {source}")
        return tuple(row["level"] for row in self.metadata["coverage"][source])

    def areas(self, source: str, level: str, **where: str | int) -> pa.Table:
        """List source geography keys and their population denominators.

        Args:
            source: Roll or Mahadalit source key.
            level: Geographic level in this source.
            **where: Optional geography filters, using values from the data.

        Returns:
            Geographic keys, total records and records with an index.
        """
        filters = _geography(source, level, where, self.levels(source))
        return _read(self.directory / source / "areas" / f"{level}.parquet", filters)

    def surnames(
        self,
        source: str,
        level: str = "state",
        *,
        surname: str | None = None,
        roman: str | None = None,
        basis: str = "indexed",
        grouped: bool = False,
        **where: str | int,
    ) -> pa.Table:
        """Return exact or reviewed-family counts with geographic denominators.

        Args:
            source: Either roll or mahadalit.
            level: Geographic level.
            surname: Exact normalized spelling, or an accepted alias in grouped mode.
            roman: Search dictionary renderings and return separate original spellings.
            basis: Indexed or written surname.
            grouped: Pool accepted spellings before applying the floor.
            **where: Optional geographic restrictions.

        Returns:
            Counts and rates. Missing or suppressed matches yield an empty table.

        Raises:
            ValueError: Invalid name basis or incompatible lookup options.
        """
        filters = _geography(source, level, where, self.levels(source))
        if basis not in {"indexed", "written"}:
            raise ValueError("basis must be indexed or written")
        if source == "mahadalit":
            basis = "indexed"
        if basis not in self.metadata.get("name_bases", {}).get(
            source, ["written", "indexed"]
        ):
            raise ValueError(f"The {source} {basis} basis is unavailable in this pack")
        names = None
        if roman is not None:
            if surname is not None or grouped:
                raise ValueError(
                    "roman requires an exact lookup without surname or grouped"
                )
            if not self.metadata.get("roman_lookup"):
                raise ValueError(
                    "This pack predates roman lookup. Use spellings to find forms."
                )
            matches = _read(
                self.directory / "roman_lookup.parquet",
                {"source": source, "roman": _text(roman)},
            )
            names = matches["surname"].unique().to_pylist()
        if surname is not None:
            name = _text(surname)
            if grouped:
                name = self.metadata["aliases"].get(name, name)
            filters["surname"] = name
        mode = "variants" if grouped else "exact"
        return _read(
            self.directory / source / basis / mode / f"{level}.parquet", filters, names
        )

    def jatis(self, surname: str, level: str = "state", **where: str | int) -> pa.Table:
        """Return visible recorded jatis for an exact Mahadalit head surname.

        Args:
            surname: Normalized household-head surname.
            level: Mahadalit geographic level.
            **where: Optional geographic restrictions.

        Returns:
            jati_households counts households with this surname and recorded jati.
            surname_households counts all households with this surname in the area,
            including those in withheld jati cells.
        """
        filters = _geography("mahadalit", level, where, self.levels("mahadalit"))
        filters["surname"] = _text(surname)
        table = _read(
            self.directory / "mahadalit" / "jati" / f"{level}.parquet", filters
        )
        labels = self.metadata["jati_labels"]
        names = pa.array(
            [labels[code] for code in table["jati_code"].to_pylist()], type=pa.string()
        )
        counts = {"records": "jati_households", "surname_records": "surname_households"}
        table = table.rename_columns(
            [counts.get(col, col) for col in table.column_names]
        )
        return table.append_column("jati_label", names)

    def estimate_jatis(
        self, surname: str, level: str = "state", **where: str | int
    ) -> pa.Table:
        """Estimate covered jati shares among adults with the indexed surname.

        Args:
            surname: Exact Roman household surname matched to preferred roll renderings.
            level: State, district or block.
            **where: Optional geographic filters in the household source's spelling.

        Returns:
            Visible jati cells with reported members, estimated adults, matched
            elector counts, a nullable share from zero to one, and estimate status.

        Raises:
            ValueError: This pack or geographic level lacks adult estimates.
        """
        if "adult_jati" not in self.metadata:
            raise ValueError(
                "This pack lacks adult estimates. Use a pack with adult_jati."
            )
        if level not in {"state", "district", "block"}:
            raise ValueError("Adult estimates cover state, district and block")
        filters = _geography("mahadalit", level, where, self.levels("mahadalit"))
        filters["surname"] = _text(surname)
        rows = _read(self.directory / "adult_jati" / f"{level}.parquet", filters)
        labels = self.metadata["jati_labels"]
        return rows.append_column(
            "jati_label",
            pa.array(
                [labels[k] for k in rows["jati_code"].to_pylist()], type=pa.string()
            ),
        )

    def spellings(self, query: str) -> pa.Table:
        """Find attested spellings by observed form, Roman rendering or accepted anchor.

        Args:
            query: Native or Roman query spelling.

        Returns:
            Observed forms, their sources, Roman renderings and revisioned decisions.
        """
        value = _text(query)
        anchor = self.metadata["aliases"].get(value, value)
        inventory = ds.dataset(self.directory / "spellings.parquet")
        aliases = {
            key for key, label in self.metadata["aliases"].items() if label == anchor
        }
        observed = inventory.to_table(
            columns=["roman_form"], filter=ds.field("observed_form") == value
        )
        renderings = sorted(
            {value, *aliases, *observed["roman_form"].drop_null().to_pylist()}
        )
        observed_forms = [value]
        if self.metadata.get("roman_lookup"):
            hits = _read(self.directory / "roman_lookup.parquet", {"roman": value})
            observed_forms.extend(hits["surname"].unique().to_pylist())
        return inventory.to_table(
            filter=ds.field("observed_form").isin(observed_forms)
            | ds.field("roman_form").isin(renderings)
            | (ds.field("canonical_label") == anchor)
        ).sort_by([("source", "ascending"), ("records", "descending")])

    def candidates(self, query: str) -> pa.Table:
        """Look up original-script and Roman variant pairs for review.

        Args:
            query: An observed spelling or Roman rendering.

        Returns:
            Candidate pairs with edit distance, similarity and supporting frequencies.
        """
        value = _text(query)
        spellings = self.spellings(value)
        anchor = self.metadata["aliases"].get(value, value)
        aliases = {
            form for form, name in self.metadata["aliases"].items() if name == anchor
        }
        terms = sorted(
            {
                value,
                *aliases,
                *spellings["roman_form"].drop_null().to_pylist(),
                *spellings["observed_form"].to_pylist(),
            }
        )
        return (
            ds.dataset(self.directory / "variant_candidates.parquet")
            .to_table(
                filter=ds.field("left").isin(terms) | ds.field("right").isin(terms)
            )
            .sort_by(
                [
                    ("similarity", "descending"),
                    ("left", "ascending"),
                    ("right", "ascending"),
                ]
            )
        )
