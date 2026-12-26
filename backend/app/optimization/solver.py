from __future__ import annotations

from collections import Counter
from decimal import Decimal
from time import perf_counter

from ortools.sat.python import cp_model


def to_units(value: float | str, unit: str) -> int:
    scale = 100 if unit == 'cm' else 10
    scaled = Decimal(str(value)) * scale
    if not scaled.is_finite() or scaled != scaled.to_integral_value():
        raise ValueError(f'Précision maximale : {2 if unit == "cm" else 1} décimale(s) en {unit}')
    return int(scaled)


def summarize(bins: list[list[int]], orders: list[dict], width: int, elapsed: float, status: str) -> dict:
    groups = Counter(tuple(sorted(Counter(b).items())) for b in bins)
    plans = []
    for pattern, repetitions in groups.items():
        pieces = [{'order_index': i, 'reference': orders[i]['reference'], 'width': orders[i]['width'], 'quantity': n} for i, n in pattern]
        used = sum(to_units(orders[i]['width'], orders[i]['unit']) * n for i, n in pattern)
        plans.append({'pieces': pieces, 'repetitions': repetitions, 'used': used / (100 if orders[0]['unit'] == 'cm' else 10), 'waste': (width-used) / (100 if orders[0]['unit'] == 'cm' else 10)})
    available = width * len(bins)
    used = sum(to_units(o['width'], o['unit']) * o['quantity'] for o in orders)
    scale = 100 if orders[0]['unit'] == 'cm' else 10
    return {'status': status, 'rolls': len(bins), 'pieces': sum(o['quantity'] for o in orders), 'available': available / scale, 'used': used / scale, 'waste': (available-used) / scale, 'utilization': round(100*used/available, 2) if available else 0, 'waste_rate': round(100*(available-used)/available, 2) if available else 0, 'elapsed_ms': round(elapsed*1000, 2), 'plans': plans}


def ffd(width: int, sizes: list[int], quantities: list[int]) -> list[list[int]]:
    pieces = sorted(((-sizes[i], i) for i, q in enumerate(quantities) for _ in range(q)))
    bins: list[list[int]] = []
    remaining: list[int] = []
    for neg_size, index in pieces:
        size = -neg_size
        place = next((j for j, rest in enumerate(remaining) if rest >= size), None)
        if place is None:
            bins.append([index]); remaining.append(width-size)
        else:
            bins[place].append(index); remaining[place] -= size
    return bins


def solve(width: float, unit: str, orders: list[dict], algorithm: str = 'ortools', time_limit: float = 10) -> dict:
    start = perf_counter()
    width_int = to_units(width, unit)
    sizes = [to_units(o['width'], unit) for o in orders]
    quantities = [o['quantity'] for o in orders]
    if width_int <= 0 or not orders or any(s <= 0 or s > width_int or q <= 0 for s, q in zip(sizes, quantities)):
        raise ValueError('Largeurs et quantités invalides')
    normalized = [{**o, 'unit': unit} for o in orders]
    heuristic = ffd(width_int, sizes, quantities)
    if algorithm == 'ffd':
        return summarize(heuristic, normalized, width_int, perf_counter()-start, 'réalisable')
    pieces = sorted(((-sizes[i], i) for i, q in enumerate(quantities) for _ in range(q)))
    n, upper = len(pieces), len(heuristic)
    model = cp_model.CpModel()
    active = [model.NewBoolVar(f'bin_{b}') for b in range(upper)]
    assign = [[model.NewBoolVar(f'p_{p}_b_{b}') for b in range(upper)] for p in range(n)]
    for p in range(n):
        model.Add(sum(assign[p]) == 1)
    for b in range(upper):
        model.Add(sum(-pieces[p][0]*assign[p][b] for p in range(n)) <= width_int*active[b])
        if b:
            model.Add(active[b] <= active[b-1])
    for p in range(1, n):
        if pieces[p][1] == pieces[p-1][1]:
            model.Add(sum(b*assign[p][b] for b in range(upper)) >= sum(b*assign[p-1][b] for b in range(upper)))
    model.Minimize(sum(active))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    result = solver.Solve(model)
    if result not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return summarize(heuristic, normalized, width_int, perf_counter()-start, 'réalisable')
    bins = [[] for _ in range(sum(solver.Value(v) for v in active))]
    for p, (_, index) in enumerate(pieces):
        for b in range(len(bins)):
            if solver.Value(assign[p][b]):
                bins[b].append(index); break
    return summarize(bins, normalized, width_int, perf_counter()-start, 'optimal' if result == cp_model.OPTIMAL else 'réalisable')
