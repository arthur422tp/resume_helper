# Resume Helper

[English](README.md) · **繁體中文**

看到一份想投的職缺，手上的履歷可以直接投嗎？Resume Helper 會引導你的 AI Agent 對照職缺要求和實際經歷，指出哪裡值得改。需要微調時，Agent 可以另外產生一份職缺專用的 PDF，保留原版履歷。

[安裝](#install) · [常駐助手掃職缺](#jobs) · [單一職缺](#try) · [PDF 常見問題](#pdf) · [開發工具](#tools)

<a id="jobs"></a>
## 我的用法｜讓常駐助手邊找職缺、邊準備履歷

我平常就讓 GPT Dot 持續掃描符合求職偏好的新職缺。接上 Resume Helper 後，我希望每次收到職缺通知，就能一起看到這份工作適不適合我、該用哪一版履歷，以及為什麼值得改。

如果你也在用 GPT Dot、Muse 這類個人常駐助手，直接把下面這段話加進**原本的求職監控任務**就好。助手負責追蹤職缺和發通知。請先確認它能讀取完整職缺、私人工作區裡的原版履歷和[完整的 Resume Helper 技能](#install)。要一併產生 PDF，執行環境還需要能使用 [PDF 工具](#pdf)。

**可直接貼給常駐助手的指令**

> 請繼續依照我原本設定的來源、頻率和求職偏好追蹤職缺。每次找到新的合適職缺，就讀取完整職缺說明，用 Resume Helper 的 `prepare-resume-for-job` 對照我的原版履歷。
>
> 如果原版就適合，直接告訴我可以沿用。如果微調會更好，你可以為這份職缺另存一份客製化履歷。每次都從原版開始，只使用我確認過的經歷。若讀不到完整職缺，或有關鍵經歷需要確認，請具體告訴我缺什麼。
>
> 請在同一則通知裡附上公司、職稱、職缺連結、適合我的理由和履歷建議。有微調的話，一併附上修改摘要、原始檔、產出的 PDF 和檢查結果。若有步驟無法完成，請說明原因。最後由我確認並自行投遞。

**收到的通知可能長這樣** · [虛構職缺範例](examples/synthetic/tailor-recommended/job-description.md)

> **Adventure Works ML · Inference Platform Engineer**｜建議微調
>
> 這個職缺重視正式環境的服務穩定性。建議把你負責 FastAPI 服務值班、管理延遲預算和上線前回歸測試的經驗移到第一點。這些都有履歷佐證。還有一點想確認，你當時也維運過模型推論端點嗎？還是主要負責文件搜尋 API？

[串接求職 Agent](docs/AGENT_INTEGRATION.zh-TW.md) · [三種判斷範例](examples/synthetic/README.md) · [個人經歷模板](templates/candidate-profile.template.md) · [經歷佐證表](templates/evidence-ledger.template.md)

<a id="try"></a>
## 先拿一份職缺試試

1. [安裝 Resume Helper](#install)，在私人工作區開啟新對話。
2. 附上**履歷 PDF**，貼上**職缺說明（JD）**。如果 Agent 能讀到完整職缺，也可以直接貼連結。
3. 複製下面這段話。手邊還沒有目標職缺的話，只附 PDF 也能先做一般履歷健檢。

> 請用 Resume Helper 評估我的履歷適不適合這個職缺。列出最重要的三項要求，逐項引用履歷中能佐證的經歷。告訴我可以直接投、值得微調，還是需要補充資料。先讓我看建議改寫的句子，等我確認再改檔案。

**實際會怎麼改？** 假設職缺重視正式環境的服務維運，而你把值班經驗寫在履歷後面。Agent 可以把這段經驗移到第一點，讓招募人員一眼看到你負責的範圍。

| | 工作經歷 |
| --- | --- |
| 原文 | 使用 FastAPI 開發並維運內部文件搜尋服務。 |
| 建議改寫 | 使用 FastAPI 開發並維運內部文件搜尋服務，負責值班支援，管理延遲預算，並在上線前執行回歸測試。 |

這份履歷能佐證 API 維運經驗。至於是否負責過模型推論服務，還需要本人確認。[查看範例履歷](examples/synthetic/candidate-resume-excerpt.md) 和 [職缺原文](examples/synthetic/tailor-recommended/job-description.md)。

| Agent 的判斷 | 接下來怎麼做 |
| --- | --- |
| `REUSE_EXISTING`｜沿用原版 | 履歷已涵蓋重要要求，可以直接使用原 PDF。 |
| `TAILOR_RECOMMENDED`｜建議微調 | 確認修改建議後，用下方指令產生副本。 |
| `NEEDS_CANDIDATE_INPUT`｜需要補充 | 先回答會影響判斷的問題，例如你在專案中實際負責哪些工作。 |

**確認後，直接請 Agent 產生 PDF**

> 請把我同意的修改套用到原版履歷的副本。如果我提供了 LaTeX 專案，請沿用原版型。如果只有 PDF，請先用內建模板和未修改的母版內容產生基準 PDF，等我確認新版型後再進行客製化。完成編譯和檢查後，交付修改後的原始檔、成功產出的 PDF、修改摘要和需要我確認的地方。由我自己投遞。

<a id="install"></a>
## 安裝

選一種方式即可。要使用 LaTeX 客製化履歷，請選用最新發行版。

請在 **Agent 實際執行工具的環境** 安裝 Python 3.10 以上版本及 PyMuPDF。使用雲端 Agent 時，請確認它能讀取你的檔案並執行 Python。

<details>
<summary>Codex Marketplace</summary>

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

</details>

<details>
<summary>Claude Code Marketplace</summary>

~~~bash
claude plugin marketplace add arthur422tp/resume_helper
claude plugin install resume-helper@resume-helper-marketplace
python -m pip install "PyMuPDF>=1.24,<2"
~~~

在新 Session 使用 `/resume-helper:resume-audit` 或選取已安裝的 Skill。參考 [Claude Code Marketplace 文件](https://code.claude.com/docs/en/plugins/marketplaces)。

</details>

<details>
<summary>手動安裝（亦適用其他 Agent）</summary>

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

</details>

<a id="pdf"></a>
## PDF 常見問題

**原本的粗體會保留嗎？** 附上 LaTeX 原始檔後，Agent 會沿用你原有的強調方式。微調時，同一句經歷投後端職缺可以突出 **FastAPI**，投測試職缺則可以突出**回歸測試**。如果想固定所有強調位置，直接說「請完全保留原本的粗體與斜體」。[查看 LaTeX 範例](skills/resume-audit/references/inline-emphasis.md)

**只有 PDF，能保留原版型嗎？** 健檢、職缺比對和沿用原版只需要 PDF。想保留原版型，請附上完整的 LaTeX 專案、字型和圖片，並告訴 Agent 主檔名稱及編譯器。只有 PDF 時，產生新版會使用[內建 A4 模板](skills/resume-audit/assets/latex/default.tex)，版面會改變。

**為什麼只拿到 .tex 檔？** 編譯器、套件或字型可能有缺漏。Agent 會在授權範圍內嘗試安裝並試編譯。若環境受限，請查看回報的原因，保留已修改的原始檔，等環境就緒後再編譯。單純健檢免裝 TeX。

**看到 PASS 就能投了嗎？** 請再看一次實際頁面、連結和經歷描述。PDF 檢查可以找出漏字、連結遺失和文字重疊等問題。商用招募系統（ATS）如何評分仍取決於各平台。若看到 `WARN`，請查看警告內容，`FAIL` 表示檢查失敗，`NOT RUN` 表示該項尚未執行。

**履歷放哪裡？** 請把個資和職缺資料放在公開專案以外的私人工作區。Python 腳本在執行環境內處理 PDF，雲端 Agent 的資料使用方式請參閱所用平台的設定。[隱私說明](PRIVACY.md)

<details>
<summary>PDF 工具與字型安裝</summary>

| 任務 | 依賴 |
| --- | --- |
| 腳本式 PDF 稽核 | Python 3.10+、PyMuPDF |
| 獨立 PDF 文字抽取 | Poppler（pdftotext），稽核選用，最終 PDF 預檢要取得 PASS 時必備 |
| 預設 LaTeX PDF 生成 | XeLaTeX、所需套件、Liberation Serif、Noto Sans CJK TC |
| 自訂來源生成 | 原始編譯器、套件、字型及資源 |

安裝 Plugin 不會自動安裝依賴。需要生成 PDF 時，Agent 必須檢查實際執行環境，依既有權限安裝缺少的依賴，或先請求授權，再驗證編譯結果。單純稽核或沿用 PDF 不需 TeX。

例如 Debian/Ubuntu 上具授權的管理者可安裝典型預設工具鏈：

~~~bash
sudo apt-get update
sudo apt-get install -y texlive-xetex texlive-latex-recommended texlive-lang-chinese fonts-liberation fonts-noto-cjk poppler-utils
~~~

僅安裝缺少的套件，實際套件依 OS 版本而異；macOS、Windows 請使用其支援的 TeX 發行版與字型設定方式。詳見 [TeX 環境設定](skills/resume-audit/references/tex-environment.md)。若安裝受限，仍應交付修改後的 .tex 並說明阻礙，不得改用 Markdown 或其他 Renderer 替代。

</details>

<a id="tools"></a>
## 開發工具

[完整使用模式](skills/resume-audit/SKILL.md) · [驗證規則](docs/invariants.md)

<details>
<summary>直接執行 PDF 檢查、編譯和測試</summary>

[跨版本事實複審](skills/resume-audit/references/fact-review.md)可在本機比對不同履歷版本的核准措辭，檢查日期、數值與單位，並列出需要複審的改寫。可選擇單獨執行或整合進建置流程。

已授權的履歷微調可參考[結構化編輯與建置指南](skills/resume-audit/references/structured-build.md)。使用已核准且填好資料的內建模板時，只要指定要修改的條目，程式就會產生完整預期文字與連結，並一次完成編譯和檢查。自訂 LaTeX 專案仍須另外準備預期文字。

從 Repository 根目錄執行：

~~~bash
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-term "AI Engineer" --target-term Kubernetes
python skills/resume-audit/scripts/audit_pdf.py check resume.pdf --expected-link-pair "example.com/profile" "https://example.com/profile"
python skills/resume-audit/scripts/audit_pdf.py diff old.pdf new.pdf --term Python
~~~

`--expected-term` 是確認可見的詞組；`--target-term` 是 JD 目標關鍵字。僅在需要時開啟 `--include-text` 或 `--include-links`，避免不必要的個資輸出。`--include-text` 提供原始擷取文字，並在比對出現警告時附上排序版或 Poppler 版本。要取得所有可用的擷取版本，請使用 `--include-all-text`。連結檢查可離線執行。

`--expected-link-pair` 的第一個參數是 PDF 頁面上實際顯示的文字，第二個是連結目標。`validate_generated_pdf.py` 會自動核對基準 PDF 中的顯示文字與連結目標，無須重複指定。

針對已填寫求職者資料的可信任預設模板副本，在隔離工作區執行：

~~~bash
python skills/resume-audit/scripts/check_template_lock.py skills/resume-audit/assets/latex/default.tex ./jobs/example/resume.tex
python skills/resume-audit/scripts/render_latex_resume.py ./jobs/example/resume.tex ./jobs/example/resume.pdf --engine xelatex --trusted-source
python skills/resume-audit/scripts/validate_generated_pdf.py ./jobs/example/resume.pdf --baseline ./jobs/example/baseline.pdf --expected-text ./jobs/example/intended-text.txt
python skills/resume-audit/scripts/audit_pdf.py check ./jobs/example/resume.pdf
~~~

即使自動檢查全部通過，仍請逐頁檢視產出的 PDF，對照基準版確認字型、間距和排版。

若 `pdf_geometry` 出現警告，請執行 `visual_qa.py` 檢查個別問題。請先用內建範本和母版的原始內容編譯基準 PDF，與母版比對內容及連結，取得新版型核准後再用它驗證客製化版本。預期文字檔須根據求職者內容獨立整理完整的可見文字，不得從生成 PDF 反向抽取。自備 LaTeX 可用 `check_template_lock.py` 比對兩份主 `.tex` 檔的前置區，仍需審閱整個專案的差異。若要另行檢查基準版未出現的數字，可加 `--check-baseline-numbers`，提示結果不影響品質門檻的判定。TeX 是可執行輸入，`--trusted-source` 不是 Sandbox。詳見 [PDF 品質門檻](skills/resume-audit/references/pdf-quality-gate.md) 與 [版型保留](skills/resume-audit/references/layout-preservation.md)。品質門檻 Exit Code：0 為 PASS、1 為 WARN/FAIL、2 為執行失敗；一般稽核有警告時仍可能回傳 0。

以下基準測試量測 Python 文字比對與 PDF 檢查耗時，模型改寫履歷及 LaTeX 編譯耗時另計。

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python benchmarks/pdf.py
~~~

CI 使用 Python 3.10 與 3.12 及合成測試資料。完整測試需要[模板編譯環境](skills/resume-audit/references/tex-environment.md)，包含 xeCJK、Liberation Serif、Noto Sans CJK TC 及 Poppler。貢獻與分發請參考 [Publishing](docs/PUBLISHING.md)、[產品方向](docs/PRODUCT_DIRECTION.zh-TW.md)、[隱私](PRIVACY.md) 及 [Releases](https://github.com/arthur422tp/resume_helper/releases)。

</details>

Resume Helper 採 **AGPL-3.0-only** 授權。PyMuPDF 授權及改編自 MIT 的 LaTeX 模板詳見 [LICENSE](LICENSE) 與 [第三方授權聲明](THIRD_PARTY_NOTICES.md)。依賴與字型須另外安裝。
