# schemas 패키지: API 요청/응답 형태를 정의하는 Pydantic 모델들을 모아둔다.
#
# app/models/*.py의 SQLAlchemy 모델 = "DB 테이블 구조"
# app/schemas/*.py의 Pydantic 모델  = "API가 주고받는 JSON 구조"
#
# 두 가지를 분리하는 이유: DB 모델에는 있지만 API 응답에는 노출하고 싶지 않은
# 필드(예: 비밀번호)가 있을 수 있고, 반대로 API 응답에만 필요한 가공된 필드도 있을 수 있다.
