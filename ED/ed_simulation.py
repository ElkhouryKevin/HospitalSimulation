"""
Discrete-event ED model (SimPy): Poisson arrivals, two resources (room + physician).

Patients wait until **both** a room and a physician are free, then receive service
for a duration drawn from the ICD row’s `ed_visit_time`.
"""

from typing import List

import random
import simpy

from config import (
    AVG_PATIENTS_PER_DAY,
    DAY_MINUTES,
    ED_ROOM_COUNT,
    PHYSICIAN_COUNT,
)
from icd import ICDInfo, choose_icd, icd_causes


class EDSimulation:
    """
    One replication of the ED with:

    - `rooms`: beds/rooms (capacity `ed_room_count`)
    - `physicians`: provider capacity (capacity `physician_count`)

    Arrivals are exponential interarrivals with rate `avg_patients_per_day / DAY_MINUTES`
    (events per minute), which yields Poisson counts over long intervals.
    """

    def __init__(
        self,
        env: simpy.Environment,
        ed_room_count: int,
        physician_count: int,
        avg_patients_per_day: float,
        icds: List[ICDInfo],
    ):
        self.env = env
        self.rooms = simpy.Resource(env, capacity=ed_room_count)
        self.physicians = simpy.Resource(env, capacity=physician_count)

        self.avg_patients_per_day = avg_patients_per_day
        self.arrival_rate_per_min = avg_patients_per_day / DAY_MINUTES
        self.icds = icds
        self._room_capacity = ed_room_count

        # For pygame: one slot per physical room (who is in which bay).
        self.room_slots: list[dict | None] = [None] * ed_room_count
        # Patients arrived but not yet past the room+physician wait (waiting room).
        self.waiting_count = 0

        self.arrivals = 0
        self.started = 0
        self.completed = 0
        self.wait_times: list[float] = []
        self.total_times: list[float] = []
        self.by_icd_counts: dict[str, int] = {}

    def _take_room_slot(self, patient_id: int, icd_code: str) -> int:
        for i in range(self._room_capacity):
            if self.room_slots[i] is None:
                self.room_slots[i] = {"patient_id": patient_id, "code": icd_code}
                return i
        raise RuntimeError("room slot requested but none free (resource mismatch)")

    def _release_room_slot(self, slot: int) -> None:
        self.room_slots[slot] = None

    def patient_process(self, patient_id: int):
        """One patient: arrive → wait for room AND physician → service → depart."""
        arrival_time = self.env.now
        self.arrivals += 1
        self.waiting_count += 1

        icd = choose_icd(self.icds)
        service_time = icd.ed_visit_time
        self.by_icd_counts[icd.code] = self.by_icd_counts.get(icd.code, 0) + 1

        # SimPy: `yield a & b` waits until both resources are granted (AND join).
        with self.rooms.request() as room_req, self.physicians.request() as phys_req:
            yield room_req & phys_req

            self.waiting_count -= 1
            slot = self._take_room_slot(patient_id, icd.code)
            try:
                start_time = self.env.now
                self.started += 1
                self.wait_times.append(start_time - arrival_time)

                yield self.env.timeout(service_time)

                finish_time = self.env.now
                self.completed += 1
                self.total_times.append(finish_time - arrival_time)
            finally:
                self._release_room_slot(slot)

    def arrival_generator(self):
        """Infinite Poisson-style process: after each arrival, schedule the next."""
        patient_id = 0
        while True:
            interarrival = random.expovariate(self.arrival_rate_per_min)
            yield self.env.timeout(interarrival)

            patient_id += 1
            self.env.process(self.patient_process(patient_id))

    def summary(self) -> dict:
        avg_wait = sum(self.wait_times) / len(self.wait_times) if self.wait_times else 0.0
        avg_total = sum(self.total_times) / len(self.total_times) if self.total_times else 0.0

        return {
            "arrivals": self.arrivals,
            "started": self.started,
            "completed": self.completed,
            "avg_wait_minutes": avg_wait,
            "avg_total_time_minutes": avg_total,
            "icd_mix": self.by_icd_counts,
        }


def run_one_day(seed: int | None = None) -> dict:
    """Run a single 24h day; optional seed fixes `random` for reproducibility."""
    if seed is not None:
        random.seed(seed)

    env = simpy.Environment()
    model = EDSimulation(
        env=env,
        ed_room_count=ED_ROOM_COUNT,
        physician_count=PHYSICIAN_COUNT,
        avg_patients_per_day=AVG_PATIENTS_PER_DAY,
        icds=icd_causes,
    )

    env.process(model.arrival_generator())
    env.run(until=DAY_MINUTES)

    return model.summary()
