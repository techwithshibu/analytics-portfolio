"""Recompute the historical checkpoints from the included league fixtures."""
from elo import build_model_outputs
import pandas as pd

if __name__=='__main__':
    tables=build_model_outputs(pd.read_csv('fixtures.csv'),range(2016,2026))
    for name in ['elo_checkpoint','model_parameters','model_scorecard','model_calibration','sim_results']:
        tables[name].drop(columns=['run_at','trained_at'],errors='ignore').to_csv(name+'.csv',index=False)
