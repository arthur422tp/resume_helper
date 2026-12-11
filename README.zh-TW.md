# Resume Helper

[English](README.md) | **繁體中文**

**以證據稽核履歷，而不是追求不透明的 ATS 分數。**

Resume Helper 是一套可重複使用的 [Agent Skill](https://agentskills.io/specification)，適用於 Codex、Claude Code 及其他相容的 Agent。結合確定性 PDF 診斷（Deterministic PDF Diagnostics）與 Agent 輔助的履歷審查、職缺需求匹配及版本比較。

不需要額外架設應用程式伺服器、資料庫、框架或準備獨立的 LLM API Key。Agent 負責語意理解與推論，內建 Python 腳本則提供可重現的診斷結果。

## 快速開始：選擇你要做的事

依下方任一方式安裝 Skill，將完整 Skill 目錄與履歷提供給 Agent，並使用私人工作目錄。不要把個人資料上傳至本公開 Repository。

| 使用目的 | 需要提供 | 產出 |
| --- | --- | --- |
| 稽核履歷 | PDF | 問題與修改建議，不需 TeX |
| 職缺匹配 | PDF + JD | 沿用或客製化建議 |
| 生成客製化履歷 | PDF + JD | 修改後的 .tex，編譯與驗證成功時另附 PDF |
| 保留自訂版型 | PDF + JD + 原始 LaTeX 專案及資源 | 使用原字型、版型及編譯器的修改副本 |

**1. 只稽核，不修改**

~~~text
使用 Resume Helper 稽核 resume.pdf，以 AI Engineer 為目標。
執行 PDF 診斷，只提出有實質影響的修改建議。
不要修改或重新生成履歷。
~~~

**2. 使用預設模板生成客製化履歷**

~~~text
使用 Resume Helper 比對 resume.pdf 與 job-description.md。
若值得客製化，使用內建 LaTeX 模板修改內容並保留樣式。
檢查 TeX 編譯器、套件和字型，取得授權後安裝缺少的依賴，
再編譯 PDF 並驗證。交付 .tex、PDF 和驗證報告。
保留原始履歷，不要自動投遞。
~~~

**3. 使用自己的 LaTeX 版型**

~~~text
使用 Resume Helper 針對 job-description.md 客製化 resume.pdf。
我的 LaTeX 專案在 ./resume-source/，入口為 resume.tex。
保留原始字型、Macro、Geometry 及編譯器，
僅修改職缺專用副本，編譯驗證後交付來源與 PDF。
~~~

只有 PDF 也能使用，正式生成預設採用 [default.tex](skills/resume-audit/assets/latex/default.tex)，不要求使用者會寫 LaTeX。如果希望保留另一套原始設計，請提供該版型來源。Agent 必須檢查 TeX 環境並先嘗試安裝已授權的缺漏依賴；若安裝受限，仍須交付修改後的 .tex，不得改用其他 Renderer 假裝完成。詳見 [TeX 環境設定](skills/resume-audit/references/tex-environment.md)。

## 核心功能

| 功能 | 方法 |
| --- | --- |
| ATS 相容性 | 以不同順序抽取 PDF 文字，並可選擇使用 Poppler 交叉驗證 |
| 解析保真度（Parser Fidelity） | 檢查可見詞組、異常 Unicode 字元及 Token 順序／內容差異 |
| 關鍵字覆蓋 | 獨立於解析狀態，回報目標詞組的 PRESENT、MIXED 或 ABSENT 狀態 |
| 超連結檢查 | 離線檢查 PDF 連結標註及預期 URL 目標 |
| 履歷回歸檢查 | 比較兩份 PDF 履歷，識別具有實質意義的變化 |
| 證據審查 | 區分充分支持的經歷、部分證據及未知資訊 |
| JD 匹配 | 將個別職缺需求對應至求職者的經歷與證據 |
| 針對性修訂 | 僅在有充分理由時提出符合事實的修改建議 |
| 履歷生成 | 預設或自訂 LaTeX、Template Lock／來源差異、PDF 品質門檻與視覺審查 |

**本工具不會：** 模擬商業 ATS 的實際排名演算法、預測錄取機率、捏造成就，或只是為了提高分數而改寫一份已經足夠好的履歷。

## 透過 Marketplace 安裝 Plugin（推薦給 Marketplace 使用者）

Resume Helper 提供以 GitHub 為來源的 Codex 與 Claude Code 自建 Marketplace。這並不等同於官方 Plugin Directory 上架。Repository 已公開，但官方目錄審核與社群 Marketplace 分發是不同的流程。

請選擇 **Marketplace 安裝**或**手動 Skill 安裝**其中一種，避免重複載入 Skill。

### Codex Marketplace

在終端機執行：

```bash
codex plugin marketplace add arthur422tp/resume_helper
codex plugin marketplace list
python -m pip install "PyMuPDF>=1.24,<2"
```

開啟或重新啟動 ChatGPT 桌面應用程式，進入 Plugins Directory，選擇 **Resume Helper Marketplace**，安裝 **Resume Helper**。

在存放私人履歷的工作目錄中開啟新的 Codex Session，透過 Skill 選擇器選取已安裝的 Skill，或直接輸入：

```text
使用 Resume Helper 稽核 ./resume.pdf。
實際執行內建的 PDF 診斷腳本，只回報具有實質影響的問題。
```

若需更新 Marketplace，執行 `codex plugin marketplace upgrade resume-helper-marketplace`，並重新整理已安裝的 Plugin。

若要在本機開發，可先 Clone Repository，再從 Repository 根目錄執行 `codex plugin marketplace add .`。

參考：[OpenAI Plugin 封裝文件](https://developers.openai.com/plugins/build/plugins)。

### Claude Code Marketplace

在終端機執行：

```bash
claude plugin marketplace add arthur422tp/resume_helper
claude plugin install resume-helper@resume-helper-marketplace
python -m pip install "PyMuPDF>=1.24,<2"
```

在私人履歷工作目錄中啟動新的 Claude Code Session：

```text
/resume-helper:resume-audit 比對 ./resume.pdf 與 ./job-description.txt。
列出有證據支持的需求，以及仍待確認的差距。
```

使用 `claude plugin list` 查看已安裝的 Plugin，並透過 Claude Code 的 Plugin 管理功能進行更新。

若要在本機開發，可先 Clone Repository，再從根目錄執行 `claude plugin marketplace add .`。

參考：[Claude Code Marketplace 文件](https://code.claude.com/docs/en/plugin-marketplaces)。

Marketplace 安裝不會自動安裝 Python 依賴。請將依賴安裝至 Agent 可以使用的 Python 環境，並僅授權必要的本機檔案存取與腳本執行權限。如果無法執行腳本，Skill 必須將相關檢查標記為 NOT RUN。

## 手動安裝／快速開始

環境需求：Git、Python 3.10 以上，以及已安裝的 Codex 或 Claude Code（若僅執行 Python 腳本則不需要 Agent）。

Clone Repository 並安裝 PDF 解析依賴：

```bash
git clone https://github.com/arthur422tp/resume_helper.git
cd resume_helper
python -m pip install -r requirements.txt
```

可以使用虛擬環境，但應確認 Agent 使用的是已安裝 PyMuPDF 的 Python Interpreter。

Poppler（`pdftotext`）為選用依賴，可提供獨立的 PDF 文字抽取結果：

```bash
# macOS (Homebrew)
brew install poppler

# Debian / Ubuntu
sudo apt-get install poppler-utils
```

### 方案 A：Codex

從 Clone 下來的 Repository 根目錄，將完整 Skill 資料夾複製至使用者層級的 Skills 目錄：

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/resume-audit "$HOME/.agents/skills/"
```

若僅想在特定專案使用，則複製至**履歷工作目錄**中的 `.agents/skills/`。

不要只複製 SKILL.md，因為 Python 腳本、參考文件及報告範本皆屬於 Skill 的一部分。

在存放私人履歷的工作目錄啟動 Codex，使用 `$resume-audit` 明確呼叫 Skill，或透過 `/skills` 選取：

```text
$resume-audit 以 AI Engineer 為目標，完整稽核 ./resume.pdf。
執行 PDF 診斷，區分解析警告與內容缺漏。
不要修改原始履歷，告訴我目前的版本是否已經足夠。
```

也可以直接使用自然語言，例如「使用 resume-audit Skill 幫我檢查履歷」。Codex 可自動識別已安裝且符合需求的 Skill；若未識別，請重新啟動 Session 並確認安裝路徑。

官方文件：[Codex / ChatGPT Skills](https://developers.openai.com/codex/skills)。

### 方案 B：Claude Code

從 Clone 下來的 Repository 根目錄執行：

```bash
mkdir -p "$HOME/.claude/skills"
cp -R skills/resume-audit "$HOME/.claude/skills/"
```

若僅想在特定專案使用，則複製至履歷工作目錄中的 `.claude/skills/`。

在私人履歷工作目錄啟動 Claude Code，並呼叫 Skill：

```text
/resume-audit 比對 ./resume.pdf 與 ./job-description.txt。
列出各項職缺需求、支持證據及仍待確認的差距。
不得捏造技能或成果，僅提出具有實質價值的建議。
```

Claude Code 也可以根據自然語言需求自動選擇 Skill。請依照客戶端的權限提示，授權必要的檔案讀取及本機腳本執行。

官方文件：[Claude Code Skills](https://code.claude.com/docs/en/skills)。

### 安裝注意事項

上述 Shell 指令適用於 macOS、Linux 與 WSL。Windows 使用者可透過檔案總管或 PowerShell，將完整 Skill 資料夾複製至對應的使用者或專案目錄。

若無法找到已安裝的 Skill，請重新啟動 Agent。更新時可先 Pull Repository，再以新版 Skill 資料夾取代舊版；個人客製設定應另外保留。

手動安裝的是獨立 Skill，而非 Marketplace Plugin。若使用雲端 Agent，Skill、輸入檔案、Python 依賴及腳本執行權限皆須存在於該執行環境。若腳本不可用，可要求人工／語意審查，並將未能執行的檢查明確標記為 NOT RUN。

## 如何與 Agent 互動

提供履歷檔案、目標職位或 JD（Job Description，職缺描述），以及希望得到的結果即可。使用者不必逐一指定內部工作流程。

| 審查模式 | 指令範例 |
| --- | --- |
| `quick-review` | 快速檢查 resume.pdf，只指出實質問題。 |
| `full-audit` | 以 AI Engineer 為目標完整稽核 resume.pdf，包含解析、證據與可讀性。 |
| `ats-check` | 檢查 resume.pdf 的文字層、單字黏連及錯誤超連結。 |
| `regression-check` | 比較 old.pdf 與 new.pdf，找出遺失的重要證據或新增但缺乏支持的敘述。 |
| `jd-match` | 比對 resume.pdf 與 job-description.txt，區分必要與加分條件。 |
| `market-review` | 依據這些附有日期的職缺分析履歷，區分關鍵字缺漏與能力差距。 |
| `targeted-revision` | 針對這份 JD 提出符合事實的履歷版本，保留原始檔案不變。 |
| `prepare-resume-for-job` | 針對此職缺決定 REUSE_EXISTING、TAILOR_RECOMMENDED 或 NEEDS_CANDIDATE_INPUT，並保留 master 履歷。 |

獨立 Skill 可透過 Codex 的 `$resume-audit` 或 Claude Code 的 `/resume-audit` 呼叫；Marketplace 安裝則可在 Codex 選取已安裝的 Skill，或在 Claude Code 使用 `/resume-helper:resume-audit`。

完整中文指令範例：

```text
請完整稽核 ./resume.pdf，以 AI／LLM Engineer 為目標。
實際執行 PDF 文字層檢查，區分 ATS 解析異常與技術關鍵字缺漏。
根據履歷證據評估技術描述；如果沒有實質問題，就維持現有版本。
```

### Agent 會提供什麼？

以證據為基礎的報告，說明審查範圍、實際執行的工具、發現的問題、支持證據及依優先程度排列的建議。

各審查面向會依情況標記 PASS、WARN、FAIL 或 NOT RUN；純資訊性診斷（INFO）不一定會提高整體警告等級。

範例（示意資料，並非真實求職者）：

| 審查面向 | 發現 | 建議 |
| --- | --- | --- |
| 解析保真度 | PDF 可見的 AI Engineer 被抽取成 AIEngineer | 檢查並修正 PDF 文字層 |
| 目標關鍵字 | 缺少 Kubernetes | 確認實際經驗，不要盲目添加 |
| 超連結 | 預期的個人頁面網址與嵌入 URI 不一致 | 確認正確連結 |
| JD 匹配 | 所提供的文件未包含支持該項需求的證據 | 標記 UNVERIFIED，而非斷言求職者不具備此能力 |

參考：[稽核報告範本](skills/resume-audit/assets/audit-report-template.md)、[審查標準](skills/resume-audit/references/review-rubric.md)。

## 不使用 Agent，直接執行確定性腳本

在 Clone 下來的 Repository 根目錄執行：

```bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf \
  --expected-term "AI Engineer" \
  --target-term Kubernetes
```

- `--expected-term`：已確認在 PDF 頁面上可見的詞組；找不到時產生待確認的解析警告。
- `--target-term`：目標職位或 JD 的關鍵字；缺少時僅表示內容覆蓋狀態，不等於解析失敗。
- `--term`：為維持向下相容性而保留的 `check --expected-term` 別名。
- `--include-text`：在需要審查時將抽取的文字加入 JSON 輸出。

比對超連結與已知的預期目標：

```bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf \
  --expected-link 'LinkedIn=https://example.com/profile' \
  --include-links
```

此功能檢查連結的基本格式及字串是否一致，不會檢測網站可達性。範例 URL 為占位符，請換成已確認的個人頁面網址。預設不輸出實際連結標籤及目標。

比較兩份履歷：

```bash
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf \
  --term Python --term RAG
```

正式履歷生成預設使用 `skills/resume-audit/assets/latex/default.tex`，使用者自備 LaTeX 優先；其他原始格式需由使用者明確選擇並使用原工具鏈。若缺少 XeLaTeX、套件或字型，先依 [TeX 環境設定](skills/resume-audit/references/tex-environment.md) 嘗試安裝已授權的依賴；若仍受限，交付修改後的 `.tex`，標記 PDF 產生 NOT RUN，禁止用 Markdown、HTML 或 PyMuPDF 重新排版代替。詳見[編輯規則](skills/resume-audit/references/authoring-and-pdf.md)。

### 手動編譯 LaTeX 履歷（選用）

先複製預設模板，在可編輯區域填入已確認的履歷內容並移除所有虛構範例。於已安裝 TeX 工具鏈的隔離環境中，從 Repository 根目錄執行：

~~~bash
python skills/resume-audit/scripts/check_template_lock.py skills/resume-audit/assets/latex/default.tex ./jobs/example/resume.tex
python skills/resume-audit/scripts/render_latex_resume.py ./jobs/example/resume.tex ./jobs/example/resume.pdf --engine xelatex --trusted-source
python skills/resume-audit/scripts/validate_generated_pdf.py ./jobs/example/resume.pdf --baseline ./master.pdf --expected-text ./jobs/example/intended-text.txt
~~~

intended-text.txt 必須是獨立根據履歷內容整理的完整預期可見文字，不得直接取自生成的 PDF。詳見 [PDF 品質門檻](skills/resume-audit/references/pdf-quality-gate.md)。自訂來源不需套用內建 Template Lock，改用來源差異審查及原始編譯器。仍須實際視覺檢查與使用者確認。

舊版 Markdown 預覽工具（僅限明確要求的草稿，非正式履歷）：

```bash
python skills/resume-audit/scripts/render_markdown_resume.py ./jobs/example/resume.md ./jobs/example/resume.pdf
python skills/resume-audit/scripts/visual_qa.py ./jobs/example/resume.pdf
```

腳本輸出 JSON。Exit Code 0 表示執行完成，即使其中含有 WARN；Exit Code 2 表示執行失敗。請閱讀 JSON 中的狀態以解讀結果。

Diff 指令輸出抽取文字的逐行差異與指定詞組的變化，並不直接給出語意層級的回歸判定。僅文字抽取成功並不代表版面視覺檢查通過。

## 系統運作方式

```mermaid
flowchart LR
    A[履歷 PDF] --> B[本機 PDF 診斷]
    A --> C[Agent 證據審查]
    D[選用 JD 或舊版履歷] --> C
    B --> E[結構化發現]
    C --> E
    E --> F[依優先程度排列的稽核報告]
    F --> G{存在實質問題？}
    G -->|是| H[針對性修改建議]
    G -->|否| I[保留現有版本]
```

```text
resume_helper/
├── README.md
├── README.zh-TW.md
├── plugin.json
├── .codex-plugin/plugin.json
├── .agents/plugins/marketplace.json
├── .claude-plugin/
├── assets/
├── docs/
│   ├── PUBLISHING.md
│   ├── PRODUCT_DIRECTION.md
│   ├── PRODUCT_DIRECTION.zh-TW.md
│   ├── AGENT_INTEGRATION.md
│   ├── AGENT_INTEGRATION.zh-TW.md
│   └── CANDIDATE_DATA_MODEL.md
├── templates/
│   ├── candidate-profile.template.md
│   └── evidence-ledger.template.md
├── examples/synthetic/
├── skills/resume-audit/
│   ├── SKILL.md
│   ├── scripts/audit_pdf.py
│   ├── references/
│   └── assets/audit-report-template.md
└── tests/test_audit_pdf.py
```

Skill 按需載入相關參考文件。Python 腳本負責確定性的文字抽取與診斷；Agent 解讀結果、評估證據並提出修改建議。這不是商業 ATS 模擬器。

## 產品方向：PDF-first、Agent-native 工作流程

Resume Helper 的設計方向是由使用者既有的個人 Agent 直接呼叫。PDF 是預設履歷輸入及最終交付格式；可編輯來源則是選用的編輯材料。個人 Agent 負責搜尋職缺與協調投遞，Resume Helper 負責證據導向的職缺匹配、判斷沿用或客製化，以及履歷驗證。

目前開發版本已實作 LaTeX 編輯流程、編譯工具、Template Lock 與 PDF 品質預檢；實際視覺檢查仍由 Agent 或人員完成。已發布的 v0.3.0 封裝早於這些變更，請於合併後使用最新版 main。

- [產品方向與 PDF-first 原則](docs/PRODUCT_DIRECTION.zh-TW.md)
- [Agent 整合契約](docs/AGENT_INTEGRATION.zh-TW.md)
- [求職者資料模型與私人工作區範本](docs/CANDIDATE_DATA_MODEL.md)

## 隱私與限制

- 內建 Python 腳本在其執行環境中運作，不會發送網路請求。但 Agent 輔助審查可能將履歷內容傳送至模型服務供應商，或在雲端環境執行。請確認服務商的資料設定，並將敏感檔案保留在私人工作目錄。
- 不要將真實履歷、個人資料、機密 JD 或稽核報告提交至本 Repository；回報問題時請使用合成資料。
- 文字及超連結的詳細輸出可能包含可識別個人的資訊，僅在需要時啟用。版本比較輸出包含履歷文字。
- 腳本稽核格式為 PDF，正式生成預設使用 LaTeX。若 Agent 具備適當工具，可另外審查 DOCX 或純文字；純影像文件可能需要額外 OCR。
- Token 重排及精確詞組檢查屬於啟發式方法。中日韓文字（CJK）、標點、同義詞、換行與排版都可能產生誤報，應先檢視實際渲染的頁面再判定缺陷。
- 缺乏 JD 對應證據不代表缺乏能力。本工具不提供通用 ATS 分數、相容性保證或錄取機率。

## 開發與測試

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

測試使用合成 PDF，涵蓋文字抽取、詞組匹配、Token 重排、超連結檢查及版本差異。GitHub Actions 已配置 Python 3.10 與 3.12 測試環境。

目前 Plugin 與 Skill 版本為 **0.3.0**。歡迎透過可重現、匿名化或合成的案例貢獻程式碼與回報問題。求職者個人知識應與通用 Skill 分開管理。

封裝及官方送審說明請參考 [Publishing](docs/PUBLISHING.md)，隱私資訊請參考 [Privacy](PRIVACY.md)。

## 版本發布

請至 [GitHub Releases](https://github.com/arthur422tp/resume_helper/releases) 取得各版本原始碼及已發布的 OpenAI 提交用 ZIP。ZIP 僅包含選定的 Plugin Manifest、資產、Skill、依賴聲明、文件及授權檔案。

## 授權

Resume Helper 採用 **AGPL-3.0-only** 授權。請參考 [LICENSE](LICENSE) 及 [第三方依賴授權聲明](THIRD_PARTY_NOTICES.md)。

PyMuPDF 採 AGPL v3 或獨立商業授權，相關依賴須另外安裝，並未直接打包進 Plugin ZIP。再散布程式或提供修改後的網路服務前，請確認適用的授權義務。
