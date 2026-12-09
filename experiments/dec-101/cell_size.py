"""DEC-101: is the webcam gaze error smaller than one 3x3 grid cell?

Converts a grid cell's physical size to visual angle at a given eye-to-screen distance and compares
it with the gaze errors measured in DEC-39 and DEC-84. Prints one Markdown table.

    python cell_size.py          print the comparison table
    python cell_size.py --test   self-check (stdlib only)

A fixation lands in the wrong cell only when its true position is closer to a cell border than the
error. So for a middle cell, the share of the cell where an error of `e` degrees can never move the
fixation out is (1 - 2e / cell_width) * (1 - 2e / cell_height). The error is applied in full to both
axes, which is the worst case: DEC-39 reports only the total (Euclidean) error.
"""

import argparse
import math

GRID_SIZE = 3

# Screens from the pilot recordings. Sizes in cm, distance = measured eye-to-screen distance.
SCREENS = {
    # DEC-39: HP ProBook 450 G10, 15.6" 16:9, 1920x1080; distance by ruler (+-3 cm)
    'HP ProBook 15.6" (DEC-39), 60 cm': {"width_cm": 34.5, "height_cm": 19.4, "distance_cm": 60.0},
    # DEC-84: MacBook Pro 16", viewport 1728x1084 CSS px, diagonal taken as 16.2"; distance by hand span
    'MacBook Pro 16" (DEC-84), 59 cm': {"width_cm": 34.9, "height_cm": 21.9, "distance_cm": 59.0},
}

# Gaze errors (degrees) with their source, from docs/dec-39-gaze-pilot.md and docs/dec-84-fixation.md
ERRORS = {
    "L2CS, nokta medyanı (DEC-39)": 0.9,
    "L2CS, kare medyanı (DEC-39)": 1.3,
    "L2CS, fixation medyanı (DEC-84, 16:26)": 1.8,
    "L2CS, fixation medyanı (DEC-84, 18:12)": 2.2,
    "MediaPipe, nokta medyanı (DEC-39)": 3.4,
    "L2CS, kare p95 (DEC-39)": 3.5,
}


def visual_angle_deg(size_cm, distance_cm):
    """Visual angle (degrees) of an object of `size_cm`, centred in front of the eye at `distance_cm`."""
    return math.degrees(2 * math.atan(size_cm / 2 / distance_cm))


def cell_angles(screen, panel_fraction=1.0):
    """Width and height (degrees) of one grid cell when the grid covers `panel_fraction` of the screen."""
    cell_width_cm = screen["width_cm"] * panel_fraction / GRID_SIZE
    cell_height_cm = screen["height_cm"] * panel_fraction / GRID_SIZE
    return (
        visual_angle_deg(cell_width_cm, screen["distance_cm"]),
        visual_angle_deg(cell_height_cm, screen["distance_cm"]),
    )


def safe_share(error_deg, cell_width_deg, cell_height_deg):
    """Share (0-1) of a middle cell where an error of `error_deg` cannot move a fixation to another cell."""
    safe_width = max(0.0, 1 - 2 * error_deg / cell_width_deg)
    safe_height = max(0.0, 1 - 2 * error_deg / cell_height_deg)
    return safe_width * safe_height


def smallest_safe_panel(screen, error_deg):
    """Smallest panel fraction (step 0.05) at which `error_deg` is still below half a cell on both axes.

    Returns None when even the full screen is too small.
    """
    smallest = None
    for step in range(20, 0, -1):
        fraction = step / 20
        cell_width_deg, cell_height_deg = cell_angles(screen, fraction)
        if error_deg >= min(cell_width_deg, cell_height_deg) / 2:
            break
        smallest = fraction
    return smallest


def print_table():
    """Print cell sizes and, for each error, the safe share of a middle cell, as Markdown."""
    for name, screen in SCREENS.items():
        for panel_fraction in (1.0, 0.5):
            cell_width_deg, cell_height_deg = cell_angles(screen, panel_fraction)
            print(f"\n{name}, grid = ekranın %{panel_fraction * 100:.0f}'i (her iki yönde)")
            print(f"Hücre: {cell_width_deg:.1f}° × {cell_height_deg:.1f}°\n")
            print("| Hata | ° | Hata / hücre yüksekliği | Orta hücrede güvenli alan |")
            print("|---|---|---|---|")
            for label, error_deg in ERRORS.items():
                ratio = error_deg / cell_height_deg
                share = safe_share(error_deg, cell_width_deg, cell_height_deg)
                print(f"| {label} | {error_deg} | {ratio:.2f} | %{share * 100:.0f} |")
    print("\nHatanın yarım hücreye eşit olduğu en küçük panel (ekranın oranı):\n")
    for name, screen in SCREENS.items():
        for label, error_deg in ERRORS.items():
            smallest = smallest_safe_panel(screen, error_deg)
            shown = "tam ekran bile yetmez" if smallest is None else f"%{smallest * 100:.0f}"
            print(f"- {name} — {label} ({error_deg}°): {shown}")


def self_test():
    """Check the geometry on hand-computed values."""
    # 10 cm at 57.3 cm is about 10 degrees (1 cm ~ 1 degree at 57.3 cm)
    assert abs(visual_angle_deg(10, 57.3) - 9.98) < 0.05
    hp = SCREENS['HP ProBook 15.6" (DEC-39), 60 cm']
    cell_width_deg, cell_height_deg = cell_angles(hp)
    assert abs(cell_width_deg - 10.9) < 0.1 and abs(cell_height_deg - 6.2) < 0.1
    # zero error: the whole cell is safe; error of half a cell height: nothing is safe
    assert safe_share(0, cell_width_deg, cell_height_deg) == 1.0
    assert safe_share(cell_height_deg / 2, cell_width_deg, cell_height_deg) == 0.0
    # a bigger error needs a bigger panel
    assert smallest_safe_panel(hp, 0.9) < smallest_safe_panel(hp, 2.2)
    assert smallest_safe_panel(hp, 3.5) is None
    print("ok")


def main():
    """Parse arguments and run the table or the self-check."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run the self-check")
    if parser.parse_args().test:
        self_test()
    else:
        print_table()


if __name__ == "__main__":
    main()
