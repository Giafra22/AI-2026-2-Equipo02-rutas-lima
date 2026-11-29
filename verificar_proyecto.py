"""Pruebas contra Dijkstra (solo verificación; no técnica de la interfaz)."""
from heapq import heappop, heappush
from collections import deque
from algorithms import ALGORITHMS, path_distance, compare, comparison_rows, enumerate_routes
from graph_data import EDGES, POSITIONS, build_graph, heuristic, heuristic_scale


def dijkstra_distance(graph, start, goal):
    queue = [(0.0, start)]
    distances = {start: 0.0}
    while queue:
        cost, node = heappop(queue)
        if cost != distances[node]:
            continue
        if node == goal:
            return cost
        for other, weight in graph[node].items():
            candidate = cost + weight
            if candidate < distances.get(other, float("inf")):
                distances[other] = candidate
                heappush(queue, (candidate, other))
    return None


def minimum_hops(graph, start, goal):
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        node, hops = queue.popleft()
        if node == goal:
            return hops
        for other in graph[node]:
            if other not in seen:
                seen.add(other)
                queue.append((other, hops + 1))
    return None


def verify_graph(graph):
    checked = 0
    scale = heuristic_scale(graph)
    for start in graph:
        for goal in graph:
            optimum = dijkstra_distance(graph, start, goal)
            routes = enumerate_routes(graph, start, goal)
            route_paths = {tuple(route["path"]) for route in routes}
            assert len(routes) == len(route_paths)
            assert bool(routes) == (optimum is not None)
            if routes:
                assert routes[0]["distance"] == optimum
            for route in routes:
                assert route["path"][0] == start and route["path"][-1] == goal
                assert len(route["path"]) == len(set(route["path"]))
                assert route["distance"] == path_distance(graph, route["path"])
            for node in graph:
                for neighbor, weight in graph[node].items():
                    assert heuristic(node, goal, scale) <= weight + heuristic(neighbor, goal, scale) + 1e-9
            for name, algorithm in ALGORITHMS.items():
                result = algorithm(graph, start, goal)
                assert len(result.expanded) == len(set(result.expanded))
                if result.path:
                    assert result.path[0] == start and result.path[-1] == goal
                    assert len(result.path) == len(set(result.path))
                    assert all(b in graph[a] for a, b in zip(result.path, result.path[1:]))
                if name != "Ruta base":
                    assert bool(result.path) == (optimum is not None)
                if name == "A*":
                    assert path_distance(graph, result.path) == optimum
                if name == "BFS" and result.path:
                    assert len(result.path) - 1 == minimum_hops(graph, start, goal)
            checked += 1
    return checked


def run_checks():
    total = verify_graph(build_graph())
    for a, b, _ in EDGES:
        total += verify_graph(build_graph((a, b)))
    disconnected = {name: {} for name in POSITIONS}
    total += verify_graph(disconnected)
    edited = build_graph()
    edited["San Luis"]["San Borja"] = edited["San Borja"]["San Luis"] = .25
    total += verify_graph(edited)
    graph = build_graph()
    demo = compare(graph, "Santa Anita", "Miraflores", 100)
    assert demo["A*"]["distance"] == 20
    assert demo["BFS"]["distance"] == 23
    assert demo["Ruta base"]["distance"] == 23
    assert len(enumerate_routes(graph, "Miraflores", "Surco")) == 33
    assert len(enumerate_routes(build_graph(("Miraflores", "Surco")), "Miraflores", "Surco")) == 32
    assert enumerate_routes(graph, "Surco", "Surco") == [{"path": ["Surco"], "distance": 0.0}]
    # Caso pequeño cuya lista completa se conoce: comprueba el retroceso.
    diamond = {"a": {"b": 1, "c": 1}, "b": {"a": 1, "c": 1, "d": 1},
               "c": {"a": 1, "b": 1, "d": 1}, "d": {"b": 1, "c": 1}}
    assert {tuple(r["path"]) for r in enumerate_routes(diamond, "a", "d")} == {
        ("a", "b", "d"), ("a", "c", "d"), ("a", "b", "c", "d"), ("a", "c", "b", "d")}
    for row in comparison_rows(demo):
        assert row["Tiempo mediano (ms)"] >= 0 and row["Corridas"] == 100
    print(f"OK: {total} escenarios origen/destino; rutas válidas, BFS mínimo en conexiones y A* óptimo en distancia.")
    print("Escenario Santa Anita -> Miraflores:")
    for name, value in demo.items():
        print(f"{name}: {value['distance']} km; {len(value['result'].expanded)} nodos expandidos; {value['time_ms']:.4f} ms.")

    # Ejemplo solicitado en clase: menos conexiones puede costar más km.
    short_hops = ALGORITHMS["BFS"](graph, "El Agustino", "San Isidro").path
    short_km = ALGORITHMS["A*"](graph, "El Agustino", "San Isidro").path
    assert len(short_hops) - 1 == 2 and path_distance(graph, short_hops) == 14
    assert len(short_km) - 1 == 3 and path_distance(graph, short_km) == 13

    from traffic_model import (
        TRAIN_DAYS, VALID_DAYS, TEST_DAYS, HOURS,
        experiment, routing_comparison, route_benchmark,
    )
    assert not (set(TRAIN_DAYS) & set(VALID_DAYS))
    assert not (set(VALID_DAYS) & set(TEST_DAYS))
    assert not (set(TRAIN_DAYS) & set(TEST_DAYS))
    data, models, metrics, best = experiment()
    assert len(data) == 56 * len(HOURS) * len(EDGES)
    assert len(metrics) >= 2
    assert all(row["MAE prueba (min)"] >= 0 for row in metrics)
    assert best == min(metrics, key=lambda row: row["MAE validación (min)"])["Modelo"]
    cases = routing_comparison(data, models, best, 42, 18, "Santa Anita", "Miraflores")
    assert cases[0]["Km"] == 20 and cases[1]["Km"] == 21
    assert cases[1]["Tiempo real (min)"] < cases[0]["Tiempo real (min)"]
    assert cases[2]["Tiempo real (min)"] <= cases[1]["Tiempo real (min)"]
    benchmark = route_benchmark(data, models, best)
    assert all(row["Casos"] == 336 for row in benchmark)
    print("OK: ejemplo de 14 km / 2 conexiones vs 13 km / 3 conexiones.")
    print("OK: 5712 tiempos sintéticos, partición cronológica y comparación sobre 336 casos.")


if __name__ == "__main__":
    run_checks()
