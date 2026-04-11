from __future__ import annotations

import argparse
import random
import time
from dataclasses import dataclass
from threading import Event
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tablet_catalog import Tablet, get_tablet


GRID_SIZE = 6
BASE_SLOT_COUNT = 30
EXPANDED_SLOT_COUNT = 32
DEFAULT_MAX_CELL_SCORE = 7
DEFAULT_MAX_SOLVE_SECONDS = 180.0
SPECIAL_KEYS = {"ROW", "COL", "SLASH", "BACK_SLASH", "TOP", "BOTTOM", "LEFT", "RIGHT"}


class SolveCancelled(Exception):
    pass


class SolveTimeout(Exception):
    pass


@dataclass(frozen=True)
class Placement:
    tablet: Tablet
    row: int
    col: int
    rotation: int = 0


@dataclass
class Solution:
    score: int
    positive_score: int
    raw_score: int
    covered_bonus: int
    max_cell_score: int
    unlock_count: int
    slot_count: int
    placements: List[Placement]
    cell_scores: List[List[int]]

    def render_layout(self) -> str:
        rows = grid_height(self.slot_count)
        grid = [["   " if is_valid_cell(r, c, self.slot_count) else "## " for c in range(GRID_SIZE)] for r in range(rows)]
        for placement in self.placements:
            label = placement.tablet.chinese_name[:2].ljust(2)
            grid[placement.row][placement.col] = label
        return "\n".join(" ".join(row) for row in grid)

    def render_scores(self) -> str:
        rows = []
        occupied = {(p.row, p.col) for p in self.placements}
        for r in range(grid_height(self.slot_count)):
            parts = []
            for c in range(GRID_SIZE):
                if not is_valid_cell(r, c, self.slot_count):
                    parts.append(" ##")
                    continue
                if (r, c) in occupied:
                    parts.append(" XX")
                else:
                    parts.append(f"{self.cell_scores[r][c]:>3}")
            rows.append(" ".join(parts))
        return "\n".join(rows)

    def dense_priority_signature(self) -> Tuple[int, ...]:
        occupied = {(p.row, p.col) for p in self.placements}
        values: List[int] = []
        for r, c in valid_positions(self.slot_count):
            if (r, c) in occupied:
                continue
            if self.cell_scores[r][c] > 0:
                values.append(self.cell_scores[r][c])
        values.sort(reverse=True)
        return tuple(values)

    def high_score_band_signature(self, max_cell_score_limit: int) -> Tuple[int, int, int, int]:
        occupied = {(p.row, p.col) for p in self.placements}
        high_band_cells = 0
        positive_cells = 0
        total_positive = 0
        high_band_total = 0
        high_band_floor = min(3, max_cell_score_limit)
        for r, c in valid_positions(self.slot_count):
            if (r, c) in occupied:
                continue
            value = self.cell_scores[r][c]
            if value > 0:
                positive_cells += 1
                total_positive += value
                if value >= high_band_floor:
                    high_band_cells += 1
                    high_band_total += value
        return (high_band_cells, high_band_total, positive_cells, total_positive)

    def gradient_histogram_signature(self, max_cell_score_limit: int) -> Tuple[int, ...]:
        occupied = {(p.row, p.col) for p in self.placements}
        counts = [0 for _ in range(max_cell_score_limit)]
        for r, c in valid_positions(self.slot_count):
            if (r, c) in occupied:
                continue
            value = self.cell_scores[r][c]
            if value > 0:
                bucket = min(value, max_cell_score_limit) - 1
                counts[bucket] += 1
        counts.reverse()
        return tuple(counts)

    def capped_value_histogram(self, max_cell_score_limit: int) -> Dict[int, int]:
        occupied = {(p.row, p.col) for p in self.placements}
        counts: Dict[int, int] = {}
        for r, c in valid_positions(self.slot_count):
            if (r, c) in occupied:
                continue
            value = self.cell_scores[r][c]
            if value <= 0:
                continue
            capped = min(value, max_cell_score_limit)
            counts[capped] = counts.get(capped, 0) + 1
        return counts

    def target_profile_signature(
        self,
        target_rules: Sequence[Tuple[int, int]],
        max_cell_score_limit: int,
    ) -> Tuple[int, int, int, int]:
        histogram = self.capped_value_histogram(max_cell_score_limit)
        matched_weight = 0
        matched_cells = 0
        shortage_weight = 0
        difference_weight = 0
        for score, desired_count in target_rules:
            target_score = min(score, max_cell_score_limit)
            actual_count = histogram.get(target_score, 0)
            matched = min(actual_count, desired_count)
            shortage = max(desired_count - actual_count, 0)
            difference = abs(actual_count - desired_count)
            matched_weight += matched * target_score
            matched_cells += matched
            shortage_weight += shortage * target_score
            difference_weight += difference * target_score
        return (matched_weight, matched_cells, -shortage_weight, -difference_weight)

    def target_cell_signature(
        self,
        cell_targets: Sequence[Tuple[int, int, int]],
        max_cell_score_limit: int,
    ) -> Tuple[int, int, int, int]:
        occupied = {(p.row, p.col) for p in self.placements}
        matched_weight = 0
        matched_cells = 0
        shortage_weight = 0
        difference_weight = 0
        for row, col, desired_score in cell_targets:
            target_score = min(desired_score, max_cell_score_limit)
            if not is_valid_cell(row, col, self.slot_count) or (row, col) in occupied:
                actual_score = 0
            else:
                actual_score = min(max(self.cell_scores[row][col], 0), max_cell_score_limit)
            matched = min(actual_score, target_score)
            shortage = max(target_score - actual_score, 0)
            difference = abs(actual_score - target_score)
            matched_weight += matched
            if actual_score >= target_score:
                matched_cells += 1
            shortage_weight += shortage
            difference_weight += difference
        return (matched_weight, matched_cells, -shortage_weight, -difference_weight)

    def target_row_signature(
        self,
        row_targets: Sequence[Tuple[int, int, int]],
        max_cell_score_limit: int,
    ) -> Tuple[int, int, int, int]:
        occupied = {(p.row, p.col) for p in self.placements}
        matched_weight = 0
        matched_rows = 0
        shortage_weight = 0
        difference_weight = 0
        for row, target_score, desired_count in row_targets:
            score_cap = min(target_score, max_cell_score_limit)
            if not (0 <= row < grid_height(self.slot_count)):
                actual_count = 0
            else:
                actual_count = 0
                for col in range(GRID_SIZE):
                    if not is_valid_cell(row, col, self.slot_count):
                        continue
                    if (row, col) in occupied:
                        continue
                    cell_value = min(max(self.cell_scores[row][col], 0), max_cell_score_limit)
                    if cell_value == score_cap:
                        actual_count += 1
            matched = min(actual_count, desired_count)
            shortage = max(desired_count - actual_count, 0)
            difference = abs(actual_count - desired_count)
            matched_weight += matched * score_cap
            if actual_count >= desired_count:
                matched_rows += 1
            shortage_weight += shortage * score_cap
            difference_weight += difference * score_cap
        return (matched_weight, matched_rows, -shortage_weight, -difference_weight)


def ensure_not_cancelled(cancel_event: Optional[Event]) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise SolveCancelled("求解已中断")


def ensure_not_expired(deadline: Optional[float]) -> None:
    if deadline is not None and time.time() >= deadline:
        raise SolveTimeout("求解超时")


def ensure_active(cancel_event: Optional[Event], deadline: Optional[float]) -> None:
    ensure_not_cancelled(cancel_event)
    ensure_not_expired(deadline)


def grid_height(slot_count: int) -> int:
    return (slot_count + GRID_SIZE - 1) // GRID_SIZE


def is_valid_cell(row: int, col: int, slot_count: int) -> bool:
    return 0 <= col < GRID_SIZE and 0 <= row < grid_height(slot_count) and (row * GRID_SIZE + col) < slot_count


def valid_positions(slot_count: int) -> List[Tuple[int, int]]:
    return [
        (row, col)
        for row in range(grid_height(slot_count))
        for col in range(GRID_SIZE)
        if is_valid_cell(row, col, slot_count)
    ]


def offset_to_coord(offset: int) -> Tuple[int, int]:
    dy = offset // GRID_SIZE
    dx = offset % GRID_SIZE
    if dx > 3:
        dx -= GRID_SIZE
        dy += 1
    return dx, dy


def rotate_point(dx: int, dy: int) -> Tuple[int, int]:
    return -dy, dx


def rotate_keyword(key: str) -> str:
    rotation_map = {
        "ROW": "COL",
        "COL": "ROW",
        "TOP": "RIGHT",
        "RIGHT": "BOTTOM",
        "BOTTOM": "LEFT",
        "LEFT": "TOP",
        "SLASH": "BACK_SLASH",
        "BACK_SLASH": "SLASH",
    }
    return rotation_map.get(key, key)


def get_rotated_directions(tablet: Tablet, rotation: int) -> List[Tuple[object, object]]:
    directions = list(tablet.directions)
    if rotation == 0:
        converted = []
        for key, value in directions:
            if isinstance(key, int):
                converted.append((offset_to_coord(key), value))
            else:
                converted.append((key, value))
        return converted

    current = directions
    for _ in range(rotation):
        rotated = []
        for key, value in current:
            if isinstance(key, int):
                dx, dy = offset_to_coord(key)
                new_key = rotate_point(dx, dy)
            elif isinstance(key, tuple):
                new_key = rotate_point(key[0], key[1])
            elif isinstance(key, str):
                new_key = rotate_keyword(key)
            else:
                new_key = key
            rotated.append((new_key, value))
        current = rotated
    return list(current)


def line_cells(kind: str, row: int, col: int, slot_count: int) -> Iterable[Tuple[int, int]]:
    if kind == "ROW":
        for c in range(GRID_SIZE):
            if is_valid_cell(row, c, slot_count):
                yield row, c
    elif kind == "COL":
        for r in range(grid_height(slot_count)):
            if is_valid_cell(r, col, slot_count):
                yield r, col
    elif kind == "TOP":
        for c in range(GRID_SIZE):
            if is_valid_cell(0, c, slot_count):
                yield 0, c
    elif kind == "BOTTOM":
        for c in range(GRID_SIZE):
            for r in range(grid_height(slot_count) - 1, -1, -1):
                if is_valid_cell(r, c, slot_count):
                    yield r, c
                    break
    elif kind == "LEFT":
        for r in range(grid_height(slot_count)):
            for c in range(GRID_SIZE):
                if is_valid_cell(r, c, slot_count):
                    yield r, c
                    break
    elif kind == "RIGHT":
        for r in range(grid_height(slot_count)):
            for c in range(GRID_SIZE - 1, -1, -1):
                if is_valid_cell(r, c, slot_count):
                    yield r, c
                    break
    elif kind == "SLASH":
        total = row + col
        for r in range(grid_height(slot_count)):
            c = total - r
            if is_valid_cell(r, c, slot_count):
                yield r, c
    elif kind == "BACK_SLASH":
        delta = row - col
        for r in range(grid_height(slot_count)):
            c = r - delta
            if is_valid_cell(r, c, slot_count):
                yield r, c


def evaluate(
    placements: Sequence[Placement],
    max_cell_score_limit: int = DEFAULT_MAX_CELL_SCORE,
    slot_count: int = BASE_SLOT_COUNT,
) -> Solution:
    occupied = {(p.row, p.col) for p in placements}
    scores = [[0 for _ in range(GRID_SIZE)] for _ in range(grid_height(slot_count))]
    unlock_count = 0

    for placement in placements:
        for key, value in get_rotated_directions(placement.tablet, placement.rotation):
            if isinstance(key, tuple):
                target_row = placement.row + key[1]
                target_col = placement.col + key[0]
                if is_valid_cell(target_row, target_col, slot_count):
                    if value == "UNLOCK":
                        unlock_count += 1
                    elif isinstance(value, int):
                        scores[target_row][target_col] += value
            elif isinstance(key, str) and key in SPECIAL_KEYS:
                targets = list(line_cells(key, placement.row, placement.col, slot_count))
                if value == "UNLOCK":
                    unlock_count += sum(
                        1
                        for target_row, target_col in targets
                        if (target_row, target_col) != (placement.row, placement.col)
                    )
                elif isinstance(value, int):
                    for target_row, target_col in targets:
                        if (target_row, target_col) == (placement.row, placement.col):
                            continue
                        scores[target_row][target_col] += value

    total_score = 0
    positive_score = 0
    raw_score = 0
    covered_bonus = 0
    max_cell_score = 0
    for r, c in valid_positions(slot_count):
            capped_score = min(scores[r][c], max_cell_score_limit)
            raw_score += capped_score
            if (r, c) in occupied:
                if capped_score > 0:
                    covered_bonus += capped_score
                continue
            total_score += capped_score
            if capped_score > 0:
                positive_score += capped_score
            if capped_score > max_cell_score:
                max_cell_score = capped_score

    return Solution(
        score=total_score,
        positive_score=positive_score,
        raw_score=raw_score,
        covered_bonus=covered_bonus,
        max_cell_score=max_cell_score,
        unlock_count=unlock_count,
        slot_count=slot_count,
        placements=list(placements),
        cell_scores=scores,
    )


def better_solution(
    candidate: Solution,
    current: Optional[Solution],
    tie_break_mode: str = "default",
    max_cell_score_limit: int = DEFAULT_MAX_CELL_SCORE,
    target_rules: Optional[Sequence[Tuple[int, int]]] = None,
    cell_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
    row_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
) -> bool:
    if current is None:
        return True
    if cell_targets:
        return (
            candidate.score,
            candidate.target_cell_signature(cell_targets, max_cell_score_limit),
            candidate.target_row_signature(row_targets, max_cell_score_limit) if row_targets else (),
            candidate.target_profile_signature(target_rules, max_cell_score_limit) if target_rules else (),
            candidate.max_cell_score,
            -candidate.covered_bonus,
            candidate.raw_score,
            candidate.positive_score,
            candidate.unlock_count,
        ) > (
            current.score,
            current.target_cell_signature(cell_targets, max_cell_score_limit),
            current.target_row_signature(row_targets, max_cell_score_limit) if row_targets else (),
            current.target_profile_signature(target_rules, max_cell_score_limit) if target_rules else (),
            current.max_cell_score,
            -current.covered_bonus,
            current.raw_score,
            current.positive_score,
            current.unlock_count,
        )
    if row_targets:
        return (
            candidate.score,
            candidate.target_row_signature(row_targets, max_cell_score_limit),
            candidate.target_profile_signature(target_rules, max_cell_score_limit) if target_rules else (),
            candidate.max_cell_score,
            -candidate.covered_bonus,
            candidate.raw_score,
            candidate.positive_score,
            candidate.unlock_count,
        ) > (
            current.score,
            current.target_row_signature(row_targets, max_cell_score_limit),
            current.target_profile_signature(target_rules, max_cell_score_limit) if target_rules else (),
            current.max_cell_score,
            -current.covered_bonus,
            current.raw_score,
            current.positive_score,
            current.unlock_count,
        )
    if target_rules:
        return (
            candidate.score,
            candidate.target_profile_signature(target_rules, max_cell_score_limit),
            candidate.max_cell_score,
            -candidate.covered_bonus,
            candidate.raw_score,
            candidate.positive_score,
            candidate.unlock_count,
        ) > (
            current.score,
            current.target_profile_signature(target_rules, max_cell_score_limit),
            current.max_cell_score,
            -current.covered_bonus,
            current.raw_score,
            current.positive_score,
            current.unlock_count,
        )
    if tie_break_mode == "capped_cells":
        return (
            candidate.score,
            candidate.high_score_band_signature(max_cell_score_limit),
            candidate.max_cell_score,
            -candidate.covered_bonus,
            candidate.raw_score,
            candidate.positive_score,
            candidate.unlock_count,
        ) > (
            current.score,
            current.high_score_band_signature(max_cell_score_limit),
            current.max_cell_score,
            -current.covered_bonus,
            current.raw_score,
            current.positive_score,
            current.unlock_count,
        )
    if tie_break_mode == "high_distribution":
        return (
            candidate.score,
            candidate.gradient_histogram_signature(max_cell_score_limit),
            candidate.dense_priority_signature(),
            candidate.max_cell_score,
            -candidate.covered_bonus,
            candidate.raw_score,
            candidate.positive_score,
            candidate.unlock_count,
        ) > (
            current.score,
            current.gradient_histogram_signature(max_cell_score_limit),
            current.dense_priority_signature(),
            current.max_cell_score,
            -current.covered_bonus,
            current.raw_score,
            current.positive_score,
            current.unlock_count,
        )
    return (
        candidate.score,
        candidate.max_cell_score,
        -candidate.covered_bonus,
        candidate.raw_score,
        candidate.positive_score,
        candidate.unlock_count,
    ) > (
        current.score,
        current.max_cell_score,
        -current.covered_bonus,
        current.raw_score,
        current.positive_score,
        current.unlock_count,
    )


def expand_counts(tablet_counts: Dict[str, int]) -> List[Tablet]:
    tablets: List[Tablet] = []
    for name, count in tablet_counts.items():
        if count <= 0:
            continue
        tablet = get_tablet(name)
        tablets.extend([tablet] * count)
    return tablets


def candidate_rotations(tablet: Tablet) -> range:
    return range(4) if tablet.turnable else range(1)


def placement_allowed(tablet: Tablet, row: int, col: int, slot_count: int) -> bool:
    if not is_valid_cell(row, col, slot_count):
        return False
    if tablet.constraint == "last_row":
        for check_row in range(row + 1, grid_height(slot_count)):
            if is_valid_cell(check_row, col, slot_count):
                return False
        return True
    if tablet.constraint == "first_row":
        return row == 0
    if tablet.constraint == "first_or_last_col":
        return col in {0, GRID_SIZE - 1}
    return True


def standalone_value(tablet: Tablet, rotation: int, slot_count: int = BASE_SLOT_COUNT) -> int:
    center_row = min(grid_height(slot_count) // 2, grid_height(slot_count) - 1)
    center_col = GRID_SIZE // 2
    if not placement_allowed(tablet, center_row, center_col, slot_count):
        candidates = [
            (row, col)
            for row, col in valid_positions(slot_count)
            if placement_allowed(tablet, row, col, slot_count)
        ]
        if not candidates:
            return -10**9
        row, col = candidates[0]
        placement = Placement(tablet, row, col, rotation)
        return evaluate([placement], slot_count=slot_count).score
    placement = Placement(tablet, center_row, center_col, rotation)
    return evaluate([placement], slot_count=slot_count).score


def sort_tablets(tablets: Sequence[Tablet], rng: random.Random, slot_count: int = BASE_SLOT_COUNT) -> List[Tablet]:
    decorated = []
    for tablet in tablets:
        best = max(standalone_value(tablet, rot, slot_count=slot_count) for rot in candidate_rotations(tablet))
        decorated.append((best, rng.random(), tablet))
    decorated.sort(key=lambda item: (-item[0], item[1]))
    return [tablet for _, _, tablet in decorated]


def greedy_initial_solution(
    tablets: Sequence[Tablet],
    rng: random.Random,
    max_cell_score_limit: int = DEFAULT_MAX_CELL_SCORE,
    tie_break_mode: str = "default",
    slot_count: int = BASE_SLOT_COUNT,
    cancel_event: Optional[Event] = None,
    target_rules: Optional[Sequence[Tuple[int, int]]] = None,
    deadline: Optional[float] = None,
    cell_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
    row_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
) -> Solution:
    placements: List[Placement] = []
    occupied = set()

    for tablet in sort_tablets(tablets, rng, slot_count=slot_count):
        ensure_active(cancel_event, deadline)
        best_candidate: Optional[Placement] = None
        best_solution: Optional[Solution] = None

        row_order = list(range(grid_height(slot_count)))
        col_order = list(range(GRID_SIZE))
        rng.shuffle(row_order)
        rng.shuffle(col_order)

        for row in row_order:
            for col in col_order:
                ensure_active(cancel_event, deadline)
                if (row, col) in occupied:
                    continue
                if not placement_allowed(tablet, row, col, slot_count):
                    continue
                for rotation in candidate_rotations(tablet):
                    candidate = Placement(tablet, row, col, rotation)
                    solution = evaluate(
                        [*placements, candidate],
                        max_cell_score_limit=max_cell_score_limit,
                        slot_count=slot_count,
                    )
                    if better_solution(
                        solution,
                        best_solution,
                        tie_break_mode,
                        max_cell_score_limit,
                        target_rules,
                        cell_targets,
                        row_targets,
                    ):
                        best_solution = solution
                        best_candidate = candidate

        if best_candidate is None:
            raise ValueError("石板数量超过当前背包可容纳上限")

        placements.append(best_candidate)
        occupied.add((best_candidate.row, best_candidate.col))

    return evaluate(placements, max_cell_score_limit=max_cell_score_limit, slot_count=slot_count)


def improve_solution(
    initial: Solution,
    rng: random.Random,
    time_limit: float,
    max_cell_score_limit: int = DEFAULT_MAX_CELL_SCORE,
    tie_break_mode: str = "default",
    slot_count: int = BASE_SLOT_COUNT,
    cancel_event: Optional[Event] = None,
    target_rules: Optional[Sequence[Tuple[int, int]]] = None,
    deadline: Optional[float] = None,
    cell_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
    row_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
) -> Solution:
    best = initial
    current = initial
    local_deadline = time.time() + time_limit
    if deadline is not None:
        local_deadline = min(local_deadline, deadline)

    while time.time() < local_deadline:
        ensure_active(cancel_event, deadline)
        improved = False

        for index, placement in enumerate(current.placements):
            ensure_active(cancel_event, deadline)
            others = current.placements[:index] + current.placements[index + 1 :]
            occupied = {(p.row, p.col) for p in others}
            local_best = current
            local_best_placement = placement

            for row in range(grid_height(slot_count)):
                for col in range(GRID_SIZE):
                    ensure_active(cancel_event, deadline)
                    if (row, col) in occupied:
                        continue
                    if not placement_allowed(placement.tablet, row, col, slot_count):
                        continue
                    for rotation in candidate_rotations(placement.tablet):
                        candidate_placement = Placement(placement.tablet, row, col, rotation)
                        candidate_solution = evaluate(
                            [*others, candidate_placement],
                            max_cell_score_limit=max_cell_score_limit,
                            slot_count=slot_count,
                        )
                        if better_solution(
                            candidate_solution,
                            local_best,
                            tie_break_mode,
                            max_cell_score_limit,
                            target_rules,
                            cell_targets,
                            row_targets,
                        ):
                            local_best = candidate_solution
                            local_best_placement = candidate_placement

            if better_solution(
                local_best,
                current,
                tie_break_mode,
                max_cell_score_limit,
                target_rules,
                cell_targets,
                row_targets,
            ):
                new_placements = others + [local_best_placement]
                current = evaluate(new_placements, max_cell_score_limit=max_cell_score_limit, slot_count=slot_count)
                if better_solution(
                    current,
                    best,
                    tie_break_mode,
                    max_cell_score_limit,
                    target_rules,
                    cell_targets,
                    row_targets,
                ):
                    best = current
                improved = True
                break

        if improved:
            continue

        shuffled = current.placements[:]
        rng.shuffle(shuffled)
        current = evaluate(shuffled, max_cell_score_limit=max_cell_score_limit, slot_count=slot_count)
        break

    return best


def upper_bound(placed: Sequence[Placement], remaining: Sequence[Tablet], slot_count: int = BASE_SLOT_COUNT) -> int:
    current_score = evaluate(placed, slot_count=slot_count).score
    optimistic = current_score
    for tablet in remaining:
        optimistic += max(standalone_value(tablet, rot, slot_count=slot_count) for rot in candidate_rotations(tablet))
    return optimistic


def exact_search(
    tablets: Sequence[Tablet],
    max_cell_score_limit: int = DEFAULT_MAX_CELL_SCORE,
    tie_break_mode: str = "default",
    slot_count: int = BASE_SLOT_COUNT,
    cancel_event: Optional[Event] = None,
    target_rules: Optional[Sequence[Tuple[int, int]]] = None,
    deadline: Optional[float] = None,
    cell_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
    row_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
) -> Solution:
    ordered = sorted(
        tablets,
        key=lambda tablet: max(standalone_value(tablet, rot, slot_count=slot_count) for rot in candidate_rotations(tablet)),
        reverse=True,
    )
    best = Solution(
        score=-10**9,
        positive_score=0,
        raw_score=-10**9,
        covered_bonus=10**9,
        max_cell_score=-10**9,
        unlock_count=0,
        slot_count=slot_count,
        placements=[],
        cell_scores=[[0] * GRID_SIZE for _ in range(grid_height(slot_count))],
    )

    def dfs(index: int, placements: List[Placement], occupied: set[Tuple[int, int]]) -> None:
        nonlocal best
        ensure_active(cancel_event, deadline)
        if index == len(ordered):
            solution = evaluate(placements, max_cell_score_limit=max_cell_score_limit, slot_count=slot_count)
            if better_solution(
                solution,
                best,
                tie_break_mode,
                max_cell_score_limit,
                target_rules,
                cell_targets,
                row_targets,
            ):
                best = solution
            return

        if upper_bound(placements, ordered[index:], slot_count=slot_count) <= best.score:
            return

        tablet = ordered[index]
        candidates: List[Tuple[int, Placement]] = []
        for row in range(grid_height(slot_count)):
            for col in range(GRID_SIZE):
                ensure_active(cancel_event, deadline)
                if (row, col) in occupied:
                    continue
                if not placement_allowed(tablet, row, col, slot_count):
                    continue
                for rotation in candidate_rotations(tablet):
                    placement = Placement(tablet, row, col, rotation)
                    score = evaluate(
                        [*placements, placement],
                        max_cell_score_limit=max_cell_score_limit,
                        slot_count=slot_count,
                    ).score
                    candidates.append((score, placement))
        candidates.sort(key=lambda item: item[0], reverse=True)

        for _, placement in candidates:
            placements.append(placement)
            occupied.add((placement.row, placement.col))
            dfs(index + 1, placements, occupied)
            occupied.remove((placement.row, placement.col))
            placements.pop()

    dfs(0, [], set())
    return best


def solve_tablets(
    tablet_counts: Dict[str, int],
    *,
    seed: int = 42,
    restarts: int = 24,
    local_search_seconds: float = 0.15,
    max_cell_score_limit: int = DEFAULT_MAX_CELL_SCORE,
    tie_break_mode: str = "default",
    slot_count: int = BASE_SLOT_COUNT,
    cancel_event: Optional[Event] = None,
    target_rules: Optional[Sequence[Tuple[int, int]]] = None,
    max_total_seconds: float = DEFAULT_MAX_SOLVE_SECONDS,
    cell_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
    row_targets: Optional[Sequence[Tuple[int, int, int]]] = None,
) -> Solution:
    deadline = time.time() + max_total_seconds if max_total_seconds > 0 else None
    ensure_active(cancel_event, deadline)
    tablets = expand_counts(tablet_counts)
    if not tablets:
        return evaluate([], max_cell_score_limit=max_cell_score_limit, slot_count=slot_count)
    if len(tablets) > slot_count:
        raise ValueError(f"石板总数不能超过 {slot_count}")

    if len(tablets) <= 7:
        return exact_search(
            tablets,
            max_cell_score_limit=max_cell_score_limit,
            tie_break_mode=tie_break_mode,
            slot_count=slot_count,
            cancel_event=cancel_event,
            target_rules=target_rules,
            deadline=deadline,
            cell_targets=cell_targets,
            row_targets=row_targets,
        )

    rng = random.Random(seed)
    best: Optional[Solution] = None
    for _ in range(restarts):
        ensure_active(cancel_event, deadline)
        initial = greedy_initial_solution(
            tablets,
            rng,
            max_cell_score_limit=max_cell_score_limit,
            tie_break_mode=tie_break_mode,
            slot_count=slot_count,
            cancel_event=cancel_event,
            target_rules=target_rules,
            deadline=deadline,
            cell_targets=cell_targets,
            row_targets=row_targets,
        )
        candidate = improve_solution(
            initial,
            rng,
            local_search_seconds,
            max_cell_score_limit=max_cell_score_limit,
            tie_break_mode=tie_break_mode,
            slot_count=slot_count,
            cancel_event=cancel_event,
            target_rules=target_rules,
            deadline=deadline,
            cell_targets=cell_targets,
            row_targets=row_targets,
        )
        if better_solution(
            candidate,
            best,
            tie_break_mode,
            max_cell_score_limit,
            target_rules,
            cell_targets,
            row_targets,
        ):
            best = candidate

    if best is None:
        raise RuntimeError("求解失败")
    return best


def parse_counts(items: Sequence[str]) -> Dict[str, int]:
    result: Dict[str, int] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"参数格式错误: {item}，应为 石板名=数量")
        name, raw_count = item.split("=", 1)
        count = int(raw_count)
        result[name] = result.get(name, 0) + count
    return result


def render_placements(placements: Sequence[Placement]) -> str:
    lines = []
    for placement in sorted(placements, key=lambda p: (p.row, p.col, p.tablet.chinese_name)):
        lines.append(
            f"- {placement.tablet.chinese_name}: row={placement.row}, col={placement.col}, rotation={placement.rotation}, image={placement.tablet.image_path}"
        )
    return "\n".join(lines)


def placements_from_payload(items: Sequence[Dict[str, int | str]]) -> List[Placement]:
    placements: List[Placement] = []
    for item in items:
        name = str(item["name"])
        row = int(item["row"])
        col = int(item["col"])
        rotation = int(item.get("rotation", 0))
        placements.append(Placement(get_tablet(name), row, col, rotation))
    return placements


def solution_to_dict(solution: Solution) -> Dict[str, object]:
    return {
        "score": solution.score,
        "positive_score": solution.positive_score,
        "raw_score": solution.raw_score,
        "covered_bonus": solution.covered_bonus,
        "max_cell_score": solution.max_cell_score,
        "unlock_count": solution.unlock_count,
        "dense_priority_signature": list(solution.dense_priority_signature()),
        "slot_count": solution.slot_count,
        "placements": [
            {
                "name": placement.tablet.chinese_name,
                "row": placement.row,
                "col": placement.col,
                "rotation": placement.rotation,
                "image_path": str(placement.tablet.image_path),
            }
            for placement in solution.placements
        ],
        "cell_scores": solution.cell_scores,
        "layout": solution.render_layout(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sephiria 石板 5x6 起始背包独立求解器")
    parser.add_argument("tablets", nargs="+", help="石板输入，格式如 遮阳=3 希望=2")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    parser.add_argument("--restarts", type=int, default=24, help="启发式重启次数")
    parser.add_argument("--seconds", type=float, default=0.15, help="每次局部搜索秒数")
    parser.add_argument("--max-cell", type=int, default=DEFAULT_MAX_CELL_SCORE, help="单格增幅上限")
    parser.add_argument(
        "--tie-break",
        choices=["default", "capped_cells", "high_distribution"],
        default="default",
        help="同分时的偏好策略",
    )
    args = parser.parse_args()

    counts = parse_counts(args.tablets)
    solution = solve_tablets(
        counts,
        seed=args.seed,
        restarts=args.restarts,
        local_search_seconds=args.seconds,
        max_cell_score_limit=args.max_cell,
        tie_break_mode=args.tie_break,
    )

    print(f"总分: {solution.score}")
    print(f"正向总分: {solution.positive_score}")
    print(f"UNLOCK 数: {solution.unlock_count}")
    print("\n布局:")
    print(solution.render_layout())
    print("\n每格增幅:")
    print(solution.render_scores())
    print("\n摆放明细:")
    print(render_placements(solution.placements))


if __name__ == "__main__":
    main()
