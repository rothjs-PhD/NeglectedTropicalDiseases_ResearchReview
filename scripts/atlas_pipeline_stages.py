"""Ordered therapeutic milestones shared by the Atlas views."""

STAGES=["Target validation","Hit discovery","Hit-to-lead","Lead optimization",
        "Candidate nomination","Preclinical","Phase I","Phase IIa","Phase IIb",
        "Phase III","Regulatory review","Approved","Access"]

# Specific Phase II subphases precede the unsplit reporting bucket.
DISPLAY_ORDER = tuple(reversed(STAGES))
i = DISPLAY_ORDER.index("Phase IIa") + 1
DISPLAY_ORDER = DISPLAY_ORDER[:i] + ("Phase II",) + DISPLAY_ORDER[i:]
STAGE_ORDER = {stage: i for i, stage in enumerate(DISPLAY_ORDER)}


def pipeline_key(stage, name):
    return STAGE_ORDER[stage], name.strip().casefold()
