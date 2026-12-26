"""Gaze calibration maths: ridge regression to screen coordinates and pixel error in degrees.

calibration.py --test   self-check (numpy only)
"""

import argparse
import math

import numpy as np

RIDGE = 1e-3  # on standardised features


def design(features):
    """Build the design matrix: bias, linear, squared and one cross term of the first two.

    Args:
        features: array (n, k), already standardised.
    """
    n_features = features.shape[1]
    columns = [np.ones(len(features))]
    columns += [features[:, j] for j in range(n_features)]
    columns += [features[:, j] ** 2 for j in range(n_features)]
    columns.append(features[:, 0] * features[:, 1])
    return np.column_stack(columns)


def fit(features, screen_points, lam=RIDGE):
    """Fit a ridge regression from features to screen pixels.

    Returns a function that maps new features (n, k) to predicted pixels (n, 2).
    """
    mean = features.mean(0)
    spread = features.std(0)
    spread[spread == 0] = 1  # constant feature: avoid dividing by zero
    matrix = design((features - mean) / spread)
    gram = matrix.T @ matrix + lam * len(matrix) * np.eye(matrix.shape[1])
    weights = np.linalg.solve(gram, matrix.T @ screen_points)

    def predict(new_features):
        """Predict screen pixels for new features."""
        return design((new_features - mean) / spread) @ weights

    return predict


def rays_from_eye(points, px_per_cm, dist_cm, center):
    """Turn screen pixels into 3D rays from an eye that sits on the screen-centre normal."""
    offset_cm = (points - center) / px_per_cm
    return np.column_stack([offset_cm, np.full(len(offset_cm), dist_cm)])


def px_to_deg(pred, target, px_per_cm, dist_cm, center):
    """Angle in degrees between eye->target and eye->pred."""
    pred_rays = rays_from_eye(pred, px_per_cm, dist_cm, center)
    target_rays = rays_from_eye(target, px_per_cm, dist_cm, center)
    dots = (pred_rays * target_rays).sum(1)
    cosine = dots / np.linalg.norm(pred_rays, axis=1) / np.linalg.norm(target_rays, axis=1)
    return np.degrees(np.arccos(np.clip(cosine, -1, 1)))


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


def main():
    """Command line entry: only the self-check."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        selftest()


if __name__ == "__main__":
    main()
