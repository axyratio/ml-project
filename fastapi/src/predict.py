import joblib
import numpy as np
import pandas as pd

def load_model(model_path="models/model_orders.joblib"):
    return joblib.load(model_path)

def predict(model, X):
    pred_log = model.predict(X)
    return np.expm1(pred_log)
