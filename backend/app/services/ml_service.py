# LightGBM: Gradient Boosting 기반의 빠르고 가벼운 ML 라이브러리.
# 표(table) 형태의 데이터(여기서는 경기 통계 피처들)로부터 승/패를 예측하는
# 분류(classification) 모델을 학습/추론하는 데 사용한다.
import lightgbm as lgb
import numpy as np


class MLService:
    """학습된 LightGBM 모델을 로드하고, 경기 데이터로 승률을 예측하는 서비스.

    FastAPI 라우터에서는 이 클래스의 싱글턴 인스턴스(ml_service)를 가져와
    predict()만 호출하면 되도록 설계되어 있다.
    """

    def __init__(self):
        # 모델이 로드되기 전에는 None.
        # load_model()을 호출해야 실제 예측이 가능해진다.
        self.model: lgb.Booster | None = None

    def load_model(self, model_path: str) -> None:
        """디스크에 저장된 LightGBM 모델 파일(.txt 또는 .pkl 등)을 불러온다.

        보통 앱 시작 시점(main.py의 startup 이벤트 등)에서 한 번만 호출하여
        매 요청마다 파일을 다시 읽지 않도록 한다.
        """
        self.model = lgb.Booster(model_file=model_path)

    def predict(self, features: np.ndarray) -> float:
        """피처 배열을 받아 "팀A 승리 확률" 같은 단일 확률값을 반환한다.

        Args:
            features: MatchTeamStats의 8개 변수 등으로 구성된 1차원 배열.
                      예: [damage_per_minute, gold_per_minute, cs_per_minute, ...]

        Returns:
            0.0 ~ 1.0 사이의 확률 값.

        Raises:
            RuntimeError: load_model()이 먼저 호출되지 않은 경우.
        """
        if self.model is None:
            raise RuntimeError("Model not loaded")

        # LightGBM의 predict()는 2차원 배열(여러 샘플)을 기대하므로,
        # 1차원 입력을 (1, 피처개수) 형태로 reshape한 뒤
        # 결과 배열의 첫 번째 값만 꺼내 float으로 반환한다.
        return float(self.model.predict(features.reshape(1, -1))[0])


# 앱 전체에서 공유하는 단일 인스턴스.
# 다른 모듈에서는 `from app.services.ml_service import ml_service`로 가져다 쓴다.
ml_service = MLService()
