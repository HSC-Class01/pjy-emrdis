# 전국 소비·외식 트렌드 및 AI 예측 대시보드

## 대시보드
https://pjy-emrdis.vercel.app

## 목적
전국 소비자 외식 소비, 외식업 사업체 공급, 지역 상권, 식재료 원가 및 외식산업 업황을 통합 분석합니다.

## 분석 구조
- 소비 수요: KOSIS 외식 관련 서비스업·가계지출 통계, 관광 데이터랩 소비 지표
- 사업체 공급: 공공데이터포털 지방행정 인허가 음식점 데이터, 소상공인 상권정보
- 원가/업황: KAMIS 농산물 가격, aT FIS 외식산업 동향
- 기업 실적: DART 공시 데이터
- AI 분석 설계: 월별 소비 예측(Random Forest), 지역 군집화(K-means), 이상 변화 탐지

## 데이터 해석 원칙
1. 음식점 인허가·상가 데이터는 사업체 공급/입지 데이터이며 소비액이 아닙니다.
2. 실제 소비액·결제건수는 공식 통계 또는 적법하게 제공받은 비식별 집계 데이터만 사용합니다.
3. 대시보드의 예시 차트는 실제 관측값이 아닙니다.
4. 적재 데이터에는 출처, 기준일, 갱신일, 단위, 지역/업종 코드 및 결측 여부를 기록합니다.

## API 키 설정
GitHub 저장소 Settings → Secrets and variables → Actions → New repository secret에 키를 등록합니다. API 키를 코드나 공개 저장소에 커밋하지 마세요.

필요 키(선택한 데이터 소스에 따라): KOSIS_API_KEY, DATA_GO_KR_SERVICE_KEY, OPENDART_API_KEY, KAMIS_API_KEY.

## 자동화 상태
.github/workflows/weekly.yml은 주간 데이터 소스 설정 점검 템플릿입니다. 현재 src/collect.py는 키 설정 여부만 확인합니다. 실제 API 호출·원자료 저장·전처리·AI 학습은 통계표/항목 코드 및 API 이용조건을 확정한 뒤 구현해야 합니다.

## 실행
python src/collect.py
