import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from naampata import Population


def write(folder, path, **columns):
    dest = folder / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(columns), dest)


@pytest.fixture
def pack(tmp_path):
    data = {
        "schema_version": 1,
        "roman_lookup": True,
        "coverage": {
            "roll": [{"level": "state"}, {"level": "polling_part"}],
            "mahadalit": [{"level": "state"}, {"level": "district"}],
        },
        "aliases": {"chaudhary": "chaudhari", "चौधरी": "chaudhari"},
        "jati_labels": {"j": "example"},
    }
    (tmp_path / "manifest.json").write_text(json.dumps(data))
    write(tmp_path, "roll/areas/polling_part.parquet", ac=[1], part=[2])
    write(tmp_path, "roll/indexed/variants/state.parquet", surname=["chaudhari"])
    write(tmp_path, "roll/written/exact/state.parquet", surname=["चौधरी"])
    write(tmp_path, "mahadalit/indexed/exact/state.parquet", surname=["chaudhary"])
    write(
        tmp_path,
        "mahadalit/jati/district.parquet",
        district=["araria"],
        surname=["chaudhary"],
        jati_code=["j"],
        records=[75],
        surname_records=[100],
    )
    write(
        tmp_path,
        "spellings.parquet",
        source=["roll", "roll"],
        observed_form=["चौधरी", "चौधरि"],
        roman_form=["chaudhary"] * 2,
        canonical_label=["chaudhari", None],
        records=[1000, 80],
    )
    write(
        tmp_path,
        "variant_candidates.parquet",
        left=["chaudhary", "चोधरी"],
        right=["choudhary", "चौधरी"],
        similarity=[0.88, 0.8],
    )
    write(
        tmp_path,
        "roman_lookup.parquet",
        source=["roll"] * 5,
        surname=["राम", "राम", "राम्", "चौधरी", "राय"],
        roman=["ram", "ram", "ram", "chaudhary", "roy"],
        method=["naampata", "indicate_hindi", "naampata", "naampata", "indicate_hindi"],
    )
    return Population(tmp_path)


def test_name_query(pack):
    assert pack.surnames("roll", surname="CHAUdhary", grouped=True).num_rows == 1
    assert pack.surnames("roll", surname="चौधरी", basis="written").num_rows == 1
    assert not pack.surnames("roll", surname="चौधरि", basis="written").num_rows
    assert (
        pack.surnames("mahadalit", surname="chaudhary", basis="written").num_rows == 1
    )
    assert pack.areas("roll", "polling_part", ac=1, part=2).num_rows == 1
    assert pack.jatis("chaudhary", "district", district=" ARARIA ")[
        "jati_label"
    ].to_pylist() == ["example"]
    for surname, expected in [("chaudhary", [(75, 100)]), ("missing", [])]:
        rows = pack.jatis(surname, "district")
        assert "records" not in rows.column_names
        assert "surname_records" not in rows.column_names
        assert (
            list(
                zip(
                    rows["jati_households"].to_pylist(),
                    rows["surname_households"].to_pylist(),
                    strict=True,
                )
            )
            == expected
        )


def test_discovery(pack):
    assert pack.spellings("चौधरी")["canonical_label"].to_pylist() == ["chaudhari", None]
    assert pack.candidates("chaudhary")["left"].to_pylist() == ["chaudhary", "चोधरी"]
    assert not pack.candidates("missing").num_rows


@pytest.mark.parametrize(
    ("source", "level", "where"),
    [("roll", "hamlet", {}), ("unknown", "state", {}), ("roll", "state", {"part": 2})],
)
def test_bad_geography(pack, source, level, where):
    with pytest.raises(ValueError, match=r"Invalid|Unknown|unavailable"):
        pack.areas(source, level, **where)


def test_bad_basis(pack):
    with pytest.raises(ValueError, match="basis"):
        pack.surnames("roll", basis="typo")


def test_bad_schema(tmp_path):
    (tmp_path / "manifest.json").write_text('{"schema_version": 0}')
    with pytest.raises(ValueError, match="schema"):
        Population(tmp_path)


def test_roman_query_keeps_exact_rows_and_counts_each_once(pack):
    write(
        pack.directory,
        "roll/indexed/exact/state.parquet",
        surname=["राम", "राम्", "राय"],
        surname_roman=["ram", "ram", "ray"],
        records=[80, 51, 900],
    )
    result = pack.surnames("roll", roman=" RAM ")
    assert result["surname"].to_pylist() == ["राम", "राम्"]
    assert result["records"].to_pylist() == [80, 51]
    assert pack.surnames("roll", roman="roy")["surname"].to_pylist() == ["राय"]
    assert not pack.surnames("roll", roman="missing").num_rows
    with pytest.raises(ValueError, match="roman"):
        pack.surnames("roll", surname="राम", roman="ram")
    with pytest.raises(ValueError, match="roman"):
        pack.surnames("roll", roman="ram", grouped=True)


def test_available_levels_in_pack(pack):
    pack.metadata["coverage"] = {"roll": [{"level": "state"}, {"level": "district"}]}
    assert pack.levels("roll") == ("state", "district")
    with pytest.raises(ValueError, match="state, district"):
        pack.areas("roll", "block")


def test_restricted_pack_explains_missing_written_basis(pack):
    pack.metadata["name_bases"] = {"roll": ["indexed"], "mahadalit": ["indexed"]}
    with pytest.raises(ValueError, match="written basis is unavailable"):
        pack.surnames("roll", basis="written")


def test_cli_reports_household_counts(pack):
    from typer.testing import CliRunner

    from naampata.cli import app

    write(
        pack.directory,
        "mahadalit/jati/district.parquet",
        district=["araria"],
        surname=["chaudhary"],
        jati_code=["j"],
        records=[75],
        surname_records=[100],
        pct_of_surname=[75.0],
    )
    args = ["jatis", "chaudhary", str(pack.directory)]
    result = CliRunner().invoke(app, [*args, "--district", "araria"])
    assert result.exit_code == 0
    assert result.stdout.splitlines()[0].split("\t")[2:4] == [
        "jati_households",
        "surname_households",
    ]
    assert "j\texample\t75\t100\t75.00" in result.stdout
    assert CliRunner().invoke(app, [*args, "--block", "a"]).exit_code == 2


def test_estimates_and_cli(pack):
    from typer.testing import CliRunner

    from naampata.cli import app

    with pytest.raises(ValueError, match="lacks adult estimates"):
        pack.estimate_jatis("demo")
    pack.metadata["adult_jati"] = {"assumed_adult_share": 0.544}
    (pack.directory / "manifest.json").write_text(json.dumps(pack.metadata))
    write(
        pack.directory,
        "adult_jati/district.parquet",
        district=["a", "b"],
        surname=["demo"] * 2,
        jati_code=["j"] * 2,
        jati_members=[100, 80],
        estimated_adults=[54.4, 43.52],
        matched_electors=[200, None],
        estimated_share=[0.272, None],
        status=["estimated", "no_published_roll_match"],
    )
    assert pack.estimate_jatis(" DEMO ", "district", district=" A ")[
        "estimated_share"
    ].to_pylist() == [0.272]
    missing = pack.estimate_jatis("missing", "district")
    assert missing.num_rows == 0
    assert missing.schema.field("jati_label").type == pa.string()
    with pytest.raises(ValueError, match="state, district and block"):
        pack.estimate_jatis("demo", "hamlet")
    runner = CliRunner()
    for district, tail in [
        ("a", "200\t0.272\testimated"),
        ("b", "\t\tno_published_roll_match"),
    ]:
        result = runner.invoke(
            app, ["estimate-jatis", "demo", str(pack.directory), "--district", district]
        )
        assert result.exit_code == 0
        assert result.stdout.strip().endswith(tail)
