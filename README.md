# 📊 AI Data Insight Builder

> **공공/세계은행 CSV 데이터 자동 진단부터 100% Pandas 수치 계산, Chart.js 시각화, Gemini AI 분석 보고서 생성까지 단 5단계로 끝내는 에이전틱 웹 애플리케이션**

![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python: 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![Flask: 3.1+](https://img.shields.io/badge/Framework-Flask_3.1-green.svg)
![AI Model: Gemini 3.1 Flash Lite](https://img.shields.io/badge/AI-Gemini_3.1_Flash_Lite-purple.svg)

---

## 🌟 주요 특징 (Key Features)

- **🔍 Step 1 & 2: CSV 파일 자동 인코딩 감지 및 품질 진단**
  - UTF-8-BOM, UTF-8, CP949, EUC-KR 인코딩을 자동 판별합니다.
  - 상위 불필요한 메타데이터 헤더 행(예: 4줄 건너뛰기)을 자동으로 탐지해 데이터프레임으로 변환합니다.
  - 연도별 데이터 입력률(Coverage)을 계산하여 가장 데이터가 충실한 **`⭐ 권장 기준연도`**를 자동 제안합니다.

- **✏️ Step 2.5: 사용자 맞춤 분석 요구사항 입력**
  - **전체 데이터 자동 제안 모드:** 요구사항 입력 없이 즉시 데이터셋 전체 기준 최적의 도구 4가지를 AI가 추천합니다.
  - **나만의 맞춤 입력 모드:** 관심 국가(예: 한국, 미국, 일본), 연도, 분석 질문을 입력하면 해당 요구사항에 핀포인트로 맞춘 추천 도구 및 보고서를 생성합니다.

- **⚙️ Step 3: 12종 Pandas 분석 도구 카탈로그 & AI 추천 뱃지**
  - Gemini AI가 데이터 특성을 파악하여 추천 순위 뱃지(`🌟 [AI 추천 1순위]`)를 부착합니다.
  - 사용자가 12가지 분석 도구와 시점/연도를 자유롭게 조합하여 수동 실행할 수 있습니다.

- **📊 Step 4: 100% Pandas 수치 계산 & Chart.js 하이라이트 시각화**
  - AI의 임의 지어내기(Hallucination)를 0% 차단하기 위해 모든 계산은 파이썬 Pandas 알고리즘이 엄격히 수행합니다.
  - **타깃 핀포인트 자동 추적 (Target Entity Tracking):** 관심 대상(예: 한국)이 상위 10위 밖(예: 13위)에 있더라도 수치와 순위(`🎯 Korea, Rep. (#13위)`)를 100% 추적하여 차트에 전용 색상으로 강조 표시합니다.
  - **비교 연도 자유 변경 바 (Dual-Year Controls):** 상관관계(`correlation_scatter`)나 변화량(`change_rate`) 분석 시 X축/Y축 연도를 자유롭게 바꾸며 즉시 재계산할 수 있습니다.

- **📝 Step 5: 표준 7대 목차 준수 AI 보고서 & README.md 파일 다운로드**
  - 7대 정식 비즈니스 리포트 목차(`📌 핵심 분석 개요`, `📚 데이터 출처`, `🎯 정제 내역`, `📊 수치 계산 결과`, `💡 핵심 인사이트`, `⚠️ 유의사항`, `🚀 향후 추천 방향`)를 엄격히 준수합니다.
  - 작성된 보고서를 버튼 한 번으로 **`📥 README.md`** 파일로 즉시 다운로드하여 깃허브나 보고서용으로 활용할 수 있습니다.

---

## 🛠️ 지원되는 12가지 분석 도구 (12 Analytical Tools)

| 번호 | 분석 도구 키 (Tool Key) | 설명 및 차트 스펙 |
|:---:|:---|:---|
| **01** | `top_bottom_n` | 📊 상위/하위 N개 국가/항목 수치 비교 (Horizontal Bar Chart) |
| **02** | `trend_line` | 📈 연도별 시계열 수치 변화 추이 (Multi-Line Chart) |
| **03** | `compare_one_vs_all` | 🎯 특정 대상 수치 vs 전체 평균 & 중앙값 1:1 하이라이트 비교 |
| **04** | `distribution` | 📶 10개 구간별 수치 분포 측정 (Histogram Bar Chart) |
| **05** | `change_rate` | 🚀 두 시점 사이 수치 절대 변화량(%p) 및 상위/하위 산출 |
| **06** | `group_summary` | 🏷️ 그룹/카테고리별 수치 평균/합계/개수 요약 |
| **07** | `correlation_scatter` | 🌌 두 연도/변수 간 피어슨 상관계수($r$) 계산 및 산점도 (Scatter Plot) |
| **08** | `describe_numeric` | 🔢 평균, 표준편차, 최소값, 25%, 중앙값, 75%, 최대값 기술통계 |
| **09** | `year_coverage` | 📅 연도별 데이터 입력률/수집률 검사 및 권장연도 탐지 |
| **10** | `detect_aggregates` | 🔍 대륙/소득그룹 등 집계 행 탐지 (Doughnut Chart + 상세 테이블) |
| **11** | `reshape_wide_to_long` | 🔄 Wide형 데이터를 Tidy Data(Standard Long Format)로 Unpivot 변환 |
| **12** | `quality_report` | 📋 데이터셋 전체 결측률 차트 및 열별 Dtype 품질 검사 리포트 |

---

## 🏗️ 기술 스택 (Tech Stack)

- **Backend:** Python 3.11, Flask 3.1, Pandas, NumPy, `google-genai` (Gemini 3.1 Flash Lite API)
- **Frontend:** HTML5, Vanilla CSS3 (Dark Mode Glassmorphism), JavaScript (ES6+), Chart.js, Marked.js
- **Design Token:** Inter & Outfit Modern Google Typography, Custom HSL Fluid Palette

---

## 📁 프로젝트 구조 (Project Structure)

```text
data-insight-builder/
├── app.py                 # Flask 웹 서버, API 엔드포인트 및 Gemini 프롬프트 로직
├── tools.py               # 12개 Pandas 데이터 계산 도구 및 타깃 동적 추적 모듈
├── templates/
│   └── index.html         # 모던 글래스모피즘 Single Page Application UI 템플릿
├── static/
│   ├── style.css          # 디자인 시스템, CSS 변수 및 반응형 레이아웃 스타일
│   └── app.js             # 비동기 Fetch 통신, Chart.js 렌더링 및 파일 다운로드 로직
├── data/                  # 테스트용 샘플 CSV 데이터셋 폴더
├── .env.example           # 환경 변수 설정 템플릿 (Gemini API 키 설정용)
├── .gitignore             # Git 버전 관리 제외 파일 목록
├── requirements.txt       # 프로젝트 파이썬 패키지 의존성 목록
└── README.md              # 프로젝트 안내 문서
```

---

## 🚀 시작하기 (Getting Started)

### 1. 저장소 클론 (Clone Repository)
```bash
git clone https://github.com/your-username/data-insight-builder.git
cd data-insight-builder
```

### 2. 가상환경 생성 및 패키지 설치 (Virtual Environment & Install)

**Windows PowerShell:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy Unrestricted -Scope Process
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. 환경 변수 설정 (Environment Variables)
프로젝트 루트 디렉토리에 `.env` 파일을 생성하고 발급받은 Google Gemini API 키를 입력합니다:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

### 4. 앱 실행 (Run Application)
```bash
python app.py
```
실행 후 웹 브라우저를 열고 `http://127.0.0.1:5000` 로 접속합니다.

---

## 🛡️ 라이선스 (License)

이 프로젝트는 [MIT License](LICENSE)에 따라 자유롭게 이용하실 수 있습니다.
