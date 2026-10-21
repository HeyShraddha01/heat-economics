import pytest

from tools.spike_nasa_power_2024 import (
    MISSING_VALUE,
    PARAMETERS,
    analyze_payload,
    expected_dates,
    projected_full_pull,
    request_url,
)


def _payload(parameter, values_by_cell):
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [75.0 + i, 20.0]},
                "properties": {"parameter": {parameter: values}},
            }
            for i, values in enumerate(values_by_cell)
        ],
    }


def test_analyze_payload_counts_missing_without_filling():
    dates = expected_dates(2024)
    complete = dict.fromkeys(dates, 25.0)
    with_missing = complete | {dates[0]: MISSING_VALUE, dates[-1]: MISSING_VALUE}
    result = analyze_payload(_payload("T2M_MAX", [complete, with_missing]), "T2M_MAX")

    assert result.grid_cells == 2
    assert result.requested_observations == 2 * 366
    assert result.returned_observations == 2 * 366
    assert result.missing_observations == 2
    assert result.missing_percentage == pytest.approx(200 / (2 * 366))


def test_analyze_payload_rejects_incomplete_dates():
    values = dict.fromkeys(expected_dates(2024), 25.0)
    values.pop("20240229")
    with pytest.raises(ValueError, match="Unstable date structure"):
        analyze_payload(_payload("T2M_MAX", [values]), "T2M_MAX")


def test_analyze_payload_rejects_wrong_shape():
    with pytest.raises(ValueError, match="FeatureCollection"):
        analyze_payload({"features": []}, "T2M_MAX")


def test_request_url_is_bounded_to_project_parameters_and_2024():
    url = request_url("RH2M")
    assert "parameters=RH2M" in url
    assert "start=20240101" in url
    assert "end=20241231" in url
    with pytest.raises(ValueError, match="Unexpected"):
        request_url("PRECTOTCORR")


def test_projection_scales_one_tile_year_to_plan():
    projection = projected_full_pull(total_seconds=10.0, total_bytes=1_000)
    assert projection["scale_factor"] == 16 * 9
    assert projection["projected_requests"] == len(PARAMETERS) * 16 * 9
    assert projection["projected_seconds"] == 1_440
    assert projection["projected_bytes"] == 144_000
    assert projection["within_one_day"] is True
