"""A context-edit animation can outlive the terminal width at which it began."""
import pytest

from freehand import meter, style


@pytest.mark.parametrize("width", [20, 30, 40])
@pytest.mark.parametrize("frame", [0, 5, 80, 115, 120, 190, 205])
def test_context_animation_fits_after_terminal_is_narrowed(width, frame):
    slam = meter.Slam(.8, .2, "48K -> 12K", start=0)
    palette = style.PALETTES["dark"]
    rows = meter.stage(slam, width, palette, (90, 48), now=frame / meter.FPS)

    assert len(rows) == meter.STAGE_ROWS
    assert all(len(row) == width for row in rows)
    assert any(cell.ch != " " for row in rows for cell in row)
