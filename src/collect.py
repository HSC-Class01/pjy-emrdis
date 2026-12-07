"""KOSIS OpenAPI 수집기. 미확정 통계표는 임의로 선택하지 않습니다."""
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
SOURCES = {
    "KOSIS": "KOSIS_API_KEY",
    "공공데이터포털": "DATA_GO_KR_SERVICE_KEY",
    "OpenDART": "OPENDART_API_KEY",
    "KAMIS": "KAMIS_API_KEY",
}
KOSIS_URL = "https://kosis.kr/openapi/Param/statisticsParameterData.do"


def fetch_kosis():
    key = os.getenv("KOSIS_API_KEY")
    org = os.getenv("KOSIS_ORG_ID")
    table = os.getenv("KOSIS_STAT_TABLE_ID")
    item = os.getenv("KOSIS_ITEM_CODE")
    obj = os.getenv("KOSIS_OBJ_L1", "ALL")
    if not all((key, org, table, item)):
        return None, "보류: KOSIS_API_KEY, KOSIS_ORG_ID, KOSIS_STAT_TABLE_ID, KOSIS_ITEM_CODE 설정 필요"
    now_year = datetime.now(timezone.utc).year
    params = {
        "method": "getList", "apiKey": key, "format": "json", "jsonVD": "Y",
        "orgId": org, "tblId": table, "objL1": obj, "itmId": item,
        "prdSe": os.getenv("KOSIS_PRD_SE", "Y"),
        "startPrdDe": os.getenv("KOSIS_START_PRD_DE", "2015"),
        "endPrdDe": os.getenv("KOSIS_END_PRD_DE", str(now_year)),
    }
    url = KOSIS_URL + "?" + urlencode(params)
    req = Request(url, headers={"User-Agent": "pjy-emrdis/1.0"})
    with urlopen(req, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8-sig"))
    if not isinstance(payload, list):
        raise RuntimeError("KOSIS 응답이 예상한 JSON 목록 형식이 아닙니다: " + str(payload)[:500])
    if payload and isinstance(payload[0], dict) and ("err" in payload[0] or "ERROR" in payload[0]):
        raise RuntimeError("KOSIS API 오류: " + json.dumps(payload[0], ensure_ascii=False))
    out_json = DATA / "kosis_foodservice.json"
    out_csv = DATA / "kosis_foodservice.csv"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if payload:
        fields = sorted({k for row in payload if isinstance(row, dict) for k in row})
        with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(payload)
    return payload, f"성공: {len(payload)}개 관측값 저장"


def main():
    checked = {name: bool(os.getenv(key)) for name, key in SOURCES.items()}
    status = []
    status.append("# 데이터 연결 및 수집 상태")
    status.append("")
    status.append(f"- 점검 시각(UTC): {datetime.now(timezone.utc).isoformat()}")
    status.append("- 수집 범위: 설정된 KOSIS 통계표 및 항목")
    status.append("")
    status.append("| 출처 | 인증키 설정 | 실제 수집 상태 |")
    status.append("|---|---|---|")
    for name, ok in checked.items():
        status.append(f"| {name} | {'설정됨' if ok else '미설정'} | {'수집 어댑터 준비' if name == 'KOSIS' else '어댑터 미구현'} |")
    errors = []
    try:
        rows, message = fetch_kosis()
        status += ["", "## KOSIS 수집", "", f"- {message}"]
        if rows is not None:
            status += [f"- 저장 파일: data/kosis_foodservice.json, data/kosis_foodservice.csv"]
    except Exception as exc:
        errors.append(str(exc))
        status += ["", "## KOSIS 수집", "", f"- 실패: {exc}"]
    status += [
        "", "## 데이터 해석 원칙", "",
        "- 인허가·상가 데이터는 음식점 공급·입지 지표이며 소비액이 아닙니다.",
        "- 실제 소비액은 해당 통계표의 정의·단위·지역 분류를 확인한 뒤 별도 지표로 표시합니다.",
        "- 인증키 설정 여부만으로 실제 수집 성공을 판단하지 않습니다.",
    ]
    (DATA / "source_status.md").write_text("\n".join(status) + "\n", encoding="utf-8")
    print("\n".join(status))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
