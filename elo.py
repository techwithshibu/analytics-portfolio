"""Kickoff-ordered Elo, independent-Poisson forecasts, and season simulations."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby, product
from math import log1p
from typing import Iterable

import numpy as np
import pandas as pd


INITIAL_ELO = 1500.0
ELO_SCALE = 400.0
TRAINING_START = 2016
TRAINING_END = 2018
OUTCOMES = ("H", "D", "A")
PROBABILITY_COLUMNS = ("p_home", "p_draw", "p_away")
BASELINE_COLUMNS = ("baseline_p_home", "baseline_p_draw", "baseline_p_away")


@dataclass(frozen=True, slots=True)
class Match:
    match_id: int
    league: str
    season: int
    matchday: int
    kickoff: pd.Timestamp
    home: int
    away: int
    score: tuple[int, int] | None

    @property
    def outcome(self) -> int | None:
        if self.score is None:
            return None
        home, away = self.score
        return int(home == away) + 2 * int(home < away)


@dataclass(frozen=True, slots=True)
class EloParameters:
    k_factor: float
    home_advantage: float
    home_goal_mean: float
    away_goal_mean: float
    baseline: tuple[float, float, float]
    training_start: int = TRAINING_START
    training_end: int = TRAINING_END

    @property
    def total_goals(self) -> float:
        return self.home_goal_mean + self.away_goal_mean


@dataclass(frozen=True, slots=True)
class RatedMatch:
    match: Match
    home_before: float
    away_before: float
    home_after: float
    away_after: float


@dataclass(frozen=True, slots=True)
class Replay:
    rated_matches: tuple[RatedMatch, ...]
    season_initials: dict[int, dict[int, float]]


def make_matches(rows: pd.DataFrame) -> tuple[Match, ...]:
    """Normalize fact_match rows. Unfinished rows never have a modelling result."""
    source = rows.copy()
    source["kickoff_utc"] = pd.to_datetime(
        source["kickoff_utc"], utc=True, errors="raise", format="mixed",
    )
    if source["match_id"].duplicated().any() or source["kickoff_utc"].isna().any():
        raise ValueError("Matches need distinct IDs and nonmissing UTC kickoffs")
    matches = []
    for row in source.itertuples(index=False):
        score = None
        has_score = pd.notna(row.home_goals_ft) and pd.notna(row.away_goals_ft)
        if has_score and pd.notna(row.is_finished) and row.is_finished:
            score = int(row.home_goals_ft), int(row.away_goals_ft)
        matches.append(Match(
            int(row.match_id), row.league_shortcut, int(row.season_start_year), int(row.matchday),
            row.kickoff_utc, int(row.home_team_id), int(row.away_team_id), score,
        ))
    return tuple(sorted(matches, key=lambda match: (match.league, match.kickoff, match.match_id)))


def _elo_expectation(difference: float | np.ndarray) -> float | np.ndarray:
    return 1.0 / (1.0 + 10.0 ** (-difference / ELO_SCALE))


def poisson_goal_means(
    home_rating: float | np.ndarray,
    away_rating: float | np.ndarray,
    parameters: EloParameters,
) -> tuple[np.ndarray, np.ndarray]:
    difference = np.asarray(home_rating) - np.asarray(away_rating) + parameters.home_advantage
    home_share = _elo_expectation(difference)
    return parameters.total_goals * home_share, parameters.total_goals * (1.0 - home_share)


def three_way_probabilities(home_mean: np.ndarray, away_mean: np.ndarray) -> np.ndarray:
    """Return independent-Poisson probabilities in home, draw, away order."""
    home_mean, away_mean = np.broadcast_arrays(home_mean, away_mean)
    means = np.stack((home_mean, away_mean), axis=-1)
    mass = np.empty((*means.shape, 31), dtype=float)
    mass[..., 0] = np.exp(-means)
    for goal in range(1, mass.shape[-1]):
        mass[..., goal] = mass[..., goal - 1] * means / goal
    mass /= mass.sum(axis=-1, keepdims=True)
    home, away = mass[..., 0, :], mass[..., 1, :]
    probabilities = np.stack((
        np.sum(home * (np.cumsum(away, axis=-1) - away), axis=-1),
        np.sum(home * away, axis=-1),
        np.sum(away * (np.cumsum(home, axis=-1) - home), axis=-1),
    ), axis=-1)
    return probabilities / probabilities.sum(axis=-1, keepdims=True)


def _rating_delta(match: Match, home: float, away: float, parameters: EloParameters) -> float:
    if match.score is None:
        return 0.0
    home_goals, away_goals = match.score
    margin = home_goals - away_goals
    actual = (1.0 if margin > 0 else 0.0) if margin else 0.5
    difference = home + parameters.home_advantage - away
    multiplier = 1.0 + log1p(abs(margin)) / 2.0
    return parameters.k_factor * multiplier * (actual - _elo_expectation(difference))


def _season_teams(matches: Iterable[Match]) -> dict[int, set[int]]:
    teams = defaultdict(set)
    for match in matches:
        teams[match.season].update((match.home, match.away))
    return dict(teams)


def build_elo_history(matches: Iterable[Match], parameters: EloParameters) -> Replay:
    """Replay one league, freezing both sides' ratings across each distinct kickoff."""
    matches = tuple(sorted(matches, key=lambda match: (match.kickoff, match.match_id)))
    if len({match.league for match in matches}) > 1:
        raise ValueError("Replay one league at a time")
    season_teams = _season_teams(matches)
    season_initials = {}
    games = []
    ratings = {}
    active_season = None
    for _, same_time in groupby(matches, key=lambda match: match.kickoff):
        batch = tuple(same_time)
        season = batch[0].season
        if any(match.season != season for match in batch) or (active_season is not None and season < active_season):
            raise ValueError("A league cannot replay overlapping seasons")
        if season != active_season:
            league_mean = sum(ratings.values()) / len(ratings) if ratings else INITIAL_ELO
            ratings = {team: ratings.get(team, league_mean) for team in sorted(season_teams[season])}
            season_initials[season] = ratings.copy()
            active_season = season

        before = [(match, ratings[match.home], ratings[match.away]) for match in batch]
        deltas = defaultdict(float)
        for match, home, away in before:
            delta = _rating_delta(match, home, away, parameters)
            deltas[match.home] += delta
            deltas[match.away] -= delta
        for team, delta in deltas.items():
            ratings[team] += delta
        games.extend(RatedMatch(match, home, away, ratings[match.home], ratings[match.away])
                     for match, home, away in before)
    return Replay(tuple(games), season_initials)


def _loss(probabilities: np.ndarray, outcomes: np.ndarray) -> float:
    assigned = probabilities[np.arange(outcomes.size), outcomes]
    return float(-np.log(np.clip(assigned, 1e-15, 1.0)).mean())


def fit_elo(
    matches: Iterable[Match],
    training_start: int = TRAINING_START,
    training_end: int = TRAINING_END,
) -> EloParameters:
    """Fit K and home advantage for one league on preseason-bounded training data."""
    train = tuple(match for match in matches
                  if training_start <= match.season <= training_end and match.score is not None)
    if not train:
        raise ValueError(f"No scored training matches in {training_start}–{training_end}")
    train = tuple(sorted(train, key=lambda match: (match.kickoff, match.match_id)))
    outcomes = np.array([match.outcome for match in train], dtype=int)
    baseline = tuple((np.bincount(outcomes, minlength=3) / len(outcomes)).tolist())
    home_mean, away_mean = np.mean([match.score for match in train], axis=0).tolist()

    def evaluate(k: float, home: float) -> tuple[float, float, float]:
        parameters = EloParameters(k, home, home_mean, away_mean, baseline, training_start, training_end)
        replay = build_elo_history(train, parameters)
        home_rates, away_rates = poisson_goal_means(
            np.array([game.home_before for game in replay.rated_matches]),
            np.array([game.away_before for game in replay.rated_matches]), parameters,
        )
        return _loss(three_way_probabilities(home_rates, away_rates), outcomes), k, home

    best = min(evaluate(k, home) for k, home in product((10., 20., 30., 40., 50.), (0., 30., 60., 90., 120.)))
    _, k_center, home_center = best
    nearby = product((-7.5, -3.75, 0., 3.75, 7.5), (-20., -10., 0., 10., 20.))
    refined = {(k_center + k, home_center + home) for k, home in nearby
               if 2.5 <= k_center + k <= 60 and 0 <= home_center + home <= 140}
    _, k, home = min([best] + [evaluate(k, home) for k, home in sorted(refined)])
    return EloParameters(k, home, home_mean, away_mean, baseline, training_start, training_end)


def _predict(replay: Replay, parameters: EloParameters) -> pd.DataFrame:
    matches = replay.rated_matches
    means = poisson_goal_means(np.array([game.home_before for game in matches]),
                              np.array([game.away_before for game in matches]), parameters)
    frame = pd.DataFrame(three_way_probabilities(*means), columns=PROBABILITY_COLUMNS)
    for column, value in zip(BASELINE_COLUMNS, parameters.baseline, strict=True):
        frame[column] = value
    frame.insert(0, "match_id", [game.match.match_id for game in matches])
    frame["home_goal_mean"], frame["away_goal_mean"] = means
    frame["actual_result"] = [OUTCOMES[game.match.outcome] if game.match.score is not None else None
                              for game in matches]
    labels = []
    for game in matches:
        if game.match.score is None:
            label = "future"
        else:
            label = "train" if game.match.season <= parameters.training_end else "test"
        labels.append(label)
    frame["model_split"] = labels
    return frame


def evaluate_predictions(league: str, predictions: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """Score only held-out outcomes and create decile calibration rows per outcome."""
    test = predictions.loc[predictions["model_split"].eq("test")]
    if test.empty:
        return [], []
    outcomes = np.array([OUTCOMES.index(label) for label in test["actual_result"]])
    truth = np.eye(3)[outcomes]
    scores, calibration = [], []
    for name, columns in (("elo", PROBABILITY_COLUMNS), ("baseline", BASELINE_COLUMNS)):
        probabilities = test[list(columns)].to_numpy()
        scores.append(dict(league_shortcut=league, model_name=name, n_matches=len(test),
                           brier_score=float(np.square(probabilities - truth).sum(axis=1).mean()),
                           log_loss=_loss(probabilities, outcomes)))
        buckets = np.minimum((probabilities * 10).astype(int), 9)
        for index, outcome in enumerate(OUTCOMES):
            for bucket in np.unique(buckets[:, index]):
                subset = buckets[:, index] == bucket
                calibration.append(dict(league_shortcut=league, model_name=name, outcome=outcome,
                                        bucket_lower=float(bucket) / 10, n_matches=int(subset.sum()),
                                        mean_probability=float(probabilities[subset, index].mean()),
                                        actual_frequency=float(truth[subset, index].mean())))
    return scores, calibration


def _checkpoints(games: list[RatedMatch]) -> list[tuple[int, pd.Timestamp]]:
    starts = {}
    for game in games:
        day, kickoff = game.match.matchday, game.match.kickoff
        starts[day] = min(starts.get(day, kickoff), kickoff)
    last = max(starts)
    final_cutoff = games[-1].match.kickoff + pd.Timedelta(microseconds=1)
    return [(day, min((starts[future] for future in starts if future > day), default=final_cutoff))
            for day in range(last + 1)]


def _ratings_as_of(
    games: list[RatedMatch], initial: dict[int, float], cutoff: pd.Timestamp,
) -> dict[int, float]:
    ratings = initial.copy()
    for game in games:
        if game.match.kickoff >= cutoff:
            break
        if game.match.score is not None:
            ratings[game.match.home] = game.home_after
            ratings[game.match.away] = game.away_after
    return ratings


def _finish_simulations(points: np.ndarray, goals_for: np.ndarray, goals_against: np.ndarray,
                        rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    # Bundesliga's points, goal difference and goals scored come first. Random
    # lottery prevents team IDs from biasing otherwise identical simulations.
    lottery = rng.random(points.shape)
    order = np.lexsort((lottery, -goals_for, goals_against - goals_for, -points), axis=1)
    teams = points.shape[1]
    title = np.bincount(order[:, 0], minlength=teams) / len(points)
    top4 = np.bincount(order[:, :4].ravel(), minlength=teams) / len(points)
    bottom3 = np.bincount(order[:, -3:].ravel(), minlength=teams) / len(points)
    return points.mean(axis=0), title, top4, bottom3


def simulate_season(
    games: list[RatedMatch], ratings: dict[int, float], cutoff: pd.Timestamp,
    parameters: EloParameters, n_sims: int = 10_000, seed: int | np.random.SeedSequence = 2026,
) -> pd.DataFrame:
    """Simulate remaining fixtures with checkpoint-frozen ratings, in vectorized arrays."""
    if n_sims < 1:
        raise ValueError("n_sims must be positive")
    teams = list(sorted(ratings))
    team_index = {team: index for index, team in enumerate(teams)}
    actual = np.zeros((3, len(teams)), dtype=np.int32)
    remaining = []
    for game in games:
        match = game.match
        home, away = team_index[match.home], team_index[match.away]
        if match.kickoff >= cutoff or match.score is None:
            remaining.append((home, away))
            continue
        home_goals, away_goals = match.score
        actual[0, home] += 3 if home_goals > away_goals else int(home_goals == away_goals)
        actual[0, away] += 3 if away_goals > home_goals else int(home_goals == away_goals)
        actual[1:, home] += (home_goals, away_goals)
        actual[1:, away] += (away_goals, home_goals)

    points, goals_for, goals_against = np.broadcast_to(actual[:, None, :], (3, n_sims, len(teams))).copy()
    rng = np.random.default_rng(seed)
    if remaining:
        home_index, away_index = np.asarray(remaining, dtype=int).T
        elo = np.array([ratings[team] for team in teams])
        home_rate, away_rate = poisson_goal_means(elo[home_index], elo[away_index], parameters)
        size = n_sims, len(remaining)
        home_score = rng.poisson(home_rate, size=size).astype(np.int16)
        away_score = rng.poisson(away_rate, size=size).astype(np.int16)
        draw = home_score == away_score
        home_points = np.where(home_score > away_score, 3, draw).astype(np.int8)
        away_points = np.where(away_score > home_score, 3, draw).astype(np.int8)
        for team in range(len(teams)):
            home, away = home_index == team, away_index == team
            points[:, team] += home_points[:, home].sum(axis=1) + away_points[:, away].sum(axis=1)
            goals_for[:, team] += home_score[:, home].sum(axis=1) + away_score[:, away].sum(axis=1)
            goals_against[:, team] += away_score[:, home].sum(axis=1) + home_score[:, away].sum(axis=1)

    expected, title, top4, bottom3 = _finish_simulations(points, goals_for, goals_against, rng)
    return pd.DataFrame(dict(team_id=teams, expected_points=expected, p_title=title,
                             p_top4=top4, p_relegation=bottom3, n_sims=n_sims))


def build_model_outputs(
    matches: pd.DataFrame, simulation_seasons: Iterable[int] = (2024, 2025),
    n_sims: int = 10_000, seed: int = 2026, training_start: int = TRAINING_START,
    training_end: int = TRAINING_END,
) -> dict[str, pd.DataFrame]:
    """Build database-ready model, backtest, checkpoint, and simulation tables."""
    wanted = set(simulation_seasons)
    tables = defaultdict(list)
    predictions, simulations = [], []
    run_at = pd.Timestamp.now(tz="UTC")
    for league, league_rows in groupby(make_matches(matches), key=lambda match: match.league):
        league_matches = tuple(league_rows)
        parameters = fit_elo(league_matches, training_start, training_end)
        replay = build_elo_history(league_matches, parameters)
        tables["model_parameters"].append(dict(league_shortcut=league, k_factor=parameters.k_factor,
            home_advantage=parameters.home_advantage, home_goal_mean=parameters.home_goal_mean,
            away_goal_mean=parameters.away_goal_mean, elo_goal_scale=ELO_SCALE,
            training_start_year=training_start, training_end_year=training_end, trained_at=run_at))
        for game in replay.rated_matches:
            if game.match.score is not None:
                for team, before, after in ((game.match.home, game.home_before, game.home_after),
                                            (game.match.away, game.away_before, game.away_after)):
                    tables["elo_rating"].append(dict(team_id=team, match_id=game.match.match_id,
                        rating_before=before, rating_after=after, k_factor=parameters.k_factor))

        predicted = _predict(replay, parameters)
        predictions.append(predicted)
        scores, calibration = evaluate_predictions(league, predicted)
        tables["model_scorecard"].extend(scores)
        tables["model_calibration"].extend(calibration)

        for season, season_rows in groupby(replay.rated_matches, key=lambda game: game.match.season):
            games = list(season_rows)
            for day, cutoff in _checkpoints(games):
                ratings = _ratings_as_of(games, replay.season_initials[season], cutoff)
                key = dict(league_shortcut=league, season_start_year=season, as_of_matchday=day)
                tables["elo_checkpoint"].extend(dict(**key, team_id=team, rating=rating, cutoff_utc=cutoff)
                                                for team, rating in ratings.items())
                if season in wanted:
                    checkpoint_seed = np.random.SeedSequence([seed, season, day, sum(map(ord, league))])
                    simulated = simulate_season(games, ratings, cutoff, parameters, n_sims, checkpoint_seed)
                    simulations.append(simulated.assign(**key, run_at=run_at))

    combined = {table: pd.DataFrame.from_records(tables[table]) for table in
                ("model_parameters", "elo_rating", "model_scorecard", "model_calibration", "elo_checkpoint")}
    combined["match_prediction"] = pd.concat(predictions, ignore_index=True) if predictions else pd.DataFrame()
    combined["sim_results"] = pd.concat(simulations, ignore_index=True) if simulations else pd.DataFrame()
    return combined
