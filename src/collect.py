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
KOSIS_BIGDATA_URL = "https://kosis.kr/openapi/statisticsBigData.do"


def request_kosis(url, params, timeout=90):
    request_url = url + "?" + urlencode(params)
    req = Request(request_url, headers={"User-Agent": "pjy-emrdis/1.0"})
    with urlopen(req, timeout=timeout) as response:
        return response.read()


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
    payload = json.loads(request_kosis(KOSIS_URL, params).decode("utf-8-sig"))
    if not isinstance(payload, list):
        raise RuntimeError("KOSIS 통계자료 응답이 예상한 JSON 목록 형식이 아닙니다: " + str(payload)[:500])
    if payload and isinstance(payload[0], dict) and ("err" in payload[0] or "ERROR" in payload[0]):
        raise RuntimeError("KOSIS 통계자료 API 오류: " + json.dumps(payload[0], ensure_ascii=False))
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


def fetch_kosis_bigdata():
    """사전 등록한 KOSIS 통계표를 SDMX 또는 XLS로 수집."""
    key = os.getenv("KOSIS_API_KEY")
    user_stats_id = os.getenv("KOSIS_BIGDATA_USER_STATS_ID")
    if not key or not user_stats_id:
        return None, "보류: KOSIS_API_KEY 및 KOSIS_BIGDATA_USER_STATS_ID 설정 필요"
    output_format = os.getenv("KOSIS_BIGDATA_FORMAT", "sdmx").lower()
    if output_format not in ("sdmx", "xls"):
        raise RuntimeError("KOSIS_BIGDATA_FORMAT은 sdmx 또는 xls만 지원합니다.")
    params = {
        "method": "getList",
        "apiKey": key,
        "userStatsId": user_stats_id,
        "type": os.getenv("KOSIS_BIGDATA_TYPE", "DSD"),
        "format": output_format,
    }
    # 대용량 API의 수록주기 및 기간은 등록한 통계표 설정과 일치해야 합니다.
    prd_se = os.getenv("KOSIS_BIGDATA_PRD_SE")
    if prd_se:
        params["prdSe"] = prd_se
    start = os.getenv("KOSIS_BIGDATA_START_PRD_DE")
    end = os.getenv("KOSIS_BIGDATA_END_PRD_DE")
    recent_count = os.getenv("KOSIS_BIGDATA_NEW_EST_PRD_CNT")
    if start and end:
        params.update({"startPrdDe": start, "endPrdDe": end})
    elif recent_count:
        params["newEstPrdCnt"] = recent_count
    raw = request_kosis(KOSIS_BIGDATA_URL, params, timeout=180)
    if not raw:
        raise RuntimeError("KOSIS 대용량 API가 빈 응답을 반환했습니다.")
    # XLS는 바이너리, SDMX는 XML 텍스트로 원형 보존한다.
    if output_format == "xls":
        out_file = DATA / "kosis_bigdata.xls"
        if raw[:2] != b"PK":
            preview = raw[:500].decode("utf-8", errors="replace")
            raise RuntimeError("KOSIS 대용량 XLS 응답 오류: " + preview)
        out_file.write_bytes(raw)
    else:
        decoded = raw.decode("utf-8-sig", errors="replace")
        if "ERROR" in decoded[:1000].upper() or "<html" in decoded[:500].lower():
            raise RuntimeError("KOSIS 대용량 SDMX 응답 오류: " + decoded[:500])
        out_file = DATA / "kosis_bigdata.xml"
        out_file.write_text(decoded, encoding="utf-8")
    return str(out_file.relative_to(ROOT)), f"성공: 대용량 통계 원본 {out_file.name} 저장 ({len(raw):,} bytes)"


def main():
    checked = {name: bool(os.getenv(key)) for name, key in SOURCES.items()}
    status = [
        "# 데이터 연결 및 수집 상태", "",
        f"- 점검 시각(UTC): {datetime.now(timezone.utc).isoformat()}",
        "- 수집 범위: 설정된 KOSIS 통계표 및 대용량 등록 통계표", "",
        "| 출처 | 인증키 설정 | 실제 수집 상태 |",
        "|---|---|---|",
    ]
    for name, ok in checked.items():
        status.append(f"| {name} | {'설정됨' if ok else '미설정'} | {'수집 어댑터 준비' if name == 'KOSIS' else '어댑터 미구현'} |")
    errors = []
    try:
        rows, message = fetch_kosis()
        status += ["", "## KOSIS 일반 통계자료", "", f"- {message}"]
        if rows is not None:
            status.append("- 저장 파일: data/kosis_foodservice.json, data/kosis_foodservice.csv")
    except Exception as exc:
        errors.append(str(exc))
        status += ["", "## KOSIS 일반 통계자료", "", f"- 실패: {exc}"]
    try:
        bigdata_file, message = fetch_kosis_bigdata()
        status += ["", "## KOSIS 대용량 통계자료", "", f"- {message}"]
        if bigdata_file is not None:
            status.append(f"- 저장 파일: {bigdata_file}")
    except Exception as exc:
        errors.append(str(exc))
        status += ["", "## KOSIS 대용량 통계자료", "", f"- 실패: {exc}"]
    status += [
        "", "## 데이터 해석 원칙", "",
        "- 인허가·상가 데이터는 음식점 공급·입지 지표이며 소비액이 아닙니다.",
        "- 실제 소비액은 해당 통계표의 정의·단위·지역 분류를 확인한 뒤 별도 지표로 표시합니다.",
        "- KOSIS 대용량 API는 사전 등록된 통계표(userStatsId)가 있어야 호출할 수 있습니다.",
        "- 대용량 API의 SDMX는 원본 XML로, XLS는 원본 엑셀 파일로 보존합니다.",
        "- 인증키 설정 여부만으로 실제 수집 성공을 판단하지 않습니다.",
    ]
    (DATA / "source_status.md").write_text("\n".join(status) + "\n", encoding="utf-8")
    print("\n".join(status))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
