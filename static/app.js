/* ==========================================================================
   AI Data Insight Builder - Frontend Logic & Chart.js Integration
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    console.log('[PAGE] 페이지 로드 완료');
    
    // Global State
    let selectedFile = null;
    let currentDiagnosis = null;
    let currentChartInstance = null;
    let currentToolName = null;
    let latestExplanationMarkdown = '';
    
    // DOM Elements
    const healthBadge = document.getElementById('health-badge');
    const healthText = document.getElementById('health-text');
    
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('csv-file-input');
    const fileInfoBar = document.getElementById('file-info-bar');
    const selectedFileName = document.getElementById('selected-file-name');
    const selectedFileSize = document.getElementById('selected-file-size');
    const btnInspect = document.getElementById('btn-inspect');
    const spinnerInspect = document.getElementById('spinner-inspect');
    
    const sectionDiagnosis = document.getElementById('section-diagnosis');
    const kpiEncoding = document.getElementById('kpi-encoding');
    const kpiSkippedLines = document.getElementById('kpi-skipped-lines');
    const kpiShape = document.getElementById('kpi-shape');
    const kpiRecYear = document.getElementById('kpi-rec-year');
    const warningsBox = document.getElementById('warnings-box');
    const warningsList = document.getElementById('warnings-list');
    const previewThead = document.getElementById('preview-thead');
    const previewTbody = document.getElementById('preview-tbody');
    
    const sectionRequirement = document.getElementById('section-requirement');
    const reqModeRadios = document.querySelectorAll('input[name="req-mode"]');
    const customReqBox = document.getElementById('custom-req-box');
    const userRequirementInput = document.getElementById('user-requirement-input');
    const btnSuggest = document.getElementById('btn-suggest');
    const btnSuggestText = document.getElementById('btn-suggest-text');
    const spinnerSuggest = document.getElementById('spinner-suggest');
    
    const sectionSuggestions = document.getElementById('section-suggestions');
    const suggestionsGrid = document.getElementById('suggestions-grid');
    const btnReSuggest = document.getElementById('btn-re-suggest');
    const spinnerReSuggest = document.getElementById('spinner-re-suggest');
    const selectTool = document.getElementById('select-tool');
    const selectYear = document.getElementById('select-year');
    const groupYearSecondary = document.getElementById('group-year-secondary');
    const labelYearSecondary = document.getElementById('label-year-secondary');
    const selectYearSecondary = document.getElementById('select-year-secondary');
    const btnManualRun = document.getElementById('btn-manual-run');
    
    const sectionRunResult = document.getElementById('section-run-result');
    const step4DualYearBar = document.getElementById('step4-dual-year-bar');
    const dualYearBarTitle = document.getElementById('dual-year-bar-title');
    const step4LabelYear1 = document.getElementById('step4-label-year1');
    const step4LabelYear2 = document.getElementById('step4-label-year2');
    const step4Year1 = document.getElementById('step4-year1');
    const step4Year2 = document.getElementById('step4-year2');
    const btnStep4ReRun = document.getElementById('btn-step4-re-run');
    
    const dataNoticeBanner = document.getElementById('data-notice-banner');
    const noticeBannerBody = document.getElementById('notice-banner-body');
    const chartCanvasWrapper = document.getElementById('chart-canvas-wrapper');
    const metaToolName = document.getElementById('meta-tool-name');
    const metaRefPeriod = document.getElementById('meta-ref-period');
    const metaRowsUsed = document.getElementById('meta-rows-used');
    const metaRowsExcluded = document.getElementById('meta-rows-excluded');
    const metaExclusionReason = document.getElementById('meta-exclusion-reason');
    const resultCautionText = document.getElementById('result-caution-text');
    const btnExplain = document.getElementById('btn-explain');
    const spinnerExplain = document.getElementById('spinner-explain');
    
    const sectionExplanation = document.getElementById('section-explanation');
    const explanationModeBadge = document.getElementById('explanation-mode-badge');
    const explanationContent = document.getElementById('explanation-content');
    const btnDownloadReadme = document.getElementById('btn-download-readme');
    
    const TOOL_OPTIONS = [
        { value: "top_bottom_n", label: "📊 상위/하위 N개 국가 비교 (top_bottom_n)" },
        { value: "trend_line", label: "📈 연도별 시계열 변화 추이 (trend_line)" },
        { value: "compare_one_vs_all", label: "🎯 특정 대상 vs 전체 평균/중앙값 비교 (compare_one_vs_all)" },
        { value: "distribution", label: "📶 수치 구간별 히스토그램 분포 (distribution)" },
        { value: "change_rate", label: "🚀 두 시점 사이 변화량/증가율 (change_rate)" },
        { value: "group_summary", label: "🏷️ 그룹/카테고리별 수치 요약 (group_summary)" },
        { value: "correlation_scatter", label: "🌌 두 연도/변수 상관관계 산점도 (correlation_scatter)" },
        { value: "describe_numeric", label: "🔢 수치 데이터 기술 통계 요약 (describe_numeric)" },
        { value: "year_coverage", label: "📅 연도별 데이터 수집률/입력률 검사 (year_coverage)" },
        { value: "detect_aggregates", label: "🔍 대륙/소득그룹 집계 행 탐지 (detect_aggregates)" },
        { value: "reshape_wide_to_long", label: "🔄 Wide-to-Long 정돈된 데이터 Unpivot 변환 (reshape_wide_to_long)" },
        { value: "quality_report", label: "📋 결측치 및 데이터 품질 종합 진단 (quality_report)" }
    ];

    // Check Health Endpoint on Startup
    checkHealth();
    
    function checkHealth() {
        fetch('/health')
            .then(res => res.json())
            .then(data => {
                if (data.status === 'ok') {
                    healthBadge.className = 'status-pill status-ok';
                    healthText.textContent = `서버 연결 완료 (${data.model})`;
                } else {
                    healthBadge.className = 'status-pill status-error';
                    healthText.textContent = '서버 점검 필요';
                }
            })
            .catch(err => {
                console.error('[ERROR] Health check failed:', err);
                healthBadge.className = 'status-pill status-error';
                healthText.textContent = '서버 오프라인';
            });
    }

    // Radio Toggle for Custom Requirement Box
    reqModeRadios.forEach(radio => {
        radio.addEventListener('change', (e) => {
            if (e.target.value === 'custom') {
                customReqBox.classList.remove('hidden');
                btnSuggestText.textContent = "🤖 맞춤 요구사항 반영하여 AI 제안받기";
            } else {
                customReqBox.classList.add('hidden');
                btnSuggestText.textContent = "🤖 데이터 전체 자동 AI 제안받기";
            }
        });
    });

    // Step 1: File Drop / Select Events
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            handleFileSelection(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    function handleFileSelection(file) {
        if (file.name.toLowerCase().endsWith('.csv')) {
            selectedFile = file;
            selectedFileName.textContent = file.name;
            selectedFileSize.textContent = formatBytes(file.size);
            fileInfoBar.classList.remove('hidden');
            console.log(`[UPLOAD] 파일 선택 (${file.name}, ${formatBytes(file.size)})`);
        } else {
            showError('CSV 파일(.csv)만 업로드할 수 있습니다.');
        }
    }

    function formatBytes(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    // Step 2: Inspection Request
    btnInspect.addEventListener('click', () => {
        if (!selectedFile) {
            showError('파일을 선택해 주세요.');
            return;
        }

        console.log('[INSPECT] 진단 요청 시작');
        spinnerInspect.classList.remove('hidden');
        btnInspect.disabled = true;

        const formData = new FormData();
        formData.append('file', selectedFile);

        fetch('/inspect', {
            method: 'POST',
            body: formData
        })
        .then(res => {
            if (!res.ok) return res.json().then(err => { throw err; });
            return res.json();
        })
        .then(data => {
            spinnerInspect.classList.add('hidden');
            btnInspect.disabled = false;

            currentDiagnosis = data;
            console.log(`[INSPECT] 응답 수신 (행 수: ${data.row_count}, 열 수: ${data.col_count}, 경고 수: ${data.warnings ? data.warnings.length : 0})`);

            kpiEncoding.textContent = data.encoding;
            kpiSkippedLines.textContent = `${data.skipped_lines}줄 건너뜀`;
            kpiShape.textContent = `${data.row_count}행 × ${data.col_count}열`;
            kpiRecYear.textContent = data.recommended_reference_year ? `${data.recommended_reference_year}년` : 'N/A';

            if (data.warnings && data.warnings.length > 0) {
                warningsList.innerHTML = '';
                data.warnings.forEach(w => {
                    const li = document.createElement('li');
                    li.textContent = w;
                    warningsList.appendChild(li);
                });
                warningsBox.classList.remove('hidden');
            } else {
                warningsBox.classList.add('hidden');
            }

            renderPreviewTable(data.column_names, data.preview_rows);
            populateYearSelects(data.year_coverage, data.recommended_reference_year);
            updateToolSelectLabels([]);

            sectionDiagnosis.classList.remove('hidden');
            sectionRequirement.classList.remove('hidden');
            sectionDiagnosis.scrollIntoView({ behavior: 'smooth' });
        })
        .catch(err => {
            spinnerInspect.classList.add('hidden');
            btnInspect.disabled = false;
            const errMsg = err.error || '진단 중 오류가 발생했습니다.';
            console.error(`[ERROR] 진단 실패: ${errMsg}`);
            showError(errMsg);
        });
    });

    function populateYearSelects(yearCoverage, recYear) {
        selectYear.innerHTML = '';
        selectYearSecondary.innerHTML = '';
        step4Year1.innerHTML = '';
        step4Year2.innerHTML = '';

        const years = yearCoverage ? Object.keys(yearCoverage).reverse() : [];
        if (years.length === 0) {
            const noOpt = '<option value="">연도 정보 없음</option>';
            selectYear.innerHTML = noOpt;
            selectYearSecondary.innerHTML = noOpt;
            step4Year1.innerHTML = noOpt;
            step4Year2.innerHTML = noOpt;
            return;
        }

        const chronYears = [...years].reverse();

        years.forEach((y, idx) => {
            const ratio = yearCoverage[y] ? yearCoverage[y].ratio : 0;
            const text = `${y}년 (수집률: ${ratio}%)${y === recYear ? ' ⭐ 권장' : ''}`;
            
            selectYear.options.add(new Option(text, y, false, y === recYear));
            selectYearSecondary.options.add(new Option(text, y, false, idx === years.length - 1 || y === '1990'));
            
            step4Year1.options.add(new Option(text, y, false, y === '2010' || y === chronYears[0]));
            step4Year2.options.add(new Option(text, y, false, y === recYear || y === chronYears[chronYears.length - 1]));
        });
    }

    selectTool.addEventListener('change', (e) => {
        const val = e.target.value;
        if (val === 'correlation_scatter') {
            labelYearSecondary.textContent = '비교 연도(X축 연도):';
            groupYearSecondary.classList.remove('hidden');
        } else if (val === 'change_rate') {
            labelYearSecondary.textContent = '시작 연도(비교 시점):';
            groupYearSecondary.classList.remove('hidden');
        } else {
            groupYearSecondary.classList.add('hidden');
        }
    });

    function updateToolSelectLabels(suggestions) {
        const recMap = {};
        if (suggestions && suggestions.length > 0) {
            suggestions.forEach((sug, idx) => {
                recMap[sug.tool] = idx + 1;
            });
        }

        selectTool.innerHTML = '';
        TOOL_OPTIONS.forEach(opt => {
            const optionEl = document.createElement('option');
            optionEl.value = opt.value;
            const rank = recMap[opt.value];
            if (rank) {
                optionEl.textContent = `${opt.label}  🌟 [AI 추천 ${rank}순위]`;
            } else {
                optionEl.textContent = opt.label;
            }
            selectTool.appendChild(optionEl);
        });
        
        selectTool.dispatchEvent(new Event('change'));
    }

    function renderPreviewTable(cols, rows) {
        previewThead.innerHTML = '';
        previewTbody.innerHTML = '';

        if (!cols || cols.length === 0) return;

        const trHead = document.createElement('tr');
        cols.forEach(c => {
            const th = document.createElement('th');
            th.textContent = c;
            trHead.appendChild(th);
        });
        previewThead.appendChild(trHead);

        if (rows && rows.length > 0) {
            rows.forEach(r => {
                const trBody = document.createElement('tr');
                cols.forEach(c => {
                    const td = document.createElement('td');
                    const val = r[c];
                    td.textContent = (val !== null && val !== undefined) ? val : '';
                    trBody.appendChild(td);
                });
                previewTbody.appendChild(trBody);
            });
        }
    }

    // Step 2.5 & Step 3: Suggestion Request & Manual Select
    btnSuggest.addEventListener('click', () => {
        requestSuggestions(btnSuggest, spinnerSuggest);
    });

    btnReSuggest.addEventListener('click', () => {
        requestSuggestions(btnReSuggest, spinnerReSuggest);
    });

    btnManualRun.addEventListener('click', () => {
        const toolName = selectTool.value;
        const selectedYearVal = selectYear.value;
        const selectedSecondaryVal = selectYearSecondary.value;
        
        const reqModeRadio = document.querySelector('input[name="req-mode"]:checked');
        const isCustom = reqModeRadio && reqModeRadio.value === 'custom';
        const userReqText = isCustom ? userRequirementInput.value.trim() : '';
        
        const params = {
            reference_period: selectedYearVal,
            n: 10,
            exclude_aggregates: true,
            target_country: userReqText || 'Korea'
        };

        if (toolName === 'correlation_scatter') {
            params.col1 = selectedSecondaryVal;
            params.col2 = selectedYearVal;
        } else if (toolName === 'change_rate') {
            params.start_period = selectedSecondaryVal;
            params.end_period = selectedYearVal;
        }

        runTool(toolName, params);
    });

    btnStep4ReRun.addEventListener('click', () => {
        if (!currentToolName) return;
        const y1 = step4Year1.value;
        const y2 = step4Year2.value;

        const params = {
            n: 10,
            exclude_aggregates: true
        };

        if (currentToolName === 'correlation_scatter') {
            params.col1 = y1;
            params.col2 = y2;
            params.reference_period = y2;
        } else if (currentToolName === 'change_rate') {
            params.start_period = y1;
            params.end_period = y2;
            params.reference_period = y2;
        } else {
            params.reference_period = y2;
        }

        runTool(currentToolName, params);
    });

    function requestSuggestions(triggerBtn, spinner) {
        const reqModeRadio = document.querySelector('input[name="req-mode"]:checked');
        const isCustom = reqModeRadio && reqModeRadio.value === 'custom';
        const userReqText = isCustom ? userRequirementInput.value.trim() : '';

        console.log(`[SUGGEST] 제안 요청 시작 (모드: ${isCustom ? '맞춤입력' : '자동추천'}, 내용: "${userReqText}")`);
        
        if (spinner) spinner.classList.remove('hidden');
        if (triggerBtn) triggerBtn.disabled = true;

        fetch('/suggest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_requirement: userReqText })
        })
        .then(res => {
            if (!res.ok) return res.json().then(err => { throw err; });
            return res.json();
        })
        .then(data => {
            if (spinner) spinner.classList.add('hidden');
            if (triggerBtn) triggerBtn.disabled = false;

            const suggestions = data.suggestions || [];
            console.log(`[SUGGEST] 응답 수신 (제안 개수: ${suggestions.length}개)`);

            renderSuggestions(suggestions);
            updateToolSelectLabels(suggestions);

            sectionSuggestions.classList.remove('hidden');
            sectionSuggestions.scrollIntoView({ behavior: 'smooth' });
        })
        .catch(err => {
            if (spinner) spinner.classList.add('hidden');
            if (triggerBtn) triggerBtn.disabled = false;
            const errMsg = err.error || '제안 생성 중 오류가 발생했습니다.';
            console.error(`[ERROR] 제안 실패: ${errMsg}`);
            showError(errMsg);
        });
    }

    function renderSuggestions(suggestions) {
        suggestionsGrid.innerHTML = '';
        if (suggestions.length === 0) {
            suggestionsGrid.innerHTML = '<p class="text-muted">추천된 분석 도구가 없습니다.</p>';
            return;
        }

        suggestions.forEach((sug, idx) => {
            const card = document.createElement('div');
            card.className = 'suggestion-card';

            const refPeriod = sug.params ? sug.params.reference_period || sug.reference_period : sug.reference_period;

            card.innerHTML = `
                <div class="suggestion-header">
                    <span class="tool-badge">🌟 AI 추천 ${idx + 1}순위 도구</span>
                    <span class="period-tag">기준연도: ${refPeriod || '자동'}</span>
                </div>
                <div class="suggestion-body">
                    <p class="why-text"><strong>💡 추천 이유:</strong> ${sug.why}</p>
                    <p class="caution-text">⚠️ <strong>주의:</strong> ${sug.caution}</p>
                </div>
                <button class="btn btn-primary btn-run-card" data-tool="${sug.tool}" data-params='${JSON.stringify(sug.params || {})}'>
                    ▶ 이 도구로 계산 및 시각화하기
                </button>
            `;
            suggestionsGrid.appendChild(card);
        });

        document.querySelectorAll('.btn-run-card').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const tool = e.currentTarget.getAttribute('data-tool');
                const params = JSON.parse(e.currentTarget.getAttribute('data-params') || '{}');
                runTool(tool, params);
            });
        });
    }

    // Step 4: Run Tool & Render Chart
    function runTool(toolName, params) {
        currentToolName = toolName;
        const refPeriod = params.reference_period || '자동';
        console.log(`[RUN] 도구 실행 시작 (도구명: ${toolName}, 기준시점: ${refPeriod})`);

        dataNoticeBanner.classList.add('hidden');
        chartCanvasWrapper.classList.remove('hidden');

        // Toggle Step 4 Dual Year Control Bar
        if (toolName === 'correlation_scatter') {
            dualYearBarTitle.textContent = '🌌 두 연도 상관관계 (X축 vs Y축 연도 자유 변경)';
            step4LabelYear1.textContent = 'X축 연도:';
            step4LabelYear2.textContent = 'Y축 연도:';
            if (params.col1) step4Year1.value = params.col1;
            if (params.col2) step4Year2.value = params.col2;
            step4DualYearBar.classList.remove('hidden');
        } else if (toolName === 'change_rate') {
            dualYearBarTitle.textContent = '🚀 두 시점 변화량 (시작 vs 종료 연도 자유 변경)';
            step4LabelYear1.textContent = '시작 연도:';
            step4LabelYear2.textContent = '종료 연도:';
            if (params.start_period) step4Year1.value = params.start_period;
            if (params.end_period) step4Year2.value = params.end_period;
            step4DualYearBar.classList.remove('hidden');
        } else {
            step4DualYearBar.classList.add('hidden');
        }

        fetch('/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tool: toolName, params: params })
        })
        .then(res => {
            if (!res.ok) return res.json().then(err => { throw err; });
            return res.json();
        })
        .then(data => {
            console.log(`[RUN] 결과 수신 완료 (사용 행: ${data.rows_used}, 제외 행: ${data.rows_excluded})`);

            metaToolName.textContent = toolName;
            metaRefPeriod.textContent = data.reference_period || '전체';
            metaRowsUsed.textContent = `${data.rows_used}행 사용`;
            metaRowsExcluded.textContent = `${data.rows_excluded}행 제외`;
            metaExclusionReason.textContent = `제외 사유: ${data.exclusion_reason || '없음'}`;
            resultCautionText.textContent = data.caution || '분석 결과 해석 시 주의해 주세요.';

            renderChart(toolName, data.result);
            renderCandidatesTableIfNeeded(data.result);

            sectionRunResult.classList.remove('hidden');
            sectionRunResult.scrollIntoView({ behavior: 'smooth' });
        })
        .catch(err => {
            const errMsg = err.error || '선택 시점의 수치가 모두 비어있어 분석이 불가능합니다.';
            console.error(`[ERROR] 도구 실행 실패: ${errMsg}`);

            metaToolName.textContent = toolName;
            metaRefPeriod.textContent = refPeriod;
            metaRowsUsed.textContent = '0행 사용';
            metaRowsExcluded.textContent = '전체 행 제외';
            metaExclusionReason.textContent = `사유: 데이터 미수집 또는 결측`;
            resultCautionText.textContent = '데이터 충실도가 낮아 시각화 차트를 표시할 수 없습니다.';

            if (currentChartInstance) {
                currentChartInstance.destroy();
            }

            chartCanvasWrapper.classList.add('hidden');
            noticeBannerBody.innerHTML = `<strong>⚠️ 데이터 수집 상태 안내:</strong> ${errMsg}<br><br>💡 <em>선택하신 연도/시점의 수치가 모두 비어있는 경우입니다. Step 3의 다른 연도(예: ⭐ 권장연도)를 선택하거나 '🔄 AI 분석 제안 다시 요청하기' 버튼을 눌러주세요.</em>`;
            dataNoticeBanner.classList.remove('hidden');

            let existingWrapper = document.getElementById('aggregate-candidates-wrapper');
            if (existingWrapper) existingWrapper.remove();

            sectionRunResult.classList.remove('hidden');
            sectionRunResult.scrollIntoView({ behavior: 'smooth' });
        });
    }

    function renderCandidatesTableIfNeeded(result) {
        let existingWrapper = document.getElementById('aggregate-candidates-wrapper');
        if (existingWrapper) existingWrapper.remove();

        if (result && result.candidates && result.candidates.length > 0) {
            let candidatesHtml = `
                <div id="aggregate-candidates-wrapper" class="preview-table-wrapper" style="margin-top: 1.5rem;">
                    <div class="table-title-bar">
                        <h3>🔍 감지된 집계/그룹 행 목록 (${result.aggregate_count || result.candidates.length}개)</h3>
                        <span class="notice-tag" style="background: var(--warning-bg); color: var(--warning);">이중 계산 방지 필터링 대상</span>
                    </div>
                    <div class="table-scroll-container">
                        <table class="data-table">
                            <thead>
                                <tr>
                                    <th>행 번호</th>
                                    <th>감지된 집계 행 이름</th>
                                    <th>감지 키워드</th>
                                </tr>
                            </thead>
                            <tbody>
            `;
            result.candidates.forEach(c => {
                candidatesHtml += `
                    <tr>
                        <td><strong>#${c.row_index}</strong></td>
                        <td><span class="meta-val">${c.label}</span></td>
                        <td><span class="badge-warning">${c.keyword_matched}</span></td>
                    </tr>
                `;
            });
            candidatesHtml += `
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
            
            const cautionBox = document.querySelector('.caution-box');
            if (cautionBox) {
                cautionBox.insertAdjacentHTML('beforebegin', candidatesHtml);
            }
        } else if (result && result.preview && result.preview.length > 0) {
            const cols = result.columns || Object.keys(result.preview[0]);
            let previewHtml = `
                <div id="aggregate-candidates-wrapper" class="preview-table-wrapper" style="margin-top: 1.5rem;">
                    <div class="table-title-bar">
                        <h3>🔄 Unpivot 변환된 정돈된 데이터셋 (상위 ${result.preview.length}행 미리보기)</h3>
                        <span class="notice-tag">Shape: ${result.melted_shape ? result.melted_shape.join(' × ') : ''}</span>
                    </div>
                    <div class="table-scroll-container">
                        <table class="data-table">
                            <thead>
                                <tr>
                                    ${cols.map(c => `<th>${c}</th>`).join('')}
                                </tr>
                            </thead>
                            <tbody>
            `;
            result.preview.forEach(row => {
                previewHtml += `<tr>${cols.map(c => `<td>${row[c] !== null ? row[c] : ''}</td>`).join('')}</tr>`;
            });
            previewHtml += `
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
            const cautionBox = document.querySelector('.caution-box');
            if (cautionBox) {
                cautionBox.insertAdjacentHTML('beforebegin', previewHtml);
            }
        } else if (result && result.missing_stats) {
            const cols = Object.keys(result.missing_stats).filter(c => !c.startsWith('Unnamed:'));
            let qualityHtml = `
                <div id="aggregate-candidates-wrapper" class="preview-table-wrapper" style="margin-top: 1.5rem;">
                    <div class="table-title-bar">
                        <h3>📋 열별 데이터 결측률 및 데이터 품질 검사 리포트</h3>
                        <span class="notice-tag">전체 ${result.total_rows || '-'}행 × ${result.total_cols || '-'}열 진단</span>
                    </div>
                    <div class="table-scroll-container">
                        <table class="data-table">
                            <thead>
                                <tr>
                                    <th>열 이름 (Column)</th>
                                    <th>결측치 수 (Missing Count)</th>
                                    <th>결측 비율 (%)</th>
                                    <th>데이터 타입 (Dtype)</th>
                                </tr>
                            </thead>
                            <tbody>
            `;
            cols.forEach(c => {
                const stat = result.missing_stats[c];
                const dtype = result.dtypes ? result.dtypes[c] : 'unknown';
                const isHighMissing = stat.ratio > 30.0;
                qualityHtml += `
                    <tr>
                        <td><strong>${c}</strong></td>
                        <td>${stat.count}개</td>
                        <td><span class="${isHighMissing ? 'badge-warning' : 'badge-success'}">${stat.ratio}%</span></td>
                        <td><code>${dtype}</code></td>
                    </tr>
                `;
            });
            qualityHtml += `
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
            const cautionBox = document.querySelector('.caution-box');
            if (cautionBox) {
                cautionBox.insertAdjacentHTML('beforebegin', qualityHtml);
            }
        }
    }

    function renderChart(toolName, result) {
        const ctx = document.getElementById('chartCanvas').getContext('2d');
        if (currentChartInstance) {
            currentChartInstance.destroy();
        }

        let chartType = 'bar';
        let chartData = { labels: [], datasets: [] };

        if (!result) return;

        if (result.top_n && result.bottom_n) {
            chartType = 'bar';
            const labels = result.top_n.map(item => item.label);
            const values = result.top_n.map(item => item.value);
            const bgColors = result.top_n.map(item => item.is_target ? 'rgba(245, 158, 11, 0.9)' : 'rgba(99, 102, 241, 0.7)');
            const borderColors = result.top_n.map(item => item.is_target ? '#f59e0b' : '#6366f1');
            
            chartData = {
                labels: labels,
                datasets: [{
                    label: '수치 (%)',
                    data: values,
                    backgroundColor: bgColors,
                    borderColor: borderColors,
                    borderWidth: 1
                }]
            };
        } else if (result.aggregate_count !== undefined && result.clean_countries_count !== undefined) {
            chartType = 'doughnut';
            chartData = {
                labels: [`독립 국가 행 (${result.clean_countries_count}개)`, `집계/그룹 행 (${result.aggregate_count}개)`],
                datasets: [{
                    data: [result.clean_countries_count, result.aggregate_count],
                    backgroundColor: ['rgba(16, 185, 129, 0.8)', 'rgba(245, 158, 11, 0.85)'],
                    borderColor: ['#10b981', '#f59e0b'],
                    borderWidth: 2
                }]
            };
        } else if (result.year_counts) {
            chartType = 'bar';
            const years = Object.keys(result.year_counts);
            chartData = {
                labels: years,
                datasets: [{
                    label: 'Unpivot 변환 후 연도별 유효 데이터 수치 건수',
                    data: years.map(y => result.year_counts[y]),
                    backgroundColor: 'rgba(99, 102, 241, 0.7)',
                    borderColor: '#6366f1',
                    borderWidth: 1
                }]
            };
        } else if (result.year_coverage) {
            chartType = 'bar';
            const years = Object.keys(result.year_coverage);
            chartData = {
                labels: years,
                datasets: [{
                    label: '수집률 (%)',
                    data: years.map(y => result.year_coverage[y].ratio),
                    backgroundColor: 'rgba(6, 182, 212, 0.7)',
                    borderColor: '#06b6d4',
                    borderWidth: 1
                }]
            };
        } else if (result.missing_stats) {
            chartType = 'bar';
            const cols = Object.keys(result.missing_stats).filter(c => !c.startsWith('Unnamed:'));
            chartData = {
                labels: cols.slice(0, 20),
                datasets: [{
                    label: '결측 비율 (%)',
                    data: cols.slice(0, 20).map(c => result.missing_stats[c].ratio),
                    backgroundColor: 'rgba(239, 68, 68, 0.7)',
                    borderColor: '#ef4444',
                    borderWidth: 1
                }]
            };
        } else if (result.series && result.years) {
            chartType = 'line';
            const colors = ['#6366f1', '#8b5cf6', '#06b6d4', '#10b981', '#f59e0b'];
            chartData = {
                labels: result.years,
                datasets: result.series.map((s, idx) => ({
                    label: s.name,
                    data: s.data,
                    borderColor: colors[idx % colors.length],
                    backgroundColor: colors[idx % colors.length] + '22',
                    fill: false,
                    tension: 0.2
                }))
            };
        } else if (result.groups) {
            chartType = 'bar';
            chartData = {
                labels: result.groups.map(g => g.group),
                datasets: [{
                    label: `그룹별 ${result.agg_function || '수치'}`,
                    data: result.groups.map(g => g.value),
                    backgroundColor: 'rgba(139, 92, 246, 0.7)',
                    borderColor: '#8b5cf6',
                    borderWidth: 1
                }]
            };
        } else if (result.top_gainers) {
            chartType = 'bar';
            const bgColors = result.top_gainers.map(item => item.is_target ? 'rgba(245, 158, 11, 0.9)' : 'rgba(16, 185, 129, 0.7)');
            chartData = {
                labels: result.top_gainers.map(g => g.label),
                datasets: [{
                    label: '증가량 (%p)',
                    data: result.top_gainers.map(g => g.value),
                    backgroundColor: bgColors,
                    borderColor: '#10b981',
                    borderWidth: 1
                }]
            };
        } else if (result.histogram) {
            chartType = 'bar';
            chartData = {
                labels: result.histogram.map(h => h.bin),
                datasets: [{
                    label: '해당 구간 국가 수',
                    data: result.histogram.map(h => h.count),
                    backgroundColor: 'rgba(6, 182, 212, 0.7)',
                    borderColor: '#06b6d4',
                    borderWidth: 1
                }]
            };
        } else if (result.points) {
            chartType = 'scatter';
            chartData = {
                datasets: [{
                    label: `${result.col1_name} vs ${result.col2_name} (상관계수 r=${result.correlation_r})`,
                    data: result.points.map(p => ({ x: p.x, y: p.y })),
                    backgroundColor: 'rgba(245, 158, 11, 0.8)'
                }]
            };
        } else if (result.comparison) {
            chartType = 'bar';
            const colors = result.comparison.map(c => c.is_target ? '#6366f1' : '#64748b');
            chartData = {
                labels: result.comparison.map(c => c.label),
                datasets: [{
                    label: '수치 비교',
                    data: result.comparison.map(c => c.value),
                    backgroundColor: colors,
                    borderWidth: 1
                }]
            };
        } else {
            const keys = Object.keys(result).filter(k => typeof result[k] === 'number');
            chartData = {
                labels: keys,
                datasets: [{
                    label: '요약 수치',
                    data: keys.map(k => result[k]),
                    backgroundColor: 'rgba(99, 102, 241, 0.7)'
                }]
            };
        }

        currentChartInstance = new Chart(ctx, {
            type: chartType,
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#f8fafc', font: { family: 'Inter' } } }
                },
                scales: chartType !== 'pie' && chartType !== 'doughnut' ? {
                    x: { 
                        title: { display: true, text: result.col1_name ? `${result.col1_name}년` : '', color: '#94a3b8' },
                        ticks: { color: '#94a3b8' }, 
                        grid: { color: 'rgba(255, 255, 255, 0.05)' } 
                    },
                    y: { 
                        title: { display: true, text: result.col2_name ? `${result.col2_name}년` : '', color: '#94a3b8' },
                        ticks: { color: '#94a3b8' }, 
                        grid: { color: 'rgba(255, 255, 255, 0.05)' } 
                    }
                } : {}
            }
        });

        console.log(`[CHART] 차트 렌더 완료 (종류: ${chartType})`);
    }

    // Step 5: Explanation Request
    btnExplain.addEventListener('click', () => {
        const modeRadio = document.querySelector('input[name="explain-mode"]:checked');
        const mode = modeRadio ? modeRadio.value : 'B';

        console.log(`[EXPLAIN] 해석 요청 시작 (모드: ${mode})`);
        spinnerExplain.classList.remove('hidden');
        btnExplain.disabled = true;

        fetch('/explain', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode: mode })
        })
        .then(res => {
            if (!res.ok) return res.json().then(err => { throw err; });
            return res.json();
        })
        .then(data => {
            spinnerExplain.classList.add('hidden');
            btnExplain.disabled = false;

            console.log('[EXPLAIN] 응답 수신 완료');

            latestExplanationMarkdown = data.explanation || '';
            explanationModeBadge.textContent = mode === 'B' ? '정식 모드 B (Pandas 계산 수치 기반)' : '비교 모드 A (수치 없는 일반 서술)';
            explanationModeBadge.className = mode === 'B' ? 'mode-badge' : 'mode-badge mode-a';

            if (window.marked) {
                explanationContent.innerHTML = marked.parse(latestExplanationMarkdown);
            } else {
                explanationContent.innerText = latestExplanationMarkdown;
            }

            sectionExplanation.classList.remove('hidden');
            sectionExplanation.scrollIntoView({ behavior: 'smooth' });
        })
        .catch(err => {
            spinnerExplain.classList.add('hidden');
            btnExplain.disabled = false;
            const errMsg = err.error || '해석 리포트 생성 중 오류가 발생했습니다.';
            console.error(`[ERROR] 해석 실패: ${errMsg}`);
            showError(errMsg);
        });
    });

    // README.md Download Handler
    btnDownloadReadme.addEventListener('click', () => {
        if (!latestExplanationMarkdown) {
            showError('다운로드할 AI 분석 보고서가 존재하지 않습니다. 먼저 Step 5의 보고서를 생성해 주세요.');
            return;
        }

        const blob = new Blob([latestExplanationMarkdown], { type: 'text/markdown;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = 'README.md';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);

        console.log('[DOWNLOAD] README.md 보고서 다운로드 성공');
    });

    function showError(msg) {
        console.error(`[ERROR] 오류 발생: ${msg}`);
        alert(`⚠️ 오류: ${msg}`);
    }
});
