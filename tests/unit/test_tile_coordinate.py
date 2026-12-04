from dataclasses import dataclass

import pytest

from peat_mos.pmtiles import _tile_coordinate


@dataclass(frozen=True, slots=True)
class _Case[T]:
    z: int
    x: int
    y: int
    expected: T


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(_Case(z=0, x=0, y=0, expected=True), id="only_tile_at_zoom_zero"),
        pytest.param(
            _Case(z=-1, x=0, y=0, expected=False), id="negative_zoom_is_invalid"
        ),
        pytest.param(_Case(z=1, x=0, y=0, expected=True), id="top_left_corner_valid"),
        pytest.param(
            _Case(z=1, x=1, y=1, expected=True), id="bottom_right_corner_valid"
        ),
        pytest.param(
            _Case(z=1, x=2, y=0, expected=False),
            id="x_at_tiles_per_dimension_is_invalid",
        ),
        pytest.param(
            _Case(z=1, x=0, y=2, expected=False),
            id="y_at_tiles_per_dimension_is_invalid",
        ),
        pytest.param(_Case(z=1, x=-1, y=0, expected=False), id="negative_x_is_invalid"),
        pytest.param(_Case(z=1, x=0, y=-1, expected=False), id="negative_y_is_invalid"),
        pytest.param(
            _Case(z=10, x=1023, y=1023, expected=True),
            id="far_corner_at_higher_zoom_valid",
        ),
        pytest.param(
            _Case(z=10, x=1024, y=0, expected=False),
            id="x_just_past_bound_at_higher_zoom",
        ),
    ],
)
def test_is_valid_tile_coordinate(case: _Case[bool]) -> None:
    assert (
        _tile_coordinate.is_valid_tile_coordinate(case.z, case.x, case.y)
        == case.expected
    )


@pytest.mark.parametrize(
    "case",
    [
        # reference values from the PMTiles v3 spec
        pytest.param(_Case(z=0, x=0, y=0, expected=0), id="root_tile"),
        pytest.param(_Case(z=1, x=0, y=0, expected=1), id="zoom_one_first_tile"),
        pytest.param(_Case(z=1, x=0, y=1, expected=2), id="zoom_one_second_tile"),
        pytest.param(_Case(z=1, x=1, y=1, expected=3), id="zoom_one_third_tile"),
        pytest.param(_Case(z=1, x=1, y=0, expected=4), id="zoom_one_last_tile"),
        pytest.param(
            _Case(z=2, x=0, y=0, expected=5),
            id="zoom_two_first_tile_follows_zoom_one_range",
        ),
    ],
)
def test_tile_coordinate_to_tile_id(case: _Case[int]) -> None:
    assert (
        _tile_coordinate.tile_coordinate_to_tile_id(case.z, case.x, case.y)
        == case.expected
    )
