"""Integrated tiny-grid Builderment search using the new propagators."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Mapping

from .maxflow import topology_maxflow
from .piece_support import propagate_piece_choices
from .reachability import propagate_active_tiles
from .reference.builderment.check import check
from .reference.builderment.design import Design
from .reference.builderment.pieces import accepts, push_dirs
from .relaxation import topology_flow_relaxation
from .topology import IncrementalTopology


@dataclass(frozen=True)
class SearchStats:
    nodes: int
    branch_decisions: int
    port_failures: int
    reachability_failures: int
    maxflow_calls: int
    maxflow_failures: int
    lp_calls: int
    lp_failures: int
    lp_peak_rows: int
    lp_generated_pairs: int
    exact_checks: int
    exact_rejections: int
    memo_hits: int
    piece_choices_removed: int


@dataclass(frozen=True)
class SearchResult:
    solutions: tuple[tuple[tuple[tuple[int, int], str], ...], ...]
    stats: SearchStats


def _exact_q(value) -> Fraction:
    if isinstance(value, (bool, float)):
        raise TypeError("rate must be an exact integer or rational value")
    return Fraction(value)


class BuildermentSearch:
    """Complete DFS for a fixed grid with multiple inputs, outputs and commodities.

    Each input is a distinct commodity. In mix mode, every output must receive
    an equal fraction of every input, matching the independent Builderment
    checker. This remains a small-grid research engine, not a production solver.
    """

    def __init__(
        self,
        width: int,
        height: int,
        domains: Mapping[tuple[int, int], Iterable[str | None]],
        input_ports: Iterable[tuple[tuple[int, int], int]],
        output_ports: Iterable[tuple[tuple[int, int], int]],
        *,
        rates: Iterable[object] | None = None,
    ):
        self.topology = IncrementalTopology(width, height, domains)
        self.input_ports = tuple(input_ports)
        self.output_ports = tuple(output_ports)
        if not self.input_ports or not self.output_ports:
            raise ValueError("at least one input and one output port are required")
        for port in self.input_ports + self.output_ports:
            if (
                not isinstance(port, tuple) or len(port) != 2
                or port[0] not in self.topology.domains or port[1] not in range(4)
            ):
                raise ValueError("ports must reference a grid cell and direction 0..3")
        if rates is None:
            default_rate = min(Fraction(1), Fraction(len(self.output_ports), len(self.input_ports)))
            self.rates = tuple(default_rate for _ in self.input_ports)
        else:
            self.rates = tuple(_exact_q(rate) for rate in rates)
        if len(self.rates) != len(self.input_ports) or any(rate <= 0 for rate in self.rates):
            raise ValueError("rates must contain one positive exact value per input")

        self.ncom = len(self.input_ports)
        self.source_cells = {p for p, _d in self.input_ports}
        self.sink_cells = {p for p, _d in self.output_ports}
        self.sources = {p: [Fraction(0)] * self.ncom for p in self.source_cells}
        for i, (p, _d) in enumerate(self.input_ports):
            self.sources[p][i] += self.rates[i]
        self.sinks = {p: [Fraction(0)] * self.ncom for p in self.sink_cells}
        for p, _d in self.output_ports:
            for i, rate in enumerate(self.rates):
                self.sinks[p][i] += rate / len(self.output_ports)
        self.source_supply = {
            p: sum(vector, Fraction(0)) for p, vector in self.sources.items()
        }
        self.sink_demand = {
            p: sum(vector, Fraction(0)) for p, vector in self.sinks.items()
        }
        self._stats: dict[str, int] = {}
        self._seen: set[tuple] = set()
        self._solutions: set[tuple] = set()
        self._solution_limit: int | None = None
        self._stopped = False

    def _reset(self, solution_limit: int | None):
        self._stats = {
            "nodes": 0,
            "branch_decisions": 0,
            "port_failures": 0,
            "reachability_failures": 0,
            "maxflow_calls": 0,
            "maxflow_failures": 0,
            "lp_calls": 0,
            "lp_failures": 0,
            "lp_peak_rows": 0,
            "lp_generated_pairs": 0,
            "exact_checks": 0,
            "exact_rejections": 0,
            "memo_hits": 0,
            "piece_choices_removed": 0,
        }
        self._seen.clear()
        self._solutions.clear()
        self._solution_limit = solution_limit
        self._stopped = False

    @staticmethod
    def _domain_key(domain):
        return tuple(sorted(domain, key=lambda value: (value is None, "" if value is None else value)))

    def _state_signature(self):
        return tuple(
            (cell, self._domain_key(domain))
            for cell, domain in sorted(self.topology.domains.items())
        )

    def _port_propagate(self) -> bool:
        for cell, direction in self.input_ports:
            domain = self.topology.domains[cell]
            allowed = {
                code for code in domain
                if code is not None and accepts(code, direction)
            }
            if not allowed:
                return False
            if allowed != domain:
                self.topology.narrow(cell, allowed)
        for cell, direction in self.output_ports:
            domain = self.topology.domains[cell]
            allowed = {
                code for code in domain
                if code is not None and direction in push_dirs(code)
            }
            if not allowed:
                return False
            if allowed != domain:
                self.topology.narrow(cell, allowed)
        return True

    def _branch_cell(self):
        candidates = [
            cell for cell, domain in self.topology.domains.items()
            if len(domain) > 1
        ]
        if not candidates:
            return None
        degree = {cell: 0 for cell in self.topology.domains}
        for p, q, _d in (
            self.topology.possible_links()
            + self.topology.possible_underground_links()
        ):
            degree[p] += 1
            degree[q] += 1
        return min(
            candidates,
            key=lambda cell: (
                len(self.topology.domains[cell]),
                -degree[cell],
                cell,
            ),
        )

    @staticmethod
    def _value_order(domain):
        return sorted(
            domain,
            key=lambda code: (
                code is None,
                0 if code is None else -len(push_dirs(code)),
                "" if code is None else code,
            ),
        )

    def _record_solution(self):
        layout = {
            cell: next(iter(domain))
            for cell, domain in self.topology.domains.items()
            if next(iter(domain)) is not None
        }
        design = Design(layout)
        self._stats["exact_checks"] += 1
        try:
            report = check(
                design,
                list(self.input_ports),
                list(self.output_ports),
                rates=list(self.rates),
                mix=True,
            )
        except ValueError:
            report = {"ok": False}
        if not report["ok"]:
            self._stats["exact_rejections"] += 1
            return
        signature = tuple(sorted(layout.items()))
        self._solutions.add(signature)
        if self._solution_limit is not None and len(self._solutions) >= self._solution_limit:
            self._stopped = True

    def _dfs(self):
        if self._stopped:
            return
        self._stats["nodes"] += 1
        entry_mark = self.topology.mark()
        try:
            if not self._port_propagate():
                self._stats["port_failures"] += 1
                return

            support = propagate_piece_choices(
                self.topology, self.source_cells, self.sink_cells
            )
            self._stats["piece_choices_removed"] += len(support.removed_choices)
            if not support.feasible:
                self._stats["reachability_failures"] += 1
                return

            self._stats["maxflow_calls"] += 1
            maxflow = topology_maxflow(
                self.topology,
                self.source_supply,
                self.sink_demand,
            )
            if not maxflow.feasible:
                self._stats["maxflow_failures"] += 1
                return

            self._stats["lp_calls"] += 1
            lp = topology_flow_relaxation(
                self.topology, self.sources, self.sinks, ncom=self.ncom
            )
            self._stats["lp_peak_rows"] = max(
                self._stats["lp_peak_rows"],
                int(lp.projection_stats.get("peak_rows", 0)),
            )
            self._stats["lp_generated_pairs"] += int(
                lp.projection_stats.get("generated_pairs", 0)
            )
            if not lp.feasible:
                self._stats["lp_failures"] += 1
                return

            signature = self._state_signature()
            if signature in self._seen:
                self._stats["memo_hits"] += 1
                return
            self._seen.add(signature)

            cell = self._branch_cell()
            if cell is None:
                self._record_solution()
                return

            for value in self._value_order(self.topology.domains[cell]):
                branch_mark = self.topology.mark()
                self.topology.narrow(cell, {value})
                self._stats["branch_decisions"] += 1
                self._dfs()
                self.topology.restore(branch_mark)
                if self._stopped:
                    return
        finally:
            self.topology.restore(entry_mark)

    def solve(self, *, solution_limit: int | None = None) -> SearchResult:
        if solution_limit is not None and solution_limit < 1:
            raise ValueError("solution_limit must be positive or None")
        self._reset(solution_limit)
        self._dfs()
        stats = SearchStats(**self._stats)
        solutions = tuple(sorted(self._solutions))
        return SearchResult(solutions, stats)



class TinyBuildermentSearch(BuildermentSearch):
    """Backward-compatible one-input/one-output search convenience wrapper."""

    def __init__(
        self,
        width: int,
        height: int,
        domains: Mapping[tuple[int, int], Iterable[str | None]],
        input_port: tuple[tuple[int, int], int],
        output_port: tuple[tuple[int, int], int],
        *,
        rate=1,
    ):
        super().__init__(
            width,
            height,
            domains,
            [input_port],
            [output_port],
            rates=[rate],
        )
