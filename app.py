import os
import io
import re
import csv
import math
import json
import logging
import pandas as pd
from flask import Flask, jsonify, request, render_template
from dotenv import load_dotenv

from google import genai
from google.genai import types

import tools

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger("data-insight-builder")

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_UPLOAD_MB', 10)) * 1024 * 1024

CURRENT_DATASET = {
    "df": None,
    "filename": None,
    "file_size": 0,
    "encoding": None,
    "skipped_lines": 0,
    "diagnosis": None,
    "last_run_result": None,
    "user_requirement": ""
}

ENCODINGS_TO_TRY = ['utf-8-sig', 'utf-8', 'cp949', 'euc-kr']

TOOL_MAPPING = {
    "reshape_wide_to_long": tools.reshape_wide_to_long,
    "quality_report": tools.quality_report,
    "year_coverage": tools.year_coverage,
    "detect_aggregates": tools.detect_aggregates,
    "describe_numeric": tools.describe_numeric,
    "trend_line": tools.trend_line,
    "top_bottom_n": tools.top_bottom_n,
    "group_summary": tools.group_summary,
    "change_rate": tools.change_rate,
    "distribution": tools.distribution,
    "correlation_scatter": tools.correlation_scatter,
    "compare_one_vs_all": tools.compare_one_vs_all
}

ALLOWED_TOOLS = list(TOOL_MAPPING.keys())

def try_detect_encoding(file_bytes):
    for enc in ENCODINGS_TO_TRY:
        try:
            text = file_bytes.decode(enc)
            lines = text.splitlines()
            return enc, text, lines
        except Exception:
            continue
    return None, None, None

def detect_header_skipped_lines(lines):
    if not lines:
        return 0
    parsed_rows = []
    for l in lines[:30]:
        if l.strip():
            try:
                parsed_rows.append(next(csv.reader([l])))
            except Exception:
                parsed_rows.append([])
        else:
            parsed_rows.append([])
    
    skipped = 0
    max_cols = 0
    for i, r in enumerate(parsed_rows):
        non_empty = [c for c in r if c and c.strip()]
        if len(r) > max_cols and len(non_empty) >= 2:
            max_cols = len(r)
            skipped = i
    return skipped

def sanitize_json_val(v):
    if pd.isna(v):
        return None
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return None
    return v

def sanitize_record(record_dict):
    return {k: sanitize_json_val(v) for k, v in record_dict.items()}

@app.route('/', methods=['GET'])
def index():
    logger.info("[REQUEST] GET /")
    try:
        return render_template('index.html')
    except Exception as e:
        logger.info(f"[RESPONSE] GET / fallback (index.html not ready yet: {e})")
        return "AI Data Insight Builder - Server is Running!", 200

@app.route('/health', methods=['GET'])
def health():
    logger.info("[REQUEST] GET /health")
    api_key = os.getenv('GEMINI_API_KEY')
    api_key_configured = bool(api_key and api_key.strip() and api_key != 'your_gemini_api_key_here')
    
    res = {
        "status": "ok",
        "api_key_configured": api_key_configured,
        "model": os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
    }
    logger.info(f"[RESPONSE] status=200 api_key_configured={api_key_configured}")
    return jsonify(res), 200

@app.route('/inspect', methods=['POST'])
def inspect():
    logger.info("[REQUEST] POST /inspect")
    
    if 'file' not in request.files:
        logger.error("[ERROR] 파일이 전송되지 않았습니다.")
        return jsonify({"error": "업로드할 CSV 파일을 선택해 주세요."}), 400
        
    file = request.files['file']
    filename = file.filename or ""
    
    if not filename:
        logger.error("[ERROR] 파일명을 선택해 주세요.")
        return jsonify({"error": "파일을 선택해 주세요."}), 400
        
    if not filename.lower().endswith('.csv'):
        logger.error(f"[ERROR] 허용되지 않은 확장자: {filename}")
        return jsonify({"error": "CSV 파일(.csv)만 업로드할 수 있습니다."}), 400
        
    file_bytes = file.read()
    file_size = len(file_bytes)
    logger.info(f"[FILE] name={filename} size={file_size} bytes")
    
    if file_size == 0:
        logger.error("[ERROR] 빈 파일 업로드됨")
        return jsonify({"error": "업로드된 파일이 비어 있습니다 (0 Bytes)."}), 400
        
    encoding, text, lines = try_detect_encoding(file_bytes)
    logger.info(f"[ENCODING] 시도 결과: {encoding}")
    
    if not encoding:
        logger.error("[ERROR] 모든 인코딩 시도 실패")
        return jsonify({"error": "파일 인코딩을 해석할 수 없습니다. UTF-8 또는 CP949 인코딩으로 저장된 CSV 파일을 사용해 주세요."}), 400
        
    skipped_lines = detect_header_skipped_lines(lines)
    logger.info(f"[HEADER] 헤더 줄 감지 결과 (건너뛴 줄 수): {skipped_lines}")
    
    try:
        csv_content = "\n".join(lines[skipped_lines:])
        df = pd.read_csv(io.StringIO(csv_content), encoding=encoding)
    except Exception as e:
        logger.error(f"[ERROR] Pandas CSV 파싱 실패: {e}")
        return jsonify({"error": f"CSV 데이터 파싱 중 오류가 발생했습니다: {str(e)}"}), 400
        
    rows_count, cols_count = df.shape
    logger.info(f"[CSV] parsing 완료 rows={rows_count} columns={cols_count}")
    
    warnings = []
    
    unnamed_cols = [str(c) for c in df.columns if str(c).startswith('Unnamed:') or str(c).strip() == '']
    empty_cols = [str(c) for c in df.columns if df[c].isna().all()]
    
    if unnamed_cols:
        warnings.append(f"이름이 없는 열 또는 Unnamed 열이 {len(unnamed_cols)}개 발견되었습니다: {unnamed_cols}")
    if empty_cols:
        warnings.append(f"전체 행이 비어있는 열이 {len(empty_cols)}개 발견되었습니다: {empty_cols}")
        
    duplicate_rows = int(df.duplicated().sum())
    if duplicate_rows > 0:
        warnings.append(f"중복된 행이 {duplicate_rows}개 포함되어 있습니다.")
        
    column_dtypes = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
    year_candidate_cols = [str(c) for c in df.columns if re.match(r'^(19|20)\d{2}$', str(c).strip())]
    numeric_cols = [str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    categorical_cols = [str(c) for c in df.columns if str(c) not in numeric_cols and str(c) not in year_candidate_cols]
    
    missing_stats = {}
    for col in df.columns:
        sc = str(col)
        m_cnt = int(df[col].isna().sum())
        m_ratio = float(round((m_cnt / rows_count) * 100, 2)) if rows_count > 0 else 0.0
        missing_stats[sc] = {
            "missing_count": m_cnt,
            "missing_ratio": m_ratio
        }
        
    year_coverage = {}
    recommended_reference_year = None
    if year_candidate_cols:
        for yc in year_candidate_cols:
            valid_cnt = int(df[yc].dropna().astype(str).str.strip().ne('').sum())
            ratio = float(round((valid_cnt / rows_count) * 100, 2)) if rows_count > 0 else 0.0
            year_coverage[yc] = {
                "count": valid_cnt,
                "ratio": ratio
            }
        for yc in reversed(year_candidate_cols):
            if year_coverage[yc]["ratio"] >= 70.0:
                recommended_reference_year = yc
                break
        if not recommended_reference_year and year_candidate_cols:
            recommended_reference_year = max(year_candidate_cols, key=lambda y: year_coverage[y]["count"])
            
        if year_candidate_cols and year_coverage:
            latest_year = year_candidate_cols[-1]
            latest_ratio = year_coverage[latest_year]["ratio"]
            if latest_ratio < 50.0:
                warnings.append(f"최신 연도인 {latest_year}년 데이터 수집률이 {latest_ratio}%로 낮습니다. 권장 기준연도({recommended_reference_year}년) 활용을 권장합니다.")
                
    agg_keywords = ['world', 'oecd', 'euro area', 'european union', 'high income', 'low income', 'income', 'area', 'total', 'sub-saharan', 'latin america', 'caribbean', 'middle east', 'small states', 'demographic']
    label_col = df.columns[0]
    aggregate_candidates = []
    for idx, val in enumerate(df[label_col]):
        s = str(val).lower()
        matched = [kw for kw in agg_keywords if kw in s]
        if matched:
            aggregate_candidates.append({
                "row_index": idx,
                "label": str(val),
                "keyword_matched": matched[0]
            })
            
    if aggregate_candidates:
        warnings.append(f"World, Euro area 등 집계/그룹 행 후보가 {len(aggregate_candidates)}개 감지되었습니다. 국가 간 비교 시 제외를 권장합니다.")
        
    preview_df = df.head(10).to_dict(orient='records')
    preview_rows = [sanitize_record(r) for r in preview_df]
    
    res = {
        "filename": filename,
        "file_size": file_size,
        "encoding": encoding,
        "skipped_lines": skipped_lines,
        "row_count": int(rows_count),
        "col_count": int(cols_count),
        "column_names": [str(c) for c in df.columns],
        "column_dtypes": column_dtypes,
        "column_types_summary": {
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
            "year_candidate_columns": year_candidate_cols
        },
        "missing_stats": missing_stats,
        "duplicate_rows_count": duplicate_rows,
        "unnamed_columns": unnamed_cols,
        "empty_columns": empty_cols,
        "year_coverage": year_coverage,
        "recommended_reference_year": recommended_reference_year,
        "aggregate_rows_summary": {
            "count": len(aggregate_candidates),
            "candidates": aggregate_candidates[:15]
        },
        "preview_rows": preview_rows,
        "warnings": warnings,
        "memory_notice": "업로드된 데이터셋은 서버 메모리에 1개만 유지되며 서버 재시작 시 초기화됩니다."
    }
    
    CURRENT_DATASET["df"] = df
    CURRENT_DATASET["filename"] = filename
    CURRENT_DATASET["file_size"] = file_size
    CURRENT_DATASET["encoding"] = encoding
    CURRENT_DATASET["skipped_lines"] = skipped_lines
    CURRENT_DATASET["diagnosis"] = res
    CURRENT_DATASET["last_run_result"] = None
    CURRENT_DATASET["user_requirement"] = ""
    
    logger.info(f"[DIAGNOSE] 2차 진단 완료 rows={rows_count} cols={cols_count} warnings={len(warnings)}")
    return jsonify(res), 200

@app.route('/suggest', methods=['POST'])
def suggest():
    logger.info("[REQUEST] POST /suggest")
    
    if CURRENT_DATASET["df"] is None or CURRENT_DATASET["diagnosis"] is None:
        logger.error("[ERROR] 업로드된 데이터셋이 없습니다.")
        return jsonify({"error": "먼저 CSV 파일을 업로드하여 진단을 진행해 주세요."}), 400
        
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or not api_key.strip() or api_key == "your_gemini_api_key_here":
        logger.error("[ERROR] GEMINI_API_KEY 미설정")
        return jsonify({"error": "GEMINI_API_KEY가 설정되어 있지 않습니다. .env 파일을 확인해 주세요."}), 500
        
    data = request.get_json() or {}
    user_req = str(data.get("user_requirement", "")).strip()
    if user_req:
        CURRENT_DATASET["user_requirement"] = user_req
        logger.info(f"[REQUIREMENT] 사용자 맞춤 요구사항 반영: {user_req}")
        
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    diag = CURRENT_DATASET["diagnosis"]
    
    user_req_prompt_section = f"""
[★ Step 2.5 사용자 맞춤 요구사항 ★]
사용자가 특별히 다음과 같은 맞춤 분석 요구사항을 입력했습니다:
"{user_req}"

반드시 위 사용자의 맞춤 요구사항에서 언급한 특정 국가명(예: Korea, Rep., United States, Japan 등), 관심 연도, 질문 의도를 도구 선택과 params(예: items, reference_period, target_country, start_period 등)에 적극 반영하여 제안 카드를 생성하세요!
""" if user_req else ""

    prompt = f"""
당신은 수석 데이터 분석가 에이전트입니다.
사용자가 업로드한 CSV 데이터셋의 진단 결과 요약은 다음과 같습니다.

[데이터셋 진단 요약]
- 파일명: {diag['filename']}
- 행 수: {diag['row_count']}, 열 수: {diag['col_count']}
- 권장 기준연도: {diag['recommended_reference_year']}
- 연도 열 범위: {diag['column_types_summary']['year_candidate_columns'][0] if diag['column_types_summary']['year_candidate_columns'] else '없음'} ~ {diag['column_types_summary']['year_candidate_columns'][-1] if diag['column_types_summary']['year_candidate_columns'] else '없음'}
- 첫 번째 열(식별자): {diag['column_names'][0]}
- 경고 사항: {diag['warnings']}
{user_req_prompt_section}
[도구 카탈로그 (사용 가능한 도구 12개)]
1. reshape_wide_to_long : 연도 열을 행으로 접기 (Unpivot)
2. quality_report : 결측/중복/타입 품질 리포트
3. year_coverage : 연도별 값 개수 및 권장 기준연도 분석
4. detect_aggregates : 집계/그룹 행 후보 탐지
5. describe_numeric : 기술 통계 (평균, 중앙값, 표준편차 등)
6. trend_line : 선택 항목들의 연도별 변화 추이 (선 차트)
7. top_bottom_n : 기준연도 기준 상위/하위 N개 (수평 막대)
8. group_summary : 그룹별 평균/합계 요약 (막대 차트)
9. change_rate : 두 시점 사이 변화량(%p) (막대 차트)
10. distribution : 수치 분포 (히스토그램)
11. correlation_scatter : 두 연도/수치 간 상관관계 (산점도)
12. compare_one_vs_all : 특정 항목(한국 등) vs 전체 평균/중앙값 (강조 막대)

[엄격한 제안 규칙]
1. 반드시 위 카탈로그에 명시된 12개 도구명 중에서만 선택하세요. 카탈로그에 없는 도구는 제안할 수 없습니다.
2. 데이터셋에 존재하는 열(특히 권장 기준연도 '{diag['recommended_reference_year']}')만 사용하세요.
3. 가장 의미 있고 가치 있는 분석 3개 이상 6개 이하를 선택하여 추천하세요.
4. 모든 제안에는 params에 reference_period를 포함하세요.
5. 절대로 'Unnamed:'로 시작하거나 데이터가 비어있는 열 이름을 params로 제안하지 마세요.
6. 단순 데이터 구조 검사 도구(1~4번)보다, 데이터를 실제 분석하여 차트로 시각화하고 의미 있는 인사이트를 제공하는 핵심 분석 도구(top_bottom_n, trend_line, change_rate, compare_one_vs_all, distribution, correlation_scatter 등 5~12번 도구)를 최우선으로 제안하세요.

[출력 형식]
반드시 다음 구조의 JSON 형식으로만 응답하세요:
{{
  "suggestions": [
    {{
      "tool": "top_bottom_n",
      "params": {{
        "reference_period": "{diag['recommended_reference_year']}",
        "n": 10,
        "exclude_aggregates": true
      }},
      "reference_period": "{diag['recommended_reference_year']}",
      "why": "사용자 요구사항 및 데이터 특성에 맞춘 추천 이유 설명",
      "caution": "주의사항 설명"
    }}
  ]
}}
"""
    logger.info(f"[AI] suggest 요청 시작 (Model: {model_name}, Custom Req: bool({bool(user_req)}))")
    
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        response_text = response.text
        logger.info(f"[AI] 응답 수신 완료 ({len(response_text)} chars)")
        
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        clean_text = clean_text.strip()
        
        parsed_json = json.loads(clean_text)
        
        valid_suggestions = []
        if isinstance(parsed_json, dict) and "suggestions" in parsed_json:
            sug_list = parsed_json["suggestions"]
        elif isinstance(parsed_json, list):
            sug_list = parsed_json
        else:
            sug_list = []
            
        for item in sug_list:
            t_name = item.get("tool")
            if t_name in ALLOWED_TOOLS:
                valid_suggestions.append(item)
                
        logger.info(f"[AI] JSON 파싱 완료 (유효 제안 {len(valid_suggestions)}개)")
        return jsonify({"suggestions": valid_suggestions, "user_requirement": user_req}), 200
        
    except Exception as e:
        logger.error(f"[ERROR] Gemini API 통신/파싱 실패: {e}")
        return jsonify({"error": f"Gemini API 추천 생성 중 오류가 발생했습니다: {str(e)}"}), 500

@app.route('/run', methods=['POST'])
def run_tool():
    logger.info("[REQUEST] POST /run")
    
    if CURRENT_DATASET["df"] is None:
        logger.error("[ERROR] 업로드된 데이터셋 없음")
        return jsonify({"error": "먼저 CSV 파일을 업로드하여 진단을 진행해 주세요."}), 400
        
    data = request.get_json() or {}
    tool_name = data.get("tool")
    params = data.get("params") or {}
    
    if not tool_name or tool_name not in TOOL_MAPPING:
        logger.error(f"[ERROR] 유효하지 않은 도구: {tool_name}")
        return jsonify({"error": f"유효하지 않거나 지원하지 않는 분석 도구입니다: {tool_name}"}), 400
        
    if tool_name in ["top_bottom_n", "group_summary", "distribution", "compare_one_vs_all"] and not params.get("reference_period"):
        logger.error(f"[ERROR] {tool_name}에 필수 파라미터 reference_period 누락")
        return jsonify({"error": f"도구 '{tool_name}' 실행을 위해 기준 시점(reference_period) 파라미터가 필수입니다."}), 400
        
    func = TOOL_MAPPING[tool_name]
    df = CURRENT_DATASET["df"]
    
    try:
        res = func(df, **params)
        if isinstance(res, dict) and "error" in res:
            logger.error(f"[ERROR] 도구 로직 오류 ({tool_name}): {res['error']}")
            return jsonify({"error": res["error"]}), 400
            
        ref_p = res.get("reference_period", "전체")
        rows_u = res.get("rows_used", 0)
        rows_e = res.get("rows_excluded", 0)
        
        logger.info(f"[TOOL] 실행 완료 tool={tool_name} ref={ref_p} rows_used={rows_u} rows_excluded={rows_e}")
        
        CURRENT_DATASET["last_run_result"] = {
            "tool": tool_name,
            "params": params,
            "execution_output": res
        }
        
        return jsonify(res), 200
    except Exception as e:
        logger.error(f"[ERROR] 도구 실행 예외 ({tool_name}): {e}")
        return jsonify({"error": f"분석 도구 실행 중 오류가 발생했습니다: {str(e)}"}), 500

@app.route('/explain', methods=['POST'])
def explain():
    logger.info("[REQUEST] POST /explain")
    
    if CURRENT_DATASET["df"] is None or CURRENT_DATASET["diagnosis"] is None:
        logger.error("[ERROR] 업로드된 데이터셋 없음")
        return jsonify({"error": "먼저 CSV 파일을 업로드해 주세요."}), 400
        
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or not api_key.strip() or api_key == "your_gemini_api_key_here":
        logger.error("[ERROR] GEMINI_API_KEY 미설정")
        return jsonify({"error": "GEMINI_API_KEY가 설정되어 있지 않습니다."}), 500
        
    data = request.get_json() or {}
    mode = str(data.get("mode", "B")).upper()
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    
    diag = CURRENT_DATASET["diagnosis"]
    last_run = CURRENT_DATASET.get("last_run_result")
    user_req = CURRENT_DATASET.get("user_requirement", "")
    
    logger.info(f"[AI] explain 요청 시작 (Mode={mode}, Model={model_name})")
    
    if mode == "A":
        prompt = f"""
당신은 데이터 분석 보고서 작성자입니다.
데이터 파일명은 '{diag['filename']}' 이고, 행 수는 {diag['row_count']}개, 열 수는 {diag['col_count']}개 입니다.

위 정보만 가지고 이 데이터를 분석해서 종합 분석 보고서를 작성해 주세요.
"""
    else:
        if not last_run or not last_run.get("execution_output"):
            logger.error("[ERROR] 모드 B 실행에 필요한 Pandas 계산 결과(/run)가 없습니다.")
            return jsonify({"error": "먼저 분석 도구(/run)를 실행하여 계산 결과를 생성해 주세요."}), 400
            
        run_res = last_run["execution_output"]
        tool_name = last_run["tool"]
        
        user_req_explain_section = f"""
[★ Step 2.5 사용자 특별 맞춤 질문 ★]
사용자가 입력한 맞춤 분석 요구사항: "{user_req}"
위 질문/요구사항에 대해 '## 💡 핵심 인사이트 및 해석' 파트에서 질문자의 의도에 맞추어 직접 답을 제공해 주세요!
""" if user_req else ""

        prompt = f"""
당신은 수석 데이터 분석가 에이전트입니다.
파이썬(Pandas)이 실제 계산한 정확한 수치 데이터 결과를 바탕으로 중학생도 이해할 수 있는 명확한 데이터 해석 보고서를 작성하세요.

[Pandas 계산 결과 데이터 (진실의 유일한 출처)]
- 사용된 분석 도구: {tool_name}
- 실행 파라미터: {json.dumps(last_run['params'], ensure_ascii=False)}
- 기준 시점 (reference_period): {run_res.get('reference_period')}
- 분석에 사용된 행 수 (rows_used): {run_res.get('rows_used')}
- 제외된 행 수 (rows_excluded): {run_res.get('rows_excluded')} (제외 사유: {run_res.get('exclusion_reason')})
- 사용된 열 (columns_used): {run_res.get('columns_used')}
- 측정 단위 (unit): {run_res.get('unit')}
- 도구 주의사항 (caution): {run_res.get('caution')}
- 실제 수치 계산 결과 (result): {json.dumps(run_res.get('result'), ensure_ascii=False)}
{user_req_explain_section}
[엄격한 8가지 작성 규칙 (반드시 준수)]
1. 제공된 계산 결과(result)에 있는 숫자만 사용하세요. 직접 추가로 계산하거나 추정하지 마세요.
2. 데이터에 없는 국가, 연도, 열을 언급하지 마세요.
3. 기준 시점('{run_res.get('reference_period')}')과 제외된 행 수('{run_res.get('rows_excluded')}')를 반드시 본문에 명시하세요.
4. 상관관계를 인과관계로 표현하지 마세요. (상관관계는 원인과 결과가 아닙니다)
5. 지표의 정의와 출처를 보고서 앞부분에 표기하세요. (World Bank / ITU 통신 지표 데이터베이스)
6. 확인할 수 없는 것은 "이 데이터로는 확인할 수 없다"라고 솔직하게 쓰세요.
7. 중학생도 쉽게 이해할 수 있는 명확한 언어로 쓰되 정확성을 훼손하지 마세요.
8. 아래 지정된 Markdown 헤더 형식을 100% 동일하게 유지하여 출력하세요.

[출력 형식]
## 📌 핵심 분석 개요
## 📚 데이터 출처 및 지표 정의
## 🎯 분석 기준 및 정제 내역
## 📊 수치 계산 결과
## 💡 핵심 인사이트 및 해석
## ⚠️ 데이터 한계 및 유의사항
## 🚀 향후 추천 분석 방향
"""
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt
        )
        explanation_text = response.text
        logger.info(f"[AI] explain 응답 수신 완료 ({len(explanation_text)} chars)")
        
        return jsonify({
            "mode": mode,
            "explanation": explanation_text,
            "user_requirement": user_req
        }), 200
        
    except Exception as e:
        logger.error(f"[ERROR] Gemini explain 호출 실패: {e}")
        return jsonify({"error": f"Gemini 해석 생성 중 오류가 발생했습니다: {str(e)}"}), 500

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    logger.info("Starting Flask server on http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, debug=debug_mode)
