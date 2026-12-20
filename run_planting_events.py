from loading.planting_events import detect_new_planting_events

from main import (
    RESTRUCTURED_BED_IDS,
    RECONSTRUCTION_REPLACEMENT_IDS
)

detect_new_planting_events(
    excluded_bed_ids=RESTRUCTURED_BED_IDS,
    replacement_bed_ids=RECONSTRUCTION_REPLACEMENT_IDS
)