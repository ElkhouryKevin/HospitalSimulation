"""
ICD-driven patient mix: each row is a chief-complaint style bucket with:

- `ed_visit_time`: minutes of treatment (service time) once room + physician are acquired
- `ed_probability`: share of patients drawn from this bucket (must sum to 1)
"""

from dataclasses import dataclass
from random import random
from typing import List


@dataclass
class ICDInfo:
    code: str
    description: str
    ed_visit_time: int  # minutes of service after service starts
    ed_probability: float  # fraction of all patients


# Synthetic mix approximating common ED presentations; probabilities sum to 1.0.
icd_causes: List[ICDInfo] = [
    ICDInfo(code="R10.9", description="Abdominal pain, unspecified", ed_visit_time=18, ed_probability=0.18),
    ICDInfo(code="R07.9", description="Chest pain, unspecified", ed_visit_time=25, ed_probability=0.12),
    ICDInfo(code="R06.02", description="Shortness of breath", ed_visit_time=22, ed_probability=0.10),
    ICDInfo(code="R50.9", description="Fever, unspecified", ed_visit_time=20, ed_probability=0.08),
    ICDInfo(code="J06.9", description="Acute URI", ed_visit_time=15, ed_probability=0.07),
    ICDInfo(code="N39.0", description="UTI", ed_visit_time=16, ed_probability=0.06),
    ICDInfo(code="R51.9", description="Headache", ed_visit_time=12, ed_probability=0.05),
    ICDInfo(code="M54.50", description="Low back pain", ed_visit_time=14, ed_probability=0.05),
    ICDInfo(code="R11.10", description="Vomiting", ed_visit_time=17, ed_probability=0.04),
    ICDInfo(code="R19.7", description="Diarrhea", ed_visit_time=16, ed_probability=0.04),
    ICDInfo(code="R55", description="Syncope", ed_visit_time=26, ed_probability=0.03),
    ICDInfo(code="R53.1", description="Weakness", ed_visit_time=18, ed_probability=0.03),
    ICDInfo(code="E86.0", description="Dehydration", ed_visit_time=19, ed_probability=0.03),
    ICDInfo(code="J18.9", description="Pneumonia", ed_visit_time=28, ed_probability=0.03),
    ICDInfo(code="J00", description="Common cold", ed_visit_time=10, ed_probability=0.02),
    ICDInfo(code="I48.91", description="Atrial fibrillation", ed_visit_time=30, ed_probability=0.02),
    ICDInfo(code="I63.9", description="Stroke", ed_visit_time=35, ed_probability=0.02),
    ICDInfo(code="S09.90XA", description="Head injury", ed_visit_time=24, ed_probability=0.01),
    ICDInfo(code="M25.561", description="Right knee pain", ed_visit_time=13, ed_probability=0.01),
    ICDInfo(code="F32.A", description="Depression", ed_visit_time=20, ed_probability=0.01),
]

assert abs(sum(x.ed_probability for x in icd_causes) - 1.0) < 1e-9


def choose_icd(icds: List[ICDInfo]) -> ICDInfo:
    """
    Sample one ICD bucket by cumulative probability (inverse CDF / roulette wheel).

    `random.random()` is uniform on [0, 1); walking cumulative `ed_probability`
    selects a row consistent with the mixture weights.
    """
    r = random()
    running = 0.0
    for icd in icds:
        running += icd.ed_probability
        if r <= running:
            return icd
    return icds[-1]
