import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
"""Tourism project. All offline and interactive calculations share these functions."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    classification_report,
)
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).parent
OUT = ROOT
MODES = ["Business", "Couples", "Family", "Friends", "Solo"]
AREAS = {1: "Bali", 2: "Malang area", 3: "Yogyakarta area"}


def profile(d):
    # Sufficient statistics by user, with one column per prior mode.
    return pd.concat(
        [
            d.Rating.rename("Points"),
            pd.Series(1, index=d.index, name="Visits"),
            pd.get_dummies(d.VisitMode, dtype=int).reindex(columns=MODES, fill_value=0),
        ],
        axis=1,
    )


def attach(rows, history=None):
    """Training uses strictly earlier months. At evaluation freeze history at cutoff."""
    if history is None:
        by = profile(rows).groupby([rows.UserId, rows.Month]).sum().sort_index()
        prior = by.groupby(level=0).cumsum() - by
    else:
        prior = profile(history).groupby(history.UserId).sum()
    x = rows.join(prior, on=prior.index.names).fillna({k: 0 for k in prior})
    x["PriorRating"] = (x.Points + 4) / (1 + x.Visits)
    x["SeasonSin"] = np.sin(x.VisitMonth * np.pi / 6)
    x["SeasonCos"] = np.cos(x.VisitMonth * np.pi / 6)
    return x


def candidates(task):
    cat = ["Country", "Continent", "Region", "Attraction", "Area", "AttractionType"]
    if task == "Rating":
        cat += ["VisitMode"]
    num = ["SeasonSin", "SeasonCos", "PriorRating", "Visits"] + MODES
    prep = ColumnTransformer(
        [
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
            ("num", StandardScaler(), num),
        ]
    )
    args = dict(
        n_estimators=60,
        min_samples_leaf=15,
        max_features=0.45,
        random_state=17,
        n_jobs=2,
    )
    if task == "Rating":
        models = {
            "Ridge": Ridge(alpha=20, solver="lsqr"),
            "Forest": RandomForestRegressor(**args),
        }
    else:
        models = {
            "Logistic": LogisticRegression(max_iter=600, C=0.25),
            "Forest": RandomForestClassifier(**args),
            "Weighted forest": RandomForestClassifier(
                class_weight=dict(zip(MODES, [7, 1, 1.25, 1.5, 2.5])), **args
            ),
        }
    return {key: make_pipeline(prep, m) for key, m in models.items()}


class Ranker:
    """Item cosine similarity plus content and segmented popularity."""

    def __init__(self, d):
        self.items = (
            d.drop_duplicates("AttractionId").set_index("AttractionId").sort_index()
        )
        mat = d.pivot_table(
            index="UserId", columns="AttractionId", values="Rating", aggfunc="mean"
        )
        self.sim = cosine_similarity(mat.fillna(0).to_numpy().T)
        self.mat = mat
        self.pop = d.AttractionId.value_counts().reindex(mat.columns).to_numpy() / len(
            d
        )
        self.segment = {}
        for col in ["Country", "VisitMode"]:
            ct = pd.crosstab(d[col], d.AttractionId).reindex(columns=mat.columns)
            self.segment[col] = {
                k: (v + 50 * self.pop) / (v.sum() + 50)
                for k, v in zip(ct.index, ct.to_numpy())
            }
        self.types = self.items.AttractionType.to_numpy()
        self.areas = self.items.Area.to_numpy()
        self.index = {u: i for i, u in enumerate(mat.index)}
        self.ratings = mat.to_numpy()

    def rank(self, user, country=None, mode=None, interest=None, area=None, liked=None):
        h = (
            self.ratings[self.index[user]]
            if user in self.index
            else np.full(len(self.pop), np.nan)
        )
        if liked:
            h = np.where(self.items.Attraction.isin(liked), 5.0, np.nan)
        seen = ~np.isnan(h)
        score = (
            0.3 * self.pop
            + 0.45 * self.segment["Country"].get(country, self.pop)
            + 0.25 * self.segment["VisitMode"].get(mode, self.pop)
        )
        if seen.any():
            weights = np.maximum(h[seen] - 2, 0)
            if weights.sum():
                content = 0.05 * (self.types[:, None] == self.types[seen]) + 0.04 * (
                    self.areas[:, None] == self.areas[seen]
                )
                score = score + (0.9 * self.sim[:, seen] + content) @ (
                    weights / weights.sum()
                )
        score = score + 0.22 * (self.types == interest)
        eligible = ~seen
        if area:
            eligible &= self.areas == area
        return [i for i in np.argsort(-score) if eligible[i]]
