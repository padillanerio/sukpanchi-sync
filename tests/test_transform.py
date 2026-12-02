from datetime import datetime

from sukpanchi_sync.transform import DATE_PATTERN, DATETIME_PATTERN, convert_dates, to_serial


def test_known_serials():
    # Valores que Google Sheets/Excel asignan a estas fechas
    assert to_serial(datetime(2025, 11, 5)) == 45966
    assert to_serial(datetime(2025, 11, 5, 18, 0)) == 45966.75


def test_converts_date_and_datetime_columns():
    header = ["_ID", "BIRTHDAY", "START_DATETIME", "NAME"]
    rows = [
        [1, "2020-01-31", "2025-11-05 18:00", "Max"],
        [2, "", "2025-11-05 18:00:00", "Luna"],
    ]
    out, cols = convert_dates(header, rows)
    assert cols == {1: DATE_PATTERN, 2: DATETIME_PATTERN}
    assert out[0][1] == to_serial(datetime(2020, 1, 31))
    assert out[1][1] == ""  # vacío se mantiene
    assert out[0][2] == 45966.75 and out[1][2] == 45966.75
    assert out[0][3] == "Max" and out[0][0] == 1


def test_mixed_column_not_converted():
    rows = [["2025-11-05"], ["llamar el lunes"]]
    out, cols = convert_dates(["MEMO"], rows)
    assert cols == {} and out == rows


def test_invalid_date_not_converted():
    out, cols = convert_dates(["X"], [["2025-13-45"]])
    assert cols == {} and out == [["2025-13-45"]]
