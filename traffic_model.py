"""Parte 2: regresión de tiempos de tramos con datos SINTÉTICOS.

Cada observación representa un tramo, una fecha y una hora. Los días futuros
42-55 quedan reservados para una prueba temporal independiente. Ningún modelo
recibe el tiempo real del tramo que intenta predecir.
"""

from datetime import date, timedelta
from functools import lru_cache
from random import Random

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

from graph_data import EDGES, build_graph
from algorithms import astar, path_distance


START_DATE = date(2026, 1, 5)  # lunes, origen arbitrario de la simulación
HOURS = (7, 9, 12, 15, 18, 21)
TRAIN_DAYS, VALID_DAYS, TEST_DAYS = range(0, 35), range(35, 42), range(42, 56)
FEATURES = ["tramo", "km", "hora", "dia_semana"]
MODELS = ("Regresión lineal", "KNN", "Árbol de decisión")


def edge_name(a, b):
    return " | ".join(sorted((a, b)))


def generate_data():
    """Genera 56 días x 6 horas x 17 tramos (5712 observaciones)."""
    rng = Random(2026)
    rows = []
    for day in range(56):
        day_date = START_DATE + timedelta(days=day)
        weekday = day_date.weekday()
        for hour in HOURS:
            rush = 1.0 if hour in (7, 9, 18) and weekday < 5 else 0.0
            weekend = 1.0 if weekday >= 5 else 0.0
            for index, (a, b, km) in enumerate(EDGES):
                # Tramos distintos responden de forma distinta a hora/día.
                corridor = (index % 5) / 4.0
                downtown = 1.0 if ("Cercado de Lima" in (a, b) or
                                   "San Isidro" in (a, b)) else 0.0
                minutes = (km * (1.8 + 0.22 * corridor)
                           + rush * (2.0 + 4.5 * corridor + 4.0 * downtown)
                           + weekend * (0.7 + 0.5 * downtown)
                           + (1.2 if hour == 21 else 0)
                           + (day % 7) * 0.07
                           + rng.uniform(-0.5, 0.5))
                rows.append({"dia": day, "fecha": day_date.isoformat(),
                             "tramo": edge_name(a, b), "km": float(km),
                             "hora": hour, "dia_semana": weekday,
                             "tiempo_real_min": round(max(0.1, minutes), 3)})
    return pd.DataFrame(rows)


def make_model(name):
    encoder = ColumnTransformer([
        ("categorias", OneHotEncoder(handle_unknown="ignore"),
         ["tramo", "hora", "dia_semana"]),
        ("distancia", StandardScaler(), ["km"]),
    ])
    regressors = {
        "Regresión lineal": LinearRegression(),
        "KNN": KNeighborsRegressor(n_neighbors=7, weights="distance"),
        "Árbol de decisión": DecisionTreeRegressor(
            max_depth=12, min_samples_leaf=5, random_state=2026),
    }
    return Pipeline([("variables", encoder), ("regresor", regressors[name])])


@lru_cache(maxsize=1)
def experiment():
    data = generate_data()
    train = data[data["dia"].isin(TRAIN_DAYS)]
    validation = data[data["dia"].isin(VALID_DAYS)]
    test = data[data["dia"].isin(TEST_DAYS)]
    models = {}
    metrics = []
    for name in MODELS:
        model = make_model(name)
        model.fit(train[FEATURES], train["tiempo_real_min"])
        validation_prediction = np.maximum(
            model.predict(validation[FEATURES]), 0.1)
        test_prediction = np.maximum(model.predict(test[FEATURES]), 0.1)
        metrics.append({"Modelo": name,
                        "MAE validación (min)": mean_absolute_error(
                            validation["tiempo_real_min"], validation_prediction),
                        "MAE prueba (min)": mean_absolute_error(
                            test["tiempo_real_min"], test_prediction)})
        models[name] = model
    # Selección únicamente con validación; la prueba no elige el ganador.
    winner = min(metrics, key=lambda row: row["MAE validación (min)"])["Modelo"]
    return data, models, metrics, winner


def scenario_graphs(data, models, model_name, day, hour, blocked=None):
    if day not in TEST_DAYS or hour not in HOURS:
        raise ValueError("Selecciona una fecha/hora del conjunto de prueba.")
    rows = data[(data["dia"] == day) & (data["hora"] == hour)]
    prediction = np.maximum(models[model_name].predict(rows[FEATURES]), 0.1)
    base = build_graph(blocked)
    fixed = build_graph(blocked)  # 2 minutos por km; conserva ruta por distancia
    learned = build_graph(blocked)
    actual = build_graph(blocked)
    for (_, row), estimate in zip(rows.iterrows(), prediction):
        a, b = row["tramo"].split(" | ")
        if b not in base[a]:
            continue
        for graph, minutes in ((fixed, base[a][b] * 2),
                               (learned, float(estimate)),
                               (actual, float(row["tiempo_real_min"]))):
            graph[a][b] = graph[b][a] = minutes
    return base, fixed, learned, actual


def routing_comparison(data, models, model_name, day, hour, start, goal, blocked=None):
    distance_graph, fixed_graph, learned_graph, actual_graph = scenario_graphs(
        data, models, model_name, day, hour, blocked)
    outputs = []
    for label, graph in (("A* costo fijo (distancia)", fixed_graph),
                         ("A* costo aprendido", learned_graph),
                         ("A* tiempo real (referencia)", actual_graph)):
        route = astar(graph, start, goal).path
        outputs.append({"Estrategia": label, "Ruta": route,
                        "Km": path_distance(distance_graph, route),
                        "Tiempo real (min)": path_distance(actual_graph, route),
                        "Tiempo estimado (min)": path_distance(graph, route)})
    return outputs


def route_benchmark(data, models, model_name):
    """Mide tiempos REALES sobre 14 días x 6 horas x 4 pares sin bloquear."""
    pairs = [("Santa Anita", "Miraflores"), ("El Agustino", "San Isidro"),
             ("Ate", "San Isidro"), ("La Molina", "Cercado de Lima")]
    fixed_times, learned_times, oracle_times = [], [], []
    for day in TEST_DAYS:
        for hour in HOURS:
            _, fixed, learned, actual = scenario_graphs(
                data, models, model_name, day, hour)
            for start, goal in pairs:
                fixed_times.append(path_distance(actual, astar(fixed, start, goal).path))
                learned_times.append(path_distance(actual, astar(learned, start, goal).path))
                oracle_times.append(path_distance(actual, astar(actual, start, goal).path))
    count = len(fixed_times)
    return [
        {"Estrategia": "A* costo fijo (distancia)",
         "Tiempo real promedio (min)": float(np.mean(fixed_times)), "Casos": count},
        {"Estrategia": "A* costo aprendido",
         "Tiempo real promedio (min)": float(np.mean(learned_times)), "Casos": count},
        {"Estrategia": "A* tiempo real (referencia)",
         "Tiempo real promedio (min)": float(np.mean(oracle_times)), "Casos": count},
    ]
