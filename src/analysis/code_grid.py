"""Map page percentages to the nine regions of the displayed code image."""


def image_band(position, start, end, size):
    """Match DEC-104 rounded third-pixel boundaries in screen coordinates."""
    for band in (1, 2):
        boundary = start + (end - start) * round(band * size / 3) / size
        if position < boundary:
            return band - 1
    return 2


def image_cell(x_pct, y_pct, panel, image_size):
    """Use the displayed code rectangle and the original image size to match DEC-104."""
    left, top, right, bottom = panel
    if not (left <= x_pct < right and top <= y_pct < bottom):
        return None
    width, height = image_size
    return 3 * image_band(y_pct, top, bottom, height) + image_band(x_pct, left, right, width)
