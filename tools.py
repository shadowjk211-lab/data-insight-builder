import re
import math
import numpy as np
import pandas as pd

def sanitize_val(v):
    if pd.isna(v):
        return None
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return None
    return v

def sanitize_record(record_dict):
    return {k: sanitize_val(v) for k, v in record_dict.items()}

def get_aggregate_mask(df, label_col):
    agg_keywords = ['world', 'oecd', 'euro area', 'european union', 'high income', 'low income', 'income', 'area', 'total', 'sub-saharan', 'latin america', 'caribbean', 'middle east', 'small states', 'demographic']
    mask = df[label_col].astype(str).str.lower().apply(lambda s: any(kw in s for kw in agg_keywords))
    return mask

def find_col(df, col_name):
    if col_name is None:
        return None
    sc = str(col_name).strip()
    for c in df.columns:
        if str(c).strip() == sc:
            return c
    return None

def get_valid_year_cols(df):
    valid_years = []
    for c in df.columns:
        sc = str(c).strip()
        if re.match(r'^(19|20)\d{2}$', sc):
            s = pd.to_numeric(df[c], errors='coerce')
            if not s.isna().all():
                valid_years.append(sc)
    return valid_years

KOREAN_COUNTRY_MAP = {
    '한국': ['korea, rep.', 'korea', 'south korea', 'republic of korea'],
    '대한민국': ['korea, rep.', 'korea', 'south korea', 'republic of korea'],
    '남한': ['korea, rep.', 'korea', 'south korea', 'republic of korea'],
    '북한': ['dem. people\'s rep.', 'north korea'],
    '미국': ['united states', 'usa', 'us'],
    '일본': ['japan'],
    '중국': ['china'],
    '독일': ['germany'],
    '영국': ['united kingdom', 'uk'],
    '프랑스': ['france'],
    '이탈리아': ['italy'],
    '캐나다': ['canada'],
    '호주': ['australia'],
    '오스트레일리아': ['australia'],
    '인도': ['india'],
    '러시아': ['russia', 'russian federation'],
    '브라질': ['brazil'],
    '베트남': ['vietnam', 'viet nam'],
    '태국': ['thailand'],
    '대만': ['taiwan'],
    '싱가포르': ['singapore'],
    '인도네시아': ['indonesia'],
    '멕시코': ['mexico'],
    '메시코': ['mexico'],
    '스페인': ['spain'],
    '스위스': ['switzerland'],
    '네덜란드': ['netherlands'],
    '스웨덴': ['sweden'],
    '노르웨이': ['norway'],
    '핀란드': ['finland'],
    '덴마크': ['denmark'],
    '사우디': ['saudi arabia'],
    '아랍에미리트': ['united arab emirates', 'uae'],
    '카타르': ['qatar']
}

def find_target_entity_match(df_work, label_col, target_input=None):
    if not target_input:
        return None
        
    candidates = []
    if isinstance(target_input, list):
        for item in target_input:
            s_item = str(item).strip()
            candidates.append(s_item)
            for kor_k, eng_list in KOREAN_COUNTRY_MAP.items():
                if kor_k in s_item:
                    candidates.extend(eng_list)
    else:
        raw_str = str(target_input).strip()
        candidates.append(raw_str)
        for kor_k, eng_list in KOREAN_COUNTRY_MAP.items():
            if kor_k in raw_str:
                candidates.extend(eng_list)
                
    if isinstance(target_input, str):
        words = [w.strip() for w in str(target_input).split() if len(w.strip()) >= 2]
        candidates.extend(words)
        
    for c in candidates:
        if not c:
            continue
        match = df_work[df_work[label_col].astype(str).str.contains(c, case=False, na=False)]
        if not match.empty:
            return match.iloc[0]
    return None

# Tool 1: reshape_wide_to_long
def reshape_wide_to_long(df, id_cols=None, var_name='year', value_name='value', **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    year_cols = get_valid_year_cols(df)
    if not year_cols:
        return {"error": "변환할 연도 열(19xx/20xx)을 찾지 못했습니다."}
        
    if not id_cols:
        id_cols = [str(c) for c in df.columns if not re.match(r'^(19|20)\d{2}$', str(c).strip()) and not str(c).startswith('Unnamed:')]
        
    melted = df.melt(id_vars=id_cols, value_vars=year_cols, var_name=var_name, value_name=value_name)
    rows_total = len(melted)
    
    melted_clean = melted.dropna(subset=[value_name]).copy()
    melted_clean = melted_clean[melted_clean[value_name].astype(str).str.strip().ne('')]
    rows_valid = len(melted_clean)
    rows_excluded = rows_total - rows_valid
    
    year_counts_series = melted_clean.groupby(var_name)[value_name].count()
    year_counts = {str(k): int(v) for k, v in year_counts_series.items()}
    
    records = [sanitize_record(r) for r in melted_clean.head(100).to_dict(orient='records')]
    
    return {
        "result": {
            "melted_shape": [int(melted_clean.shape[0]), int(melted_clean.shape[1])],
            "columns": list(melted_clean.columns),
            "year_counts": year_counts,
            "preview": records
        },
        "reference_period": f"{year_cols[0]} - {year_cols[-1]} (전체 {len(year_cols)}개 연도)",
        "rows_used": int(rows_valid),
        "rows_excluded": int(rows_excluded),
        "exclusion_reason": "수치 값이 비어있는(NaN/Null) 연도 행 제외",
        "columns_used": id_cols + [var_name, value_name],
        "unit": "행(Row) 기반 정돈된 데이터셋 (Unpivot)",
        "caution": "Unpivot 변환 후에는 전체 행 수가 증가합니다. 데이터 분석 시 연도 필터링을 함께 사용하세요."
    }

# Tool 2: quality_report
def quality_report(df, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    total_rows = len(df)
    total_cols = len(df.columns)
    
    missing_by_col = {}
    for c in df.columns:
        sc = str(c)
        m_cnt = int(df[c].isna().sum())
        m_rat = float(round(m_cnt / total_rows * 100, 2)) if total_rows > 0 else 0.0
        missing_by_col[sc] = {"count": m_cnt, "ratio": m_rat}
        
    duplicate_rows = int(df.duplicated().sum())
    unnamed_cols = [str(c) for c in df.columns if str(c).startswith('Unnamed:') or str(c).strip() == '']
    empty_cols = [str(c) for c in df.columns if df[c].isna().all()]
    dtypes_dict = {str(c): str(dtype) for c, dtype in df.dtypes.items()}
    
    return {
        "result": {
            "total_rows": int(total_rows),
            "total_cols": int(total_cols),
            "duplicate_rows": duplicate_rows,
            "unnamed_cols": unnamed_cols,
            "empty_cols": empty_cols,
            "missing_stats": missing_by_col,
            "dtypes": dtypes_dict
        },
        "reference_period": "전체 데이터셋 기준",
        "rows_used": int(total_rows),
        "rows_excluded": 0,
        "exclusion_reason": "없음 (전체 행 대상 품질 검사)",
        "columns_used": [str(c) for c in df.columns],
        "unit": "개수 / 비율 (%)",
        "caution": "결측 비율이 높은 열이나 Unnamed 열은 통계 계산 전 제거/전처리가 필요합니다."
    }

# Tool 3: year_coverage
def year_coverage(df, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    total_rows = len(df)
    year_cols = get_valid_year_cols(df)
    
    if not year_cols:
        return {"error": "연도 후보 열(19xx/20xx)이 데이터셋에 존재하지 않습니다."}
        
    coverage = {}
    for yc in year_cols:
        matched_c = find_col(df, yc)
        cnt = int(df[matched_c].dropna().astype(str).str.strip().ne('').sum())
        ratio = float(round(cnt / total_rows * 100, 2)) if total_rows > 0 else 0.0
        coverage[yc] = {"count": cnt, "ratio": ratio}
        
    rec_year = None
    for yc in reversed(year_cols):
        if coverage[yc]["ratio"] >= 70.0:
            rec_year = yc
            break
    if not rec_year and year_cols:
        rec_year = max(year_cols, key=lambda y: coverage[y]["count"])
        
    return {
        "result": {
            "year_coverage": coverage,
            "recommended_reference_year": rec_year,
            "total_year_columns": len(year_cols)
        },
        "reference_period": f"{year_cols[0]} - {year_cols[-1]}",
        "rows_used": int(total_rows),
        "rows_excluded": 0,
        "exclusion_reason": "없음",
        "columns_used": year_cols,
        "unit": "개수 / 비율 (%)",
        "caution": "최신 연도이더라도 데이터 충실도(입력률)가 낮은 해는 분석 시 왜곡을 유발할 수 있으므로 권장 기준연도를 사용하세요."
    }

# Tool 4: detect_aggregates
def detect_aggregates(df, label_col=None, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    agg_keywords = ['world', 'oecd', 'euro area', 'european union', 'high income', 'low income', 'income', 'area', 'total', 'sub-saharan', 'latin america', 'caribbean', 'middle east', 'small states', 'demographic']
    
    candidates = []
    for idx, val in enumerate(df[label_col]):
        s = str(val).lower()
        matched = [kw for kw in agg_keywords if kw in s]
        if matched:
            candidates.append({
                "row_index": int(idx + 1),
                "label": str(val),
                "keyword_matched": matched[0]
            })
            
    total_rows = len(df)
    agg_count = len(candidates)
    clean_countries_count = total_rows - agg_count
    
    return {
        "result": {
            "aggregate_count": int(agg_count),
            "clean_countries_count": int(clean_countries_count),
            "total_rows": int(total_rows),
            "candidates": candidates,
            "label_column_used": str(label_col)
        },
        "reference_period": "전체 데이터셋 기준",
        "rows_used": int(total_rows),
        "rows_excluded": int(agg_count),
        "exclusion_reason": f"대륙, 소득 그룹, 연합체 등 {agg_count}개 그룹 행 감지",
        "columns_used": [str(label_col)],
        "unit": "행 개수 및 비중 (%)",
        "caution": "개별 국가 수치와 집계 그룹 수치를 함께 분석하면 이중 계산(Double Counting) 문제가 발생하므로 필터링이 필요합니다."
    }

# Tool 5: describe_numeric
def describe_numeric(df, target_column=None, reference_period=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    label_col = df.columns[0]
    requested_col = reference_period if reference_period else target_column
    
    target_c = find_col(df, requested_col)
    
    if not target_c or str(target_c).startswith('Unnamed:'):
        year_cols = get_valid_year_cols(df)
        if year_cols:
            target_c = find_col(df, year_cols[-1])
        else:
            num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not str(c).startswith('Unnamed:') and not df[c].isna().all()]
            if num_cols:
                target_c = num_cols[-1]
            else:
                return {"error": "선택한 시점/열에 수치 데이터가 전부 비어있어 분석이 불가능합니다."}
                
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        agg_excluded = int(mask.sum())
        df_work = df_work[~mask]
        if agg_excluded > 0:
            excluded_reasons.append(f"집계 그룹 행 {agg_excluded}개 제외")
            
    s = pd.to_numeric(df_work[target_c], errors='coerce')
    valid_s = s.dropna()
    null_excluded = len(df_work) - len(valid_s)
    if null_excluded > 0:
        excluded_reasons.append(f"결측치(빈값) {null_excluded}개 제외")
        
    if valid_s.empty:
        return {"error": f"선택한 시점('{target_c}')의 수치가 모두 비어있어 분석이 불가능합니다."}
        
    stats = {
        "count": int(len(valid_s)),
        "mean": float(round(valid_s.mean(), 4)),
        "std": float(round(valid_s.std(), 4)) if len(valid_s) > 1 else 0.0,
        "min": float(round(valid_s.min(), 4)),
        "q25": float(round(valid_s.quantile(0.25), 4)),
        "median": float(round(valid_s.median(), 4)),
        "q75": float(round(valid_s.quantile(0.75), 4)),
        "max": float(round(valid_s.max(), 4))
    }
    
    target_param = kwargs.get('target_country') or kwargs.get('target_entity') or kwargs.get('items')
    target_row = find_target_entity_match(df_work, label_col, target_param)
    if target_row is not None and not pd.isna(target_row[target_c]):
        t_label = str(target_row[label_col])
        t_val = sanitize_val(float(target_row[target_c]))
        stats["target_entity_info"] = {
            "label": t_label,
            "value": t_val
        }
    
    total_excluded = initial_rows - len(valid_s)
    ex_reason_str = ", ".join(excluded_reasons) if excluded_reasons else "없음"
    
    return {
        "result": stats,
        "reference_period": str(target_c),
        "rows_used": int(len(valid_s)),
        "rows_excluded": int(total_excluded),
        "exclusion_reason": ex_reason_str,
        "columns_used": [str(target_c)],
        "unit": "수치 단위 (비율 %, 개수 등)",
        "caution": "평균값은 극단적인 이상치(Outlier)의 영향을 받기 쉽습니다. 중앙값(Median)과 함께 비교하세요."
    }

# Tool 6: trend_line
def trend_line(df, target_entities=None, items=None, reference_period=None, start_year=None, end_year=None, label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    if not target_entities:
        target_entities = items
        
    df_work = df.copy()
    initial_rows = len(df_work)
    
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        df_work = df_work[~mask]
        
    year_cols = get_valid_year_cols(df)
    if not year_cols:
        return {"error": "추이 분석을 위한 유효한 연도 열(19xx/20xx)을 찾을 수 없습니다."}
        
    ref_yr = reference_period if (reference_period and find_col(df, reference_period)) else year_cols[-1]
    ref_c = find_col(df_work, ref_yr) or find_col(df_work, year_cols[-1])
    
    if not target_entities or not isinstance(target_entities, list):
        targets = []
        target_param = kwargs.get('target_country') or kwargs.get('target_entity')
        matched_target = find_target_entity_match(df_work, label_col, target_param)
        if matched_target is not None:
            targets.append(str(matched_target[label_col]))
            
        df_work[ref_c] = pd.to_numeric(df_work[ref_c], errors='coerce')
        top_others = df_work.sort_values(by=ref_c, ascending=False)[label_col].dropna().unique()
        for o in top_others:
            so = str(o)
            if so not in targets and len(targets) < 5:
                targets.append(so)
        target_entities = targets
        
    series_list = []
    used_rows = 0
    for entity in target_entities:
        row = df_work[df_work[label_col].astype(str) == str(entity)]
        if not row.empty:
            used_rows += 1
            vals = []
            for y in year_cols:
                yc = find_col(df_work, y)
                v = pd.to_numeric(row.iloc[0][yc], errors='coerce')
                vals.append(sanitize_val(float(v)) if not pd.isna(v) else None)
            series_list.append({
                "name": str(entity),
                "data": vals
            })
            
    rows_excluded = initial_rows - used_rows
    
    return {
        "result": {
            "years": year_cols,
            "series": series_list,
            "chart_type": "line"
        },
        "reference_period": f"{year_cols[0]} - {year_cols[-1]}",
        "rows_used": int(used_rows),
        "rows_excluded": int(rows_excluded),
        "exclusion_reason": f"선택된 {len(series_list)}개 항목 외의 국가/그룹 및 결측/집계 행 제외",
        "columns_used": [str(label_col)] + year_cols,
        "unit": "연도별 수치 (Line Chart)",
        "caution": "연도별 데이터가 일부 중간에 빠진(Null) 구간은 선이 끊겨 보일 수 있습니다."
    }

# Tool 7: top_bottom_n
def top_bottom_n(df, reference_period=None, n=10, value_column=None, label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    requested_col = reference_period if reference_period else value_column
    val_c = find_col(df, requested_col)
    
    if not val_c or str(val_c).startswith('Unnamed:'):
        year_cols = get_valid_year_cols(df)
        if year_cols:
            val_c = find_col(df, year_cols[-1])
        else:
            return {"error": "유효한 수치 기준 연도/열을 선택해 주세요."}
            
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        agg_cnt = int(mask.sum())
        df_work = df_work[~mask]
        if agg_cnt > 0:
            excluded_reasons.append(f"집계 그룹 {agg_cnt}개 행 제외")
            
    df_work[val_c] = pd.to_numeric(df_work[val_c], errors='coerce')
    valid_df = df_work.dropna(subset=[val_c]).sort_values(by=val_c, ascending=False)
    
    null_cnt = len(df_work) - len(valid_df)
    if null_cnt > 0:
        excluded_reasons.append(f"{val_c}년 수치 결측치 {null_cnt}개 행 제외")
        
    if valid_df.empty:
        return {"error": f"선택 시점('{val_c}')의 데이터 수치가 전부 비어있어 순위 산출이 불가능합니다."}
        
    top_n_df = valid_df.head(int(n))
    bottom_n_df = valid_df.tail(int(n)).iloc[::-1]
    
    top_n = [{"label": str(r[label_col]), "value": sanitize_val(float(r[val_c]))} for _, r in top_n_df.iterrows()]
    bottom_n = [{"label": str(r[label_col]), "value": sanitize_val(float(r[val_c]))} for _, r in bottom_n_df.iterrows()]
    
    target_param = kwargs.get('target_country') or kwargs.get('target_entity') or kwargs.get('items')
    target_row = find_target_entity_match(valid_df, label_col, target_param)
    target_info = None
    if target_row is not None:
        t_label = str(target_row[label_col])
        t_val = sanitize_val(float(target_row[val_c]))
        rank = list(valid_df.index).index(target_row.name) + 1
        target_info = {
            "label": t_label,
            "value": t_val,
            "rank": int(rank),
            "total_countries": int(len(valid_df))
        }
        
        top_labels = [item["label"] for item in top_n]
        if t_label not in top_labels:
            top_n.append({
                "label": f"🎯 {t_label} (#{rank}위)",
                "value": t_val,
                "is_target": True
            })
        
    used_rows = len(valid_df)
    excluded_rows = initial_rows - used_rows
    ex_reason_str = ", ".join(excluded_reasons) if excluded_reasons else "없음"
    
    result_data = {
        "top_n": top_n,
        "bottom_n": bottom_n,
        "chart_type": "bar"
    }
    if target_info:
        result_data["target_entity_info"] = target_info
    
    return {
        "result": result_data,
        "reference_period": str(val_c),
        "rows_used": int(used_rows),
        "rows_excluded": int(excluded_rows),
        "exclusion_reason": ex_reason_str,
        "columns_used": [str(label_col), str(val_c)],
        "unit": "수치 (Horizontal Bar Chart)",
        "caution": f"{val_c}년 단일 시점 기준 순위입니다. 조사 미완료 국가는 제외되었습니다."
    }

# Tool 8: group_summary
def group_summary(df, reference_period=None, group_column=None, agg_func='mean', label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    val_c = find_col(df, reference_period)
    if not val_c or str(val_c).startswith('Unnamed:'):
        year_cols = get_valid_year_cols(df)
        if year_cols:
            val_c = find_col(df, year_cols[-1])
        else:
            return {"error": "유효한 기준 시점이 존재하지 않습니다."}
            
    group_c = find_col(df, group_column)
    if not group_c or str(group_c).startswith('Unnamed:'):
        text_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and not str(c).startswith('Unnamed:') and not re.match(r'^(19|20)\d{2}$', str(c))]
        if len(text_cols) >= 2:
            group_c = text_cols[1]
        else:
            group_c = label_col
            
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates and group_c == label_col:
        mask = get_aggregate_mask(df_work, label_col)
        df_work = df_work[~mask]
        
    df_work[val_c] = pd.to_numeric(df_work[val_c], errors='coerce')
    valid_df = df_work.dropna(subset=[val_c, group_c])
    
    null_cnt = initial_rows - len(valid_df)
    if null_cnt > 0:
        excluded_reasons.append(f"결측치/집계 {null_cnt}개 행 제외")
        
    if valid_df.empty:
        return {"error": f"선택 시점('{val_c}')의 수치가 전부 비어있어 그룹 요약이 불가능합니다."}
        
    if agg_func == 'sum':
        grouped = valid_df.groupby(group_c)[val_c].sum()
    elif agg_func == 'count':
        grouped = valid_df.groupby(group_c)[val_c].count()
    else:
        grouped = valid_df.groupby(group_c)[val_c].mean()
        
    grouped = grouped.sort_values(ascending=False).head(15)
    groups_list = [{"group": str(k), "value": sanitize_val(float(v))} for k, v in grouped.items()]
    
    target_param = kwargs.get('target_country') or kwargs.get('target_entity') or kwargs.get('items')
    target_row = find_target_entity_match(valid_df, label_col, target_param)
    target_info = None
    if target_row is not None:
        t_label = str(target_row[label_col])
        t_val = sanitize_val(float(target_row[val_c]))
        target_info = {"label": t_label, "value": t_val}
        
    result_data = {
        "groups": groups_list,
        "agg_function": agg_func,
        "group_column": str(group_c),
        "chart_type": "bar"
    }
    if target_info:
        result_data["target_entity_info"] = target_info
    
    return {
        "result": result_data,
        "reference_period": str(val_c),
        "rows_used": int(len(valid_df)),
        "rows_excluded": int(null_cnt),
        "exclusion_reason": ", ".join(excluded_reasons) if excluded_reasons else "없음",
        "columns_used": [str(group_c), str(val_c)],
        "unit": f"그룹별 {agg_func} 수치",
        "caution": "그룹 내 속한 항목 수가 적은 그룹은 평균 해석 시 유의해야 합니다."
    }

# Tool 9: change_rate
def change_rate(df, start_period="2014", end_period=None, reference_period=None, start_year=None, end_year=None, top_n=10, label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    year_cols = get_valid_year_cols(df)
    start_c = find_col(df, start_period or start_year) or (find_col(df, year_cols[0]) if year_cols else None)
    end_c = find_col(df, end_period or reference_period or end_year) or (find_col(df, year_cols[-1]) if year_cols else None)
    
    if not start_c or not end_c or str(start_c).startswith('Unnamed:') or str(end_c).startswith('Unnamed:'):
        if len(year_cols) >= 2:
            start_c, end_c = find_col(df, year_cols[0]), find_col(df, year_cols[-1])
        else:
            return {"error": "변화율을 산출할 두 연도가 유효하지 않습니다."}
            
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        agg_cnt = int(mask.sum())
        df_work = df_work[~mask]
        if agg_cnt > 0:
            excluded_reasons.append(f"집계 그룹 {agg_cnt}개 행 제외")
            
    df_work[start_c] = pd.to_numeric(df_work[start_c], errors='coerce')
    df_work[end_c] = pd.to_numeric(df_work[end_c], errors='coerce')
    
    valid_df = df_work.dropna(subset=[start_c, end_c]).copy()
    null_cnt = len(df_work) - len(valid_df)
    
    if null_cnt > 0:
        excluded_reasons.append(f"{start_c}년 또는 {end_c}년 수치 결측 행 {null_cnt}개 제외")
        
    if valid_df.empty:
        return {"error": f"두 시점('{start_c}', '{end_c}') 모두 유효한 수치를 가진 데이터가 없습니다."}
        
    valid_df['diff'] = valid_df[end_c] - valid_df[start_c]
    
    sorted_df = valid_df.sort_values(by='diff', ascending=False)
    top_gainers_df = sorted_df.head(int(top_n))
    top_decliners_df = sorted_df.tail(int(top_n)).iloc[::-1]
    
    gainers = [{"label": str(r[label_col]), "value": sanitize_val(float(r['diff']))} for _, r in top_gainers_df.iterrows()]
    decliners = [{"label": str(r[label_col]), "value": sanitize_val(float(r['diff']))} for _, r in top_decliners_df.iterrows()]
    
    target_param = kwargs.get('target_country') or kwargs.get('target_entity') or kwargs.get('items')
    target_row = find_target_entity_match(valid_df, label_col, target_param)
    target_info = None
    if target_row is not None:
        t_label = str(target_row[label_col])
        t_start = sanitize_val(float(target_row[start_c]))
        t_end = sanitize_val(float(target_row[end_c]))
        t_diff = sanitize_val(float(target_row['diff']))
        rank = list(sorted_df.index).index(target_row.name) + 1
        target_info = {
            "label": t_label,
            "start_value": t_start,
            "end_value": t_end,
            "diff": t_diff,
            "rank": int(rank),
            "total_countries": int(len(valid_df))
        }
        
        gainer_labels = [g["label"] for g in gainers]
        if t_label not in gainer_labels:
            gainers.append({
                "label": f"🎯 {t_label} (#{rank}위)",
                "value": t_diff,
                "is_target": True
            })
        
    used_rows = len(valid_df)
    excluded_rows = initial_rows - used_rows
    
    result_data = {
        "start_period": str(start_c),
        "end_period": str(end_c),
        "top_gainers": gainers,
        "top_decliners": decliners,
        "chart_type": "bar"
    }
    if target_info:
        result_data["target_entity_info"] = target_info
    
    return {
        "result": result_data,
        "reference_period": f"{start_c} -> {end_c}",
        "rows_used": int(used_rows),
        "rows_excluded": int(excluded_rows),
        "exclusion_reason": ", ".join(excluded_reasons) if excluded_reasons else "없음",
        "columns_used": [str(label_col), str(start_c), str(end_c)],
        "unit": "변화량 (%p 차이)",
        "caution": "초기 수치가 매우 작았던 경우 변화율(%)이 왜곡되어 크게 보일 수 있으므로 절대 변화량(%p)과 함께 보아야 합니다."
    }

# Tool 10: distribution
def distribution(df, reference_period=None, bins=10, value_column=None, label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    requested_col = reference_period if reference_period else value_column
    val_c = find_col(df, requested_col)
    
    if not val_c or str(val_c).startswith('Unnamed:'):
        year_cols = get_valid_year_cols(df)
        if year_cols:
            val_c = find_col(df, year_cols[-1])
        else:
            return {"error": "분포를 측정할 유효한 수치 열을 선택해 주세요."}
            
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        agg_cnt = int(mask.sum())
        df_work = df_work[~mask]
        if agg_cnt > 0:
            excluded_reasons.append(f"집계 그룹 {agg_cnt}개 행 제외")
            
    s = pd.to_numeric(df_work[val_c], errors='coerce').dropna()
    null_cnt = len(df_work) - len(s)
    if null_cnt > 0:
        excluded_reasons.append(f"결측치 {null_cnt}개 행 제외")
        
    if s.empty:
        return {"error": f"선택 시점('{val_c}')의 수치가 모두 비어있어 분포 측정에 실패했습니다."}
        
    counts, bin_edges = np.histogram(s, bins=int(bins))
    
    bin_labels = []
    for i in range(len(counts)):
        bin_labels.append(f"{bin_edges[i]:.1f} ~ {bin_edges[i+1]:.1f}")
        
    hist_data = [{"bin": bin_labels[i], "count": int(counts[i])} for i in range(len(counts))]
    
    target_param = kwargs.get('target_country') or kwargs.get('target_entity') or kwargs.get('items')
    target_row = find_target_entity_match(df_work, label_col, target_param)
    target_info = None
    if target_row is not None and not pd.isna(target_row[val_c]):
        t_label = str(target_row[label_col])
        t_val = float(target_row[val_c])
        bin_idx = np.digitize([t_val], bin_edges)[0] - 1
        bin_idx = max(0, min(bin_idx, len(bin_labels) - 1))
        target_info = {
            "label": t_label,
            "value": sanitize_val(t_val),
            "belonging_bin": bin_labels[bin_idx]
        }
        
    result_data = {
        "histogram": hist_data,
        "chart_type": "bar"
    }
    if target_info:
        result_data["target_entity_info"] = target_info
    
    return {
        "result": result_data,
        "reference_period": str(val_c),
        "rows_used": int(len(s)),
        "rows_excluded": int(initial_rows - len(s)),
        "exclusion_reason": ", ".join(excluded_reasons) if excluded_reasons else "없음",
        "columns_used": [str(val_c)],
        "unit": "해당 구간 국가/항목 수 (Histogram)",
        "caution": "구간(Bin) 개수에 따라 데이터 분포 모양이 달라져 보일 수 있습니다."
    }

# Tool 11: correlation_scatter
def correlation_scatter(df, reference_period=None, col1=None, col2=None, label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    year_cols = get_valid_year_cols(df)
    c1 = find_col(df, col1)
    c2 = find_col(df, col2)
    
    if not c1 or not c2 or str(c1).startswith('Unnamed:') or str(c2).startswith('Unnamed:'):
        if len(year_cols) >= 2:
            c1 = find_col(df, year_cols[-2])
            c2 = find_col(df, reference_period) or find_col(df, year_cols[-1])
            if c1 == c2 and len(year_cols) >= 2:
                c1 = find_col(df, year_cols[0])
        else:
            return {"error": "상관관계 분석을 위한 두 수치 연도 열을 선택해 주세요."}
            
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        agg_cnt = int(mask.sum())
        df_work = df_work[~mask]
        if agg_cnt > 0:
            excluded_reasons.append(f"집계 그룹 {agg_cnt}개 행 제외")
            
    df_work[c1] = pd.to_numeric(df_work[c1], errors='coerce')
    df_work[c2] = pd.to_numeric(df_work[c2], errors='coerce')
    
    valid_df = df_work.dropna(subset=[c1, c2])
    null_cnt = len(df_work) - len(valid_df)
    if null_cnt > 0:
        excluded_reasons.append(f"결측치 {null_cnt}개 행 제외")
        
    if len(valid_df) < 2:
        return {"error": f"두 열('{c1}', '{c2}')의 수치가 비어있어 상관관계 산출이 불가능합니다."}
        
    r_val = float(round(valid_df[c1].corr(valid_df[c2]), 4))
    
    points = [
        {"x": sanitize_val(float(r[c1])), "y": sanitize_val(float(r[c2])), "label": str(r[label_col])}
        for _, r in valid_df.iterrows()
    ]
    
    target_param = kwargs.get('target_country') or kwargs.get('target_entity') or kwargs.get('items')
    target_row = find_target_entity_match(valid_df, label_col, target_param)
    target_info = None
    if target_row is not None:
        t_label = str(target_row[label_col])
        t_x = sanitize_val(float(target_row[c1]))
        t_y = sanitize_val(float(target_row[c2]))
        target_info = {
            "label": t_label,
            "x_val": t_x,
            "y_val": t_y
        }
        
    result_data = {
        "correlation_r": r_val,
        "col1_name": str(c1),
        "col2_name": str(c2),
        "points": points,
        "chart_type": "scatter"
    }
    if target_info:
        result_data["target_entity_info"] = target_info
    
    return {
        "result": result_data,
        "reference_period": f"{c1} vs {c2}",
        "rows_used": int(len(valid_df)),
        "rows_excluded": int(initial_rows - len(valid_df)),
        "exclusion_reason": ", ".join(excluded_reasons) if excluded_reasons else "없음",
        "columns_used": [str(label_col), str(c1), str(c2)],
        "unit": "상관계수 r (-1.0 ~ +1.0) & 산점도",
        "caution": "CRITICAL: 상관관계는 인과관계가 아닙니다. 두 변수가 함께 움직인다고 해서 하나가 다른 하나의 원인임을 의미하지는 않습니다."
    }

# Tool 12: compare_one_vs_all
def compare_one_vs_all(df, reference_period=None, target_entity='Korea, Rep.', target_country=None, label_col=None, exclude_aggregates=True, **kwargs):
    if df is None or df.empty:
        return {"error": "데이터셋이 비어 있습니다."}
        
    if not label_col:
        label_col = df.columns[0]
        
    if target_country and not target_entity:
        target_entity = target_country
    elif target_country:
        target_entity = target_country
        
    val_c = find_col(df, reference_period)
    if not val_c or str(val_c).startswith('Unnamed:'):
        year_cols = get_valid_year_cols(df)
        if year_cols:
            val_c = find_col(df, year_cols[-1])
        else:
            return {"error": "유효한 기준 시점이 존재하지 않습니다."}
            
    df_work = df.copy()
    initial_rows = len(df_work)
    
    excluded_reasons = []
    if exclude_aggregates:
        mask = get_aggregate_mask(df_work, label_col)
        agg_cnt = int(mask.sum())
        df_work = df_work[~mask]
        if agg_cnt > 0:
            excluded_reasons.append(f"집계 그룹 {agg_cnt}개 행 제외")
            
    df_work[val_c] = pd.to_numeric(df_work[val_c], errors='coerce')
    valid_df = df_work.dropna(subset=[val_c])
    
    null_cnt = initial_rows - len(valid_df)
    if null_cnt > 0:
        excluded_reasons.append(f"결측치 {null_cnt}개 행 제외")
        
    if valid_df.empty:
        return {"error": f"선택 시점('{val_c}') 수치가 전부 비어있어 비교가 불가능합니다."}
        
    target_row = find_target_entity_match(valid_df, label_col, target_entity)
    if target_row is None:
        target_row = valid_df.iloc[0]
        
    target_name = str(target_row[label_col])
    target_val = float(target_row[val_c])
    
    overall_mean = float(round(valid_df[val_c].mean(), 2))
    overall_median = float(round(valid_df[val_c].median(), 2))
    
    comparison = [
        {"label": target_name, "value": sanitize_val(target_val), "is_target": True},
        {"label": "전체 평균", "value": sanitize_val(overall_mean), "is_target": False},
        {"label": "전체 중앙값", "value": sanitize_val(overall_median), "is_target": False}
    ]
    
    return {
        "result": {
            "target_name": target_name,
            "target_value": sanitize_val(target_val),
            "overall_mean": overall_mean,
            "overall_median": overall_median,
            "comparison": comparison,
            "chart_type": "bar"
        },
        "reference_period": str(val_c),
        "rows_used": int(len(valid_df)),
        "rows_excluded": int(initial_rows - len(valid_df)),
        "exclusion_reason": ", ".join(excluded_reasons) if excluded_reasons else "없음",
        "columns_used": [str(label_col), str(val_c)],
        "unit": "비교 수치 (Highlight Bar Chart)",
        "caution": f"{target_name}의 {val_c}년 수치를 전체 평균 및 중앙값과 1:1 강조 비교한 결과입니다."
    }
