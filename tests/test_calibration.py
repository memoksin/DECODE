"""Self-checks for calibration."""

import math

import numpy as np
from calibration import fit, px_to_deg


def selftest():
    """Check the degree conversion on a known angle and the fit on a known linear mapping."""
    # px_to_deg: 1 cm off-centre at 60 cm, 40 px/cm -> atan(1/60) = 0.955 deg
    angle = px_to_deg(np.array([[1040.0, 500.0]]), np.array([[1000.0, 500.0]]), 40, 60, np.array([1000.0, 500.0]))
    assert abs(angle[0] - math.degrees(math.atan(1 / 60))) < 1e-6, angle
    features = np.random.default_rng(39).uniform(-10, 10, (200, 2))
    screen_points = features * [40, -30] + [960, 540]
    errors = np.linalg.norm(fit(features, screen_points)(features) - screen_points, axis=1)
    assert np.median(errors) < 5, np.median(errors)
    print("all self-checks passed")
