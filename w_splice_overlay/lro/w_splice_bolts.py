"""Splice bolt sizes in mm. ABNT NBR 8800:2024 corrected 2025, Tables 14, 16 and 19."""
from .models import DIAMETERS

INCHES = {mm: label for label, mm in DIAMETERS.items()}
INCHES.update({34.925: '1 3/8"', 38.1: '1 1/2"'})

# Standard hole maximum, edge distance, minimum pretension A325/A490 (kN).
# Metric entries preserve dimensions and calculations of saved projects.
BOLTS_BY_DIAMETER = {
    12.7:   (14.2875, 19., 53., 67.),
    15.875: (17.4625, 22., 85., 106.),
    19.05:  (20.6375, 25., 125., 157.),
    22.225: (23.8125, 28., 173., 217.),
    25.4:   (28.575, 32., 227., 285.),
    28.575: (31.75, 38., 286., 358.),
    31.75:  (34.925, 41., 363., 455.),
    34.925: (38.1, 1.25*34.925, 433., 542.),
    38.1:   (41.275, 1.25*38.1, 527., 660.),
    16.: (18., 22., 91., 114.),
    20.: (22., 26., 142., 178.),
    24.: (27., 30., 205., 257.),
    30.: (33., 38., 326., 408.),
}


def bolt_size_label(db):
    if db in INCHES:
        return INCHES[db]
    if db in BOLTS_BY_DIAMETER:
        return f'M{db:g} (métrico)'
    return f'{db:g} mm'
