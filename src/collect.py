"""초기 데이터 수집 파이프라인 점검기. 실제 API 설정 전 임의 데이터를 수집하지 않습니다."""
import os
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
SOURCES = {"KOSIS": "KOSIS_API_KEY", "공공데이터포털": "DATA_GO_KR_SERVICE_KEY", "OpenDART": "OPENDART_API_KEY", "KAMIS": "KAMIS_API_KEY"}
def main():
    rows = {name: bool(os.getenv(key)) for name, key in SOURCES.items()}
    lines = ["# 데이터 연결 상태", "", f"- 점검 시각(UTC): {datetime.now(timezone.utc).isoformat()}", "- 상태: API 연결 설정 점검 단계", "", "| 출처 | 인증키 설정 |", "|---|---|"]
    for name, ok in rows.items():
        status = "설정됨" if ok else "미설정"
        lines.append(f"| {name} | {status} |")
    lines += ["", "인증키 설정은 실제 통계 수집 완료를 의미하지 않습니다.", "각 API의 정확한 엔드포인트, 통계표/항목 코드, 파라미터 및 이용조건을 확정한 뒤 수집 어댑터를 구현해야 합니다.", "인허가·상가 데이터는 공급 측 지표이며 소비액으로 해석하지 않습니다."]
    report = "\n".join(lines) + "\n"
    (DATA / "source_status.md").write_text(report, encoding="utf-8")
    print(report)
if __name__ == "__main__":
    main()
