# Resume Helper

[English](README.md) | **繁體中文**

**維護一份基本履歷，讓你的 AI Agent 根據找到的職缺，進行有證據支持的客製化微調。**

Resume Helper 是一套可重複使用的 [Agent Skill](https://agentskills.io/specification)，適用於個人 AI Agent、Codex、Claude Code 及其他相容環境。協助 Agent 稽核履歷、比對職缺需求與實際經歷、判斷是否需要微調，並產生經驗證的職缺專用履歷，保留原始版本。

不需要額外架設伺服器、資料庫、MCP Server 或準備獨立 LLM API Key。既有 Agent 負責搜尋與推論；Resume Helper 提供履歷專用規則、模板及確定性 PDF 診斷。

> **版本提醒：** 本 README 描述 main 的開發版本。已發布的 v0.3.0 封裝早於 LaTeX 客製化流程；請使用最新版 main。實際安裝及執行能力仍取決於各 Agent 環境。

## 1. 搭配個人求職 Agent

如果你已經使用 AI Agent 搜尋或監控職缺，這就是主要使用情境。不需要每次手動複製 JD 到新對話。

讓 Agent 在私人工作區存取完整 Skill、基本履歷 PDF 及求職偏好；也可提供原始 LaTeX 專案、職涯 Profile 和 Evidence Ledger。個人 Agent 透過自己的工具取得職缺，再將每個相關職缺的實際 JD 及求職者資料交給 Resume Helper。

~~~mermaid
flowchart TD
    A[個人 Agent 找到適合職缺] --> B[Resume Helper: prepare-resume-for-job]
    C[基本履歷及已確認職涯資料] --> B
    B --> D{履歷處理決策}
    D -->|REUSE_EXISTING| E[保留原始 PDF]
    D -->|TAILOR_RECOMMENDED| F[經授權微調職缺專用副本]
    D -->|NEEDS_CANDIDATE_INPUT| G[詢問重要缺漏]
    F --> H[原始 LaTeX 或內建模板]
    H --> I[編譯與驗證]
    I --> J[交付來源 PDF 及變更紀錄]
    E --> K[交付原始 PDF 供審查]
    J --> L[使用者確認後才能投遞]
    K --> L
~~~

### 可以直接交給求職 Agent 的指令

~~~text
每當你找到符合我求職偏好的職缺，請使用 Resume Helper，
將實際 JD 與我的基本履歷進行比對。
如果原版已足夠適合，直接沿用，不必修改。
如果小幅且符合事實的調整能實質提升相關性，
可以準備一份職缺專用副本；優先使用我提供的 LaTeX，
否則使用內建模板。只使用已確認經歷，重要缺漏先詢問我。
檢查編譯環境，取得授權後安裝缺少的 TeX 依賴，
編譯並驗證，回報職缺連結、匹配結果、修改內容及履歷檔案。
不要覆寫我的基本履歷，也不要未經同意自動投遞。
~~~

若 Agent 支援排程，可將這段指令加入原有求職監控流程。**Resume Helper 本身不搜尋職缺、不執行排程、不管理個人長期記憶，也不自動投遞。** 搜尋、JD 取得、工作區及權限皆由 Host Agent 提供。

### 什麼是客製化微調？

只做具有實質價值的最小修改，例如強調相關經歷、調整職涯標題、Bullet 順序與文字表述、選擇有證據的技能。不能捏造資格、成果數字或工作範圍。原版已足夠時就沿用，不為每份 JD 強制重寫。每次均從已確認的基本履歷出發，而非在之前的客製化版本上累積修改。

| 決策 | 行為 |
| --- | --- |
| REUSE_EXISTING | 原始 PDF 不變 |
| TAILOR_RECOMMENDED | 說明有價值的修改，經授權後另存專用版本 |
| NEEDS_CANDIDATE_INPUT | 詢問會影響決策的重要證據或偏好 |

詳見 [Agent 整合契約](docs/AGENT_INTEGRATION.zh-TW.md) 及 [合成案例](examples/synthetic/README.md)。

## 2. 安裝

Marketplace 與手動 Skill 安裝擇一即可。這是社群自建 Marketplace，不代表官方目錄上架。

### Codex Marketplace

~~~bash
codex plugin marketplace add arthur422tp/resume_helper
codex plugin marketplace list
python -m pip install "PyMuPDF>=1.24,<2"
~~~

在支援的 ChatGPT 桌面客戶端開啟 Plugins Directory，選擇 Resume Helper Marketplace 並安裝 Resume Helper。於私人履歷工作區開啟新 Session 並選取 Skill。更新 Marketplace：

~~~bash
codex plugin marketplace upgrade resume-helper-marketplace
~~~

參考 [Codex Plugin 文件](https://developers.openai.com/plugins/build/plugins)。

### Claude Code Marketplace

~~~bash
claude plugin marketplace add arthur422tp/resume_helper
claude plugin install resume-helper@resume-helper-marketplace
python -m pip install "PyMuPDF>=1.24,<2"
~~~

在新 Session 使用 `/resume-helper:resume-audit` 或選取已安裝的 Skill。參考 [Claude Code Marketplace 文件](https://code.claude.com/docs/en/plugins/marketplaces)。

### 手動安裝（亦適用其他 Agent）

~~~bash
git clone https://github.com/arthur422tp/resume_helper.git
cd resume_helper
python -m pip install -r requirements.txt
~~~

透過 Host 支援的 Skill 安裝機制匯入**完整** `skills/resume-audit/` 目錄。不要只複製 SKILL.md，腳本、模板與 References 都是必要檔案。

~~~bash
# Codex（使用者層級）
mkdir -p "$HOME/.agents/skills"
cp -R skills/resume-audit "$HOME/.agents/skills/"

# Claude Code（另一種安裝方式）
mkdir -p "$HOME/.claude/skills"
cp -R skills/resume-audit "$HOME/.claude/skills/"
~~~

若僅在特定專案使用，請放入私人工作區的對應 Skill 目錄。其他個人 Agent 依其 Skill 匯入機制操作，確保完整目錄在執行環境可用。更新時拉取最新版並替換已安裝 Skill，必要時重新啟動或刷新 Host。雲端 Agent 不一定能存取本機檔案與已安裝工具。

### 執行環境

| 任務 | 依賴 |
| --- | --- |
| 腳本式 PDF 稽核 | Python 3.10+、PyMuPDF |
| 獨立 PDF 文字抽取 | Poppler（pdftotext），稽核選用，最終 PDF 預檢建議安裝 |
| 預設 LaTeX PDF 生成 | XeLaTeX、所需套件、Liberation Serif、Noto Sans CJK TC |
| 自訂來源生成 | 原始編譯器、套件、字型及資源 |

安裝 Plugin 不會自動安裝依賴。需要生成 PDF 時，Agent 必須檢查實際執行環境，依既有權限安裝缺少的依賴，或先請求授權，再驗證編譯結果。單純稽核或沿用 PDF 不需 TeX。

例如 Debian/Ubuntu 上具授權的管理者可安裝典型預設工具鏈：

~~~bash
sudo apt-get update
sudo apt-get install -y texlive-xetex texlive-latex-recommended texlive-lang-chinese fonts-liberation fonts-noto-cjk poppler-utils
~~~

僅安裝缺少的套件，實際套件依 OS 版本而異；macOS、Windows 請使用其支援的 TeX 發行版與字型設定方式。詳見 [TeX 環境設定](skills/resume-audit/references/tex-environment.md)。若安裝受限，仍應交付修改後的 .tex 並說明阻礙，不得改用 Markdown 或其他 Renderer 替代。

## 3. 不使用職缺監控，也可以單次呼叫

| 目的 | 提供 | 產出 |
| --- | --- | --- |
| 稽核履歷 | PDF | 問題與優先修改建議 |
| 單一職缺匹配 | PDF + JD | 需求與證據對應、沿用或微調建議 |
| 生成客製化履歷 | PDF + JD | 修改後來源，編譯與驗證成功時另附 PDF |
| 保留自訂版型 | PDF + JD + 原始來源專案 | 使用原始工具鏈的內容修改副本 |
| 版本比較 | 舊 PDF + 新 PDF | 解析與內容回歸檢查 |

**只稽核，不修改**

~~~text
使用 Resume Helper 稽核 resume.pdf，以 AI Engineer 為目標。
執行 PDF 診斷，只提出具有實質影響的修改建議。
不要修改或重新生成履歷。
~~~

**針對單一職缺微調**

~~~text
使用 Resume Helper 比對 resume.pdf 與 job-description.md。
若值得微調，準備一份獨立客製化履歷，
使用預設 LaTeX 模板，編譯並驗證。
回傳來源、成功生成的 PDF 及變更紀錄，不覆寫或投遞。
~~~

**使用自己的 LaTeX**

~~~text
我的原始 LaTeX 專案在 ./resume-source/，入口為 resume.tex。
請針對 job-description.md 微調履歷。
保留字型、Macro、Geometry 與原始編譯器，
只修改副本並驗證 PDF。
~~~

其他支援模式：`quick-review`、`full-audit`、`ats-check`、`regression-check`、`jd-match`、`market-review`、`targeted-revision`、`prepare-resume-for-job`。詳見 [SKILL.md](skills/resume-audit/SKILL.md)。Host 支援 Skill 探索時，可直接使用自然語言。

## 4. 履歷來源與版型

使用者不需要會 LaTeX。沒有自訂來源且已授權生成時，Skill 預設使用單一檔案 [default.tex](skills/resume-audit/assets/latex/default.tex)（A4、XeLaTeX、中英文混排字型）。Agent 複製模板、替換所有虛構內容，並檢查受保護的排版區域是否維持不變。

若提供自己的 LaTeX 專案，必須優先使用，保留 Preamble、Macro、字型、Geometry 及編譯器，並檢查 Source Diff。其他原始格式須由使用者明確選擇且原工具鏈可用。預設模板是新的版型，不是任意 PDF 的無損逆向重建；若希望保留原版型，請提供原始來源。

若無法編譯，Agent 交付修改後來源並標示 NOT RUN 或 FAIL；不得默默改用其他字型或 Renderer。Markdown 僅限明確要求的草稿預覽。

建議私人工作區（非強制目錄結構）：

~~~text
private-resume-workspace/
  candidate/
    master-resume.pdf
    source/resume.tex         # 選用；附完整專案資源
    candidate-profile.md     # 選用
    evidence-ledger.md       # 選用
  jobs/
    example-company-role/
      job-description.md
      resume.tex
      resume.pdf
      audit-report.md
~~~

選用空白範本：[Candidate Profile](templates/candidate-profile.template.md)、[Evidence Ledger](templates/evidence-ledger.template.md)。真實資料保留於私人工作區。

## 5. 品質驗證與交付

Agent 結合證據審查及本機確定性檢查：

| 檢查 | 範圍 |
| --- | --- |
| PDF 文字與解析保真度 | PyMuPDF 不同抽取順序、選用 Poppler、Unicode 與 Token 順序警告 |
| 關鍵字覆蓋 | 已確認可見詞組與 JD 目標詞分開；缺少 JD 關鍵字不代表解析失敗 |
| 超連結與內容回歸 | 離線 URI 檢查及與基本履歷比較 |
| Template Lock | 內建模板受保護區域的 bytes；自訂專案採 Source Diff 審查 |
| PDF Quality Gate | 預期文字、獨立抽取、URI 保留、字型與嵌入、頁數尺寸、幾何檢查 |
| 視覺與證據審查 | 由 Agent／人員檢查實際渲染頁面及內容是否有證據支持 |

交付應包含決策、支持證據及未知項目、實際來源與編譯結果、驗證狀態、變更紀錄及可用檔案。PASS／WARN／FAIL／NOT RUN 僅代表實際檢查的範圍；解析或 Geometry PASS 不代表視覺品質或 ATS 保證。尚未實作完整自動化版面等價比較。投遞前仍需使用者明確同意。

## 6. 直接執行腳本（選用）

從 Repository 根目錄執行：

~~~bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-term "AI Engineer" --target-term Kubernetes
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-link "Portfolio=https://example.com/profile"
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf --term Python
~~~

`--expected-term` 是確認可見的詞組；`--target-term` 是 JD 目標關鍵字。僅在需要時開啟 `--include-text` 或 `--include-links`，避免不必要的個資輸出。連結檢查不會測試網站可達性。

針對已填寫求職者資料的可信任預設模板副本，在隔離工作區執行：

~~~bash
python skills/resume-audit/scripts/check_template_lock.py skills/resume-audit/assets/latex/default.tex ./jobs/example/resume.tex
python skills/resume-audit/scripts/render_latex_resume.py ./jobs/example/resume.tex ./jobs/example/resume.pdf --engine xelatex --trusted-source
python skills/resume-audit/scripts/validate_generated_pdf.py ./jobs/example/resume.pdf --baseline ./master.pdf --expected-text ./jobs/example/intended-text.txt
python skills/resume-audit/scripts/visual_qa.py ./jobs/example/resume.pdf
~~~

預期文字檔須根據求職者內容獨立整理完整的可見文字，不得從生成 PDF 反向抽取。自訂來源以 Source Diff 取代內建模板鎖。TeX 是可執行輸入，`--trusted-source` 不是 Sandbox。詳見 [PDF 品質門檻](skills/resume-audit/references/pdf-quality-gate.md) 與 [版型保留](skills/resume-audit/references/layout-preservation.md)。品質門檻 Exit Code：0 為 PASS、1 為 WARN/FAIL、2 為執行失敗；一般稽核有警告時仍可能回傳 0。

## 7. 隱私、限制及開發

- 內建 Python 診斷不會上傳履歷；Host 可能在雲端處理資料，請確認其資料設定及權限。
- 不要將私人履歷、機密 JD、Evidence Ledger 或真實輸出提交至公開 Repository。
- 不提供商業 ATS 分數、錄取保證、任意 PDF 逆向重建或自動投遞。
- Skill 遵循程度取決於 Host；CI 通過不等於各客戶端安裝或端到端流程已驗證。

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python benchmarks/pdf.py
~~~

CI 使用 Python 3.10 與 3.12 及合成測試資料；完整測試需要 XeLaTeX 和 Poppler pdftotext。貢獻與分發請參考 [Publishing](docs/PUBLISHING.md)、[產品方向](docs/PRODUCT_DIRECTION.zh-TW.md)、[隱私](PRIVACY.md) 及 [Releases](https://github.com/arthur422tp/resume_helper/releases)。

Resume Helper 採 **AGPL-3.0-only** 授權。PyMuPDF 授權及改編自 MIT 的 LaTeX 模板詳見 [LICENSE](LICENSE) 與 [第三方授權聲明](THIRD_PARTY_NOTICES.md)。依賴與字型須另外安裝。
