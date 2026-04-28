import json
from pathlib import Path
from current.cli import main
from current.storage import connect, save_baseline, load_baseline, add_past_trip, list_past_trips
from current.models import PersonalBaseline, PastTrip


def test_storage_roundtrip_baseline(tmp_path):
    con=connect(tmp_path/"c.db")
    b=PersonalBaseline(home_timezone=2, introversion=.8)
    save_baseline(con,b)
    assert load_baseline(con).home_timezone == 2


def test_storage_past_trips(tmp_path):
    con=connect(tmp_path/"c.db")
    add_past_trip(con, PastTrip("A","beach",5,4.5,1,True))
    trips=list_past_trips(con)
    assert len(trips)==1 and trips[0].returned_tired is True


def test_cli_profile_text(capsys, tmp_path):
    rc=main(["--db", str(tmp_path/"c.db"), "profile", "--introversion", ".8"])
    out=capsys.readouterr().out
    assert rc == 0
    assert "Water mass:" in out


def test_cli_profile_json(capsys, tmp_path):
    main(["--db", str(tmp_path/"c.db"), "profile", "--json", "--recovery", ".9"])
    data=json.loads(capsys.readouterr().out)
    assert data["adaptation"] == "fast-adaptor"


def test_cli_sample_is_valid_json(capsys):
    main(["sample"])
    data=json.loads(capsys.readouterr().out)
    assert "baseline" in data and "destination" in data


def test_cli_forecast_from_flags(capsys, tmp_path):
    main(["--db", str(tmp_path/"c.db"), "forecast", "--destination", "Lisbon", "--duration", "4"])
    out=capsys.readouterr().out
    assert "Current Travel Flow Forecast" in out
    assert "Lisbon" not in out or "Day" in out


def test_cli_forecast_json_from_file(capsys, tmp_path):
    data={"baseline":{"home_timezone":0},"destination":{"name":"Tokyo","timezone":9,"avg_temp_f":80},"trip":{"duration_days":5}}
    p=tmp_path/"trip.json"; p.write_text(json.dumps(data))
    main(["--db", str(tmp_path/"c.db"), "forecast", "--input", str(p), "--json"])
    out=json.loads(capsys.readouterr().out)
    assert out["forecast"][0]["day"] == 1


def test_cli_add_trip_and_gyres(capsys, tmp_path):
    db=str(tmp_path/"c.db")
    for dest in ["A","B","C"]:
        main(["--db", db, "add-trip", dest, "beach", "--energy", "5", "--returned-tired"])
        capsys.readouterr()
    main(["--db", db, "gyres", "--json"])
    data=json.loads(capsys.readouterr().out)
    assert data[0]["trip_type"] == "beach"


def test_cli_help_default(capsys):
    assert main([]) == 0
    assert "Thermohaline" in capsys.readouterr().out


def test_cli_save_profile_used_by_forecast(capsys, tmp_path):
    db=str(tmp_path/"c.db")
    main(["--db", db, "profile", "--home-tz", "-5", "--save"]); capsys.readouterr()
    main(["--db", db, "forecast", "--duration", "3", "--json"])
    data=json.loads(capsys.readouterr().out)
    assert data["thermocline"]["timezone_shift"] >= 0
