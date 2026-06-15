from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def get_predictions():
    """예측 결과 목록 조회 (현재는 임시 빈 배열을 반환하는 스텁).

    TODO: DB(Prediction 모델)에서 실제 예측 결과를 조회해 반환하도록 구현 필요.
    추후에는 ml_service.predict()로 즉석 예측을 생성하는 POST 엔드포인트도
    이 라우터에 추가될 수 있다 (예: POST /api/predictions/{match_id}).
    """
    return {"predictions": []}
