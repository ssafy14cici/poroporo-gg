import lightgbm as lgb
import numpy as np


class MLService:
    def __init__(self):
        self.model = None

    def load_model(self, model_path: str):
        self.model = lgb.Booster(model_file=model_path)

    def predict(self, features: np.ndarray) -> float:
        if self.model is None:
            raise RuntimeError("Model not loaded")
        return float(self.model.predict(features.reshape(1, -1))[0])


ml_service = MLService()
