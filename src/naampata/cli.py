"""Command line interface for naampata."""

from __future__ import annotations

import typer

from naampata import Population

app = typer.Typer(add_completion=False, help=__doc__)


@app.callback()
def main() -> None:
    """Read the Bihar aggregate tables."""


def _area(district: str, block: str) -> tuple[str, dict[str, str]]:
    if block and not district:
        raise typer.BadParameter("A block lookup requires its district")
    where = {k: v for k, v in (("district", district), ("block", block)) if v}
    return ("block" if block else "district" if district else "state"), where


@app.command()
def estimate_jatis(
    surname: str, pack: str, district: str = "", block: str = ""
) -> None:
    """Print estimated jati shares among adults indexed under the surname.

    Args:
        surname: Roman household surname.
        pack: Directory containing the Bihar adult estimate tables.
        district: District key from the household source.
        block: Block key within the district.
    """
    level, where = _area(district, block)
    rows = Population(pack).estimate_jatis(surname, level, **where)
    columns = [
        "jati_label",
        "jati_members",
        "estimated_adults",
        "matched_electors",
        "estimated_share",
        "status",
    ]
    typer.echo("\t".join(columns))
    for row in rows.select(columns).to_pylist():
        typer.echo(
            "\t".join("" if row[key] is None else str(row[key]) for key in columns)
        )


@app.command()
def jatis(
    surname: str,
    pack: str,
    district: str = "",
    block: str = "",
) -> None:
    """Print recorded jati counts for a surname among enumerated households.

    Args:
        surname: Household head surname as indexed in the enumeration.
        pack: Directory containing the extracted Bihar aggregate pack.
        district: District key from the household source.
        block: Block key within the district.
    """
    level, where = _area(district, block)
    result = Population(pack).jatis(surname, level, **where)
    typer.echo(
        "jati_code\tjati_label\tjati_households\tsurname_households\tpct_of_surname"
    )
    for row in result.to_pylist():
        typer.echo(
            f"{row['jati_code']}\t{row['jati_label']}\t{row['jati_households']}\t"
            f"{int(row['surname_households'])}\t{row['pct_of_surname']:.2f}"
        )


def run() -> None:
    """Entry point for the console script."""
    app()
