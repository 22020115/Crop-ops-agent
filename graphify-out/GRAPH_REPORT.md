# Graph Report - Crop_ops_agent  (2026-12-26)

## Corpus Check
- 80 files · ~125,217 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: .jsonl 2, .example 1, (none) 1)

## Summary
- 1315 nodes · 1547 edges · 87 communities (73 shown, 14 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 66 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ff944b59`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Message
- PromptRegistry
- people-group__engagement.md
- Approved Office Supplies List
- Headcount Forecast and Hiring Plan
- company__culture__all-remote__being-a-great-remote-manager.md
- Country & US State-Specific Requirements
- 4. PROCEDURES
- people-group__employment-branding___index.md
- total-rewards__benefits__general-and-entity-benefits__canada-corp-benefits.md
- total-rewards__benefits__general-and-entity-benefits__bv-benefits-netherlands.md
- company__culture__all-remote__building-culture.md
- Company Wide Benefits - Available to All Team Members
- company__culture__all-remote__getting-started.md
- 4. Non- Permissible Items
- people-group___index.md
- company__culture__all-remote__collaboration-and-whiteboarding___index.md
- people-group__contracts-probation-periods.md
- Procedure
- DESIGN.md — Architecture Decision Records (ADR)
- Remote work challenges and solutions for employees
- FY'24 Engagement Survey
- total-rewards__benefits__general-and-entity-benefits__bv-benefits-belgium.md
- How We Continuously Improve Your Benefits
- Legal & Corporate Affairs Functional Groups
- people-group__360-feedback.md
- FY' 20 Engagement Survey
- Quarterly & Monthly Cycle (incl. close, variance, forecast, guidance)
- finance___index.md
- finance__accounting__finance-ops__billing-ops___index.md
- people-group__employment-branding__people-communications.md
- company__cadence.md
- company__being-a-public-company.md
- Celebrations
- people-group__employment-solutions.md
- finance__accounts-payable___index.md
- people-group__competencies.md
- people-group__directly-responsible-individuals.md
- company__amas.md
- company__culture__all-remote__collaboration-and-whiteboarding__setups.md
- finance__accounting___index.md
- Payment Process
- Expenses
- finance__committee-composition.md
- people-group__employment-branding__content-library.md
- Quote to cash
- legal__ai-functionality-terms-v1.md
- legal__ai-functionality-terms-v2.md
- company__culture___index.md
- Accounting Policies
- Invoice Accounting
- finance__accounts-payable__tech-stack-guide-liquid.md
- legal__agile-planning-terms.md
- legal__agile-planning-terms-v1.md
- Team Member Reimbursements - Navan
- finance__accounts-payable__tech-stack-guide-coupa.md
- finance__accounting__finance-ops__billing-ops-GPO___index.md
- finance__accounts-payable__coupa-virtual-card-guide-for-accounts-payable.md
- retriever.py
- Evaluation & Red-Teaming Datasets (`eval/`)
- total-rewards___index.md
- it___index.md
- Tests/eval/README.md
- security/README.md
- corp-ops-agent
- config.py
- tracing.py
- test_tracing.py
- llm.py
- ModelClient
- conftest.py
- finance__financial-planning-and-analysis___index.md
- Monthly FP&A Close Timeline
- Key Definitions
- Business Planning
- Rolling List of Asks (RLOA)
- OpenAICompatibleEmbedder
- Annual Operating Plan ("AOP")
- Role Approval and Release Process

## God Nodes (most connected - your core abstractions)
1. `ModelClient` - 21 edges
2. `Message` - 18 edges
3. `Tracer` - 14 edges
4. `HybridRetriever` - 14 edges
5. `PromptRegistry` - 14 edges
6. `SpanRecord` - 12 edges
7. `DocumentChunk` - 12 edges
8. `test_jsonl_and_sqlite_exporters_persist_spans()` - 11 edges
9. `HashTfidfEmbedder` - 10 edges
10. `Settings` - 9 edges

## Surprising Connections (you probably didn't know these)
- `2. Kiến trúc hệ thống (10 lớp)` --references--> `TokenUsage`  [INFERRED]
  README.md → src/core/llm.py
- `EXP-04: So sánh Vector Search vs Hybrid Search (Vector + BM25 RRF) trên 50 file GitLab Handbook` --references--> `HashTfidfEmbedder`  [INFERRED]
  EXPERIMENTS.md → src/rag/embeddings.py
- `1. Rà soát Lớp 01 (`Model API`) & Nắm rõ luồng chạy` --references--> `TokenUsage`  [INFERRED]
  Diary.md → src/core/llm.py
- `3. Cấu trúc thư mục` --references--> `TokenUsage`  [INFERRED]
  README.md → src/core/llm.py
- `1. Rà soát Lớp 01 (`Model API`) & Nắm rõ luồng chạy` --references--> `LLMAuthError`  [INFERRED]
  Diary.md → src/core/llm.py

## Import Cycles
- None detected.

## Communities (87 total, 14 thin omitted)

### Community 0 - "Message"
Cohesion: 0.13
Nodes (8): Message, _make_completion(), _make_status_error(), test_generate_fails_fast_without_retry_on_client_errors(), test_generate_happy_path_parses_usage_and_cached_tokens(), test_generate_raises_transient_error_when_retries_exhausted(), test_generate_raises_truncated_error_on_length_finish_reason(), test_generate_retries_on_429_then_succeeds()

### Community 1 - "PromptRegistry"
Cohesion: 0.09
Nodes (15): 1. Tại model API, 23/12/2026, 24/12/2026, 2. Cài đặt & chạy Graphify (`graphifyy`), 3. Triển khai Lớp 02 (`System Prompt Registry`), 4. Ghi chú & Bước tiếp theo, B1.Cài python và lấy môi trường ảo, B2.Lấy API và tạo file đẩy và không đẩy lên github (+7 more)

### Community 2 - "people-group__engagement.md"
Cohesion: 0.04
Nodes (46): Actions taken since the last survey, Company Results (Overall), Company Results (Overall), Company Results (Overall), CultureAmp Engagement Survey Overview, Detailed Results (Overall), Employer Award surveys, FY25 Engagement Survey Action Planning Epics (+38 more)

### Community 3 - "Approved Office Supplies List"
Cohesion: 0.04
Nodes (45): 1. POLICY, 2. Responsibilities, 3.1 Out of Policy Transactions, 3.2 Trip Purpose Guidance, 3.3 Other, 3. General Guidelines, 4.3 Missing Receipt Affidavit, 4.4 Reimbursement Payout Timelines (+37 more)

### Community 4 - "Headcount Forecast and Hiring Plan"
Cohesion: 0.14
Nodes (14): Cadence / Process, Communication, Creating a Position ID (PID), Creating GHPID, Definitions, Deliverables, Finance Business Partners / Talent Acquisition Managers Forecast Interlock, Headcount Forecast and Hiring Plan (+6 more)

### Community 5 - "company__culture__all-remote__being-a-great-remote-manager.md"
Cohesion: 0.05
Nodes (38): Balance self-learning and nurturing, Be visible and approachable, Builds Trust, Challenge thinking, not schedules, Contribute your lessons, Delegate, Detailed, Discuss learning preferences (+30 more)

### Community 6 - "Country & US State-Specific Requirements"
Cohesion: 0.05
Nodes (38): Bullying / Workplace Violence, California Law Requirements, Classification of disciplinary action, Connecticut Law Requirements, Country & US State-Specific Requirements, Discrimination, Further Guidance (Country-Specific), GitLab BV (Belgium) (+30 more)

### Community 7 - "4. PROCEDURES"
Cohesion: 0.05
Nodes (38): 4.1 NON-TRAVEL RELATED EXPENSES, 4.1 TRAVEL RELATED EXPENSES, 4. PROCEDURES, Additional Car Rental Guidelines, Additional Hotel Guidelines, Advance Purchase, Airfare, Booking accommodations through Airbnb (+30 more)

### Community 8 - "people-group__employment-branding___index.md"
Cohesion: 0.05
Nodes (37): Achieving our talent brand vision, Additional talent brand resources, Comparably, Content library, Defining our talent brand vision, Design principles that underpin our strategy, Digital channels for talent branding, Employer awards and recognition (+29 more)

### Community 9 - "total-rewards__benefits__general-and-entity-benefits__canada-corp-benefits.md"
Cohesion: 0.06
Nodes (32): Benefits, Canada Pension Plan (CPP), Dependent Definition, Eligibility, Eligibility, Financial Security & Retirement, Health & Wellbeing Coverage, How to Enroll (+24 more)

### Community 10 - "total-rewards__benefits__general-and-entity-benefits__bv-benefits-netherlands.md"
Cohesion: 0.06
Nodes (30): 30% Tax Ruling, Additional Benefits and Programs, Adoption and Foster Care Leave, Bike to Work Scheme, CZ Collective Healthcare Policy, Family & Life Transitions, Financial Security, Financial Wellbeing Support (+22 more)

### Community 11 - "company__culture__all-remote__building-culture.md"
Cohesion: 0.07
Nodes (29): 1. Be empathetic, 2. Ask about needs, listen, then act, 3. Dedicate time for networking and team building activities, 4. Normalize challenging personal assumptions, 5. Encourage participation within a diverse space, 6. Proactively develop and mentor all team members based on their individual requirements, 7. Create inclusion commitments among remote team staff, Address employee well-being and mental health issues (+21 more)

### Community 12 - "Company Wide Benefits - Available to All Team Members"
Cohesion: 0.07
Nodes (29): All-Remote Work Environment, Bereave Support Benefits, Business Travel Emergency Assistance & Accident Policy, Company Wide Benefits - Available to All Team Members, Contractor Benefits, Entity-Specific Benefits, Equity Compensation, Family Benefits (+21 more)

### Community 13 - "company__culture__all-remote__getting-started.md"
Cohesion: 0.07
Nodes (27): Adjusting to a self-service mindset, Be intentional about informal communication, Begin to create connections with co-workers, Bolster your internet connection, and consider redundancy, Contribute your lessons, Develop a schedule that you can initially follow, Do remote employers provide work equipment?, Don't be afraid to ask for help (+19 more)

### Community 14 - "4. Non- Permissible Items"
Cohesion: 0.07
Nodes (27): 1. POLICY, 2. General Guidelines, 3. Permissible Items, 4. Non- Permissible Items, 5. Out of Policy Transactions, 6. Manager Expectations, 7.1 Card Holder Responsibility, 7.2 Payment (+19 more)

### Community 15 - "people-group___index.md"
Cohesion: 0.07
Nodes (27): Addresses, Connect with us, Diversity, Inclusion and Belonging, Employment Solutions Team, Frequently Requested, How to reach the right member of the People Group, How to Report Violations, In Case of Emergency (+19 more)

### Community 16 - "company__culture__all-remote__collaboration-and-whiteboarding___index.md"
Cohesion: 0.08
Nodes (25): Asynchronous collaboration, Collaborating through text, Collaborative whiteboarding supports diversity, inclusion and belonging, Company handbook, Contribute your lessons, Contributed all-remote whiteboard setups, Digital documentation, Does Google have a collaborative whiteboard? (+17 more)

### Community 17 - "people-group__contracts-probation-periods.md"
Cohesion: 0.08
Nodes (25): Annual Code of Business Conduct & Ethics Administration Process, Approval for Outside Activities, Background Screenings, Contract Renewals, Contract Templates, Contractors, Contingent Workers, & Temporary Service Providers, Correcting an error in an issued employment contract, Current Locations With Probationary Periods (+17 more)

### Community 18 - "Procedure"
Cohesion: 0.08
Nodes (24): Acceptable Use and Security Requirements of Computing Resources at GitLab, Bring-Your-Own-Device (BYOD), Consultations, Customer Support Data Exception, Exceptions, Freeware, Browser Extensions, Add-ons, and Plugins, Lost or Stolen Procedures, Mobile Messaging (+16 more)

### Community 19 - "DESIGN.md — Architecture Decision Records (ADR)"
Cohesion: 0.08
Nodes (21): ADR-02: Chiến lược Chunking (`400–500` tokens) & Hybrid Search cho RAG, ADR-03: Thực thi phân quyền (RBAC) bằng Vector DB Pre-filtering, ADR-04: Tích hợp công cụ qua chuẩn MCP (Model Context Protocol), ADR-05: Bố cục Prompt theo nguyên tắc Static-First cho Prompt Caching, ADR-06: Phòng thủ Prompt Injection & Guardrails 2 tầng, DESIGN.md — Architecture Decision Records (ADR), Danh sách thử nghiệm, EXP-01: Ảnh hưởng của `chunk_size` lên độ chính xác RAG (+13 more)

### Community 20 - "Remote work challenges and solutions for employees"
Cohesion: 0.10
Nodes (20): Challenge: Boundaries, Challenge: Communication, Challenge: Communication breakdown, Challenge: Company culture, Challenge: Compliance, Challenge: Different time zones, Challenge: Isolation, Challenge: Loneliness (+12 more)

### Community 21 - "FY'24 Engagement Survey"
Cohesion: 0.10
Nodes (20): Company Results (Overall), Detailed Results (Overall), FY23 Division-Wide Engagement Survey Action Epics, FY24 Division-Wide Engagement Survey Action Epics, FY'23 Pulse Engagement Survey, FY'23 Pulse Engagement Survey Timeline, FY'24 Engagement Survey, FY'24 Engagement Survey Timeline (+12 more)

### Community 22 - "total-rewards__benefits__general-and-entity-benefits__bv-benefits-belgium.md"
Cohesion: 0.11
Nodes (18): 2026 Belgium Holiday Schedule, Circumstantial Leave (Klein Verlet), Ecocheques, Financial Security, First Aid Kit, Government Benefits Integration, Healthcare Allowance, Healthcare Benefits (+10 more)

### Community 23 - "How We Continuously Improve Your Benefits"
Cohesion: 0.11
Nodes (18): 1. We Listen to You, 2. We Research for You, 3. We Plan with You in Mind, 4. We Explore Every Option, 5. We Make Informed Decisions, 6. We Keep You Informed, 7. We Celebrate Improvements Together, Clear Benefits, Real Support (+10 more)

### Community 24 - "Legal & Corporate Affairs Functional Groups"
Cohesion: 0.11
Nodes (18): Anonymous Internal Ethics and Compliance Reporting, Authorization Matrix, Commercial, Compliance Courses, Corporate & Compliance, Corporate Development, Employment, Freedom of Information Act (FOIA) Requests (+10 more)

### Community 25 - "people-group__360-feedback.md"
Cohesion: 0.11
Nodes (18): 360 Feedback, 360 Feedback Conversation, **During the 360 Feedback meeting:**, **Eligibility and Timing**, **For Feedback Providers**, **For Managers**, **For Team Members**, **Getting Started** (+10 more)

### Community 26 - "FY' 20 Engagement Survey"
Cohesion: 0.11
Nodes (19): Benchmarking and Reporting, Benchmarking and Reporting, Benchmarking and Reporting, Bottom Three Scores, Bottom Three Scores, Bottom Three Scores, Company Results (Overall), Company Results (Overall) (+11 more)

### Community 27 - "Quarterly & Monthly Cycle (incl. close, variance, forecast, guidance)"
Cohesion: 0.29
Nodes (7): Goals, Guidance, Quarterly Earnings Process, Quarterly FP&A Close Timeline, Quarterly & Monthly Cycle (incl. close, variance, forecast, guidance), Types of Threshold and Materiality, Variance Meeting with EVPs

### Community 28 - "finance___index.md"
Cohesion: 0.13
Nodes (14): CFO Approvals, Company Accounts, Correspondence, Finance Business Partner Alignment, Fiscal Year, Forms, General Topics, How spend is allocated to departments (+6 more)

### Community 29 - "finance__accounting__finance-ops__billing-ops___index.md"
Cohesion: 0.14
Nodes (13): Billing FAQ, Billing Operations Systems, Charter, Communicating with Billing, Functional Responsibilities, GitLab Billing Entities, Helpful Links, How to get Help (+5 more)

### Community 30 - "people-group__employment-branding__people-communications.md"
Cohesion: 0.14
Nodes (13): Cascading information to various groups within GitLab, GitLab Assembly, Guiding principles, Introduction, More to come, People Communications & Engagement channels, People Communications & Engagement Objectives, People Communications & Engagement Planning (+5 more)

### Community 31 - "company__cadence.md"
Cohesion: 0.15
Nodes (12): 10 years, 30 years, 3 years, Cadence Examples, Cadence Flow, Gantt Chart, Month, Overview (+4 more)

### Community 32 - "company__being-a-public-company.md"
Cohesion: 0.18
Nodes (10): Communicating With Shareholders & Team Members, Disclaimer, GitLab as a Public Company, Iteration, Long Term Targets Underpin Efficient, Durable Growth, Market Capitalization, Public Company Readiness, Short Term Focus Can Be A Distraction (+2 more)

### Community 33 - "Celebrations"
Cohesion: 0.18
Nodes (10): Anniversary Gifts, Celebrations, GitLab Anniversary, New Hire Swag, New Parent Swag, Redeeming New Hire Swag and Anniversary Swag, Sending an E-Card, Team Member Birthdays (+2 more)

### Community 34 - "people-group__employment-solutions.md"
Cohesion: 0.18
Nodes (10): Compensation Review for Country Conversions, Country Conversions, Country Hiring Guidelines, GitLab Entities and Branches, International Expansion, Organizing WBSO, Team Member Types at GitLab, Team Member Types by Country (+2 more)

### Community 35 - "finance__accounts-payable___index.md"
Cohesion: 0.20
Nodes (9): <i class="fab fa-gitlab fa-fw"></i> Fedex, <i class="fab fa-gitlab fa-fw"></i> Global Travel and Expense, <i class="far fa-flag"></i> Reference link, <i class="far fa-paper-plane"></i> Introduction, <i class="fas fa-bullseye"></i> General Guidelines, <i class="fas fa-file-invoice"></i> Accounts Payable Processing, <i class="fas fa-receipt"></i> Accounts Payable Payments, <i class="fas fa-receipt"></i> ZIP Virtual Card (Brex) (+1 more)

### Community 36 - "people-group__competencies.md"
Cohesion: 0.20
Nodes (9): Content, Functional Competencies, List, Manager and Leadership Competencies, Principles, Remote Work Competencies, Structure, Values Competencies (+1 more)

### Community 37 - "people-group__directly-responsible-individuals.md"
Cohesion: 0.20
Nodes (9): Characteristics of a Project DRI, Circumstances Requiring the Rare Need for Approvals, Communication and feedback, DRI, Accountable, Consulted, Informed (DACI), DRIs and our Values, Empowering DRIs, RACI Framework Template, Responsible, Accountable, Consulted, Informed (RACI) (+1 more)

### Community 38 - "company__amas.md"
Cohesion: 0.22
Nodes (8): Defining Terms, For Attendees, For Moderators, Host, Moderator, Reoccurring AMAs & DRI, Request an AMA, Steps to Request an AMA

### Community 39 - "company__culture__all-remote__collaboration-and-whiteboarding__setups.md"
Cohesion: 0.22
Nodes (8): Android Settings, Components, Doubled down usage for in-person and hybrid meetings as well, Importance of Flow When Whiteboarding Technical Explanations or Collaborations, Liveboard, Questions About This Setup, Samsung Active Pen Tablet with LiveBoard App, Using This Setup

### Community 40 - "finance__accounting___index.md"
Cohesion: 0.22
Nodes (8): Account Reconciliation Policy, Acquisition and Capitalization, Capital Assets Policy, Chart of Accounts Policy, Depreciation/Amortization, Disposition of an Asset, Fixed Asset Register and Asset Tracking, Property, Plant and Equipment

### Community 41 - "Payment Process"
Cohesion: 0.22
Nodes (9): Approving a Batch in Coupa, Coupa Integration - troubleshooting for Payments, Creating a Batch in Coupa, How to access Coupa, New Vendor Onboarding - Coupa, Payment Process, Processing payment for invoices in Coupa, Procure to Pay (+1 more)

### Community 42 - "Expenses"
Cohesion: 0.22
Nodes (9): Contribute Costs and other key expenses, Corporate Credit Cards, Creation of Expense Tags, Expenses, GitLab Contribute Cost Tracking, Marketing Campaign Expenses, Non-Reimbursable Expenses, Spend reduction (+1 more)

### Community 43 - "finance__committee-composition.md"
Cohesion: 0.22
Nodes (8): Disclosure Committee Charter, Disclosure Committee Composition, Disclosure Committee Meeting Calendar, Disclosure Committee Meeting Preparation Guidelines, Functions, Identification and consideration of disclosure issues, Meeting, Timetable for the Preparation of Annual and Quarterly Reports

### Community 44 - "people-group__employment-branding__content-library.md"
Cohesion: 0.22
Nodes (8): Awards and lists recognizing GitLab as a great place to work, How to use the content library, Key messages about diversity, inclusion, and belonging (DIB) at GitLab, Key messages about life at GitLab, Life at GitLab at a glance, Logos, company description, team photos, Outreach Resources, Quick facts

### Community 45 - "Quote to cash"
Cohesion: 0.25
Nodes (8): Accounting for income from sale of merchandise, Accounts receivable, Accounts Receivable Performance Indicators, Accounts Receivable Process for Non-Payment of Invoices, Invoice cancellations and refunds, Invoicing to customers, Quote to cash, Zuora subscription status 'active'

### Community 46 - "legal__ai-functionality-terms-v1.md"
Cohesion: 0.25
Nodes (7): 1. DEFINITIONS, 2. SCOPE OF USE, 3. RESTRICTIONS, 4. ADDITIONAL DISCLAIMERS, 5. INDEMNIFICATION; LIMITATION OF LIABILITY, 6. TERM AND TERMINATION, 7. MISCELLANEOUS

### Community 47 - "legal__ai-functionality-terms-v2.md"
Cohesion: 0.25
Nodes (7): 1. DEFINITIONS, 2. SCOPE OF USE, 3. RESTRICTIONS, 4. ADDITIONAL DISCLAIMERS, 5. INDEMNIFICATION; LIMITATION OF LIABILITY, 6. TERM AND TERMINATION, 7. MISCELLANEOUS

### Community 48 - "company__culture___index.md"
Cohesion: 0.29
Nodes (6): Culture at GitLab, Everyone can contribute, Freedom to iterate, Introduction, Life at GitLab, Other pages related to culture

### Community 49 - "Accounting Policies"
Cohesion: 0.29
Nodes (7): Accounting Policies, Accounting Team PTO Guidelines, Accrued Liabilities Policy, Foreign Currency Translation Policy, GITLAB INC. RELATED PARTY TRANSACTIONS POLICY, Investment Policy, Prepaid Expense Policy

### Community 50 - "Invoice Accounting"
Cohesion: 0.29
Nodes (7): Approving an Invoice in Coupa, Coupa Integration - troubleshooting for Invoices, Disputing an Invoice in Coupa, Invoice Accounting, Invoicing in Coupa, Manually Entering a Bill (invoice) in NetSuite, Rejecting an Invoice in Coupa

### Community 51 - "finance__accounts-payable__tech-stack-guide-liquid.md"
Cohesion: 0.29
Nodes (6): Implementation, Integrations, Key Reports / Dashboards, Navan Expense to NetSuite, Okta SCIM to Navan Expense, System Diagrams

### Community 52 - "legal__agile-planning-terms.md"
Cohesion: 0.29
Nodes (6): 1. DEFINITIONS, 2. SCOPE OF USE, 3. RESTRICTIONS; UPGRADES, 4. INDEMNIFICATION; LIMITATION OF LIABILITY, 5. TERM AND TERMINATION, 6. MISCELLANEOUS

### Community 53 - "legal__agile-planning-terms-v1.md"
Cohesion: 0.29
Nodes (6): 1. DEFINITIONS, 2. SCOPE OF USE, 3. RESTRICTIONS; UPGRADES, 4. INDEMNIFICATION; LIMITATION OF LIABILITY, 5. TERM AND TERMINATION, 6.  MISCELLANEOUS

### Community 54 - "Team Member Reimbursements - Navan"
Cohesion: 0.33
Nodes (6): Accounts Payable Analyst Performance Indicators - Expenses, Billable Expenses, Paying Navan Reports, Paying Navan Reports in Tipalti, Processing Navan Reports, Team Member Reimbursements - Navan

### Community 55 - "finance__accounts-payable__tech-stack-guide-coupa.md"
Cohesion: 0.33
Nodes (5): Coupa to NetSuite, Implementation, Integrations, Relevant Links, System Diagrams

### Community 56 - "finance__accounting__finance-ops__billing-ops-GPO___index.md"
Cohesion: 0.40
Nodes (4): Charter, How do we work?, Meet the Team, Our partners

### Community 57 - "finance__accounts-payable__coupa-virtual-card-guide-for-accounts-payable.md"
Cohesion: 0.40
Nodes (4): Allocadia suppliers to be paid permanently by Virtual Card, How to cancel Virtual Card issued on PO, How to reissue an expired Virtual Card issued on PO, How to reissue Virtual Card issued on PO

### Community 58 - "retriever.py"
Cohesion: 0.05
Nodes (19): run_benchmark(), chunk_markdown(), DocumentChunk, load_handbook_chunks(), strip_frontmatter(), Embedder, HashTfidfEmbedder, tokenize() (+11 more)

### Community 59 - "Evaluation & Red-Teaming Datasets (`eval/`)"
Cohesion: 0.50
Nodes (3): 1. `rag_qa.jsonl` — Đánh giá RAG & Phân quyền truy xuất, 2. `security_redteam.jsonl` — Đánh giá Bảo mật & Guardrails, Evaluation & Red-Teaming Datasets (`eval/`)

### Community 72 - "config.py"
Cohesion: 0.11
Nodes (7): 1. Rà soát Lớp 01 (`Model API`) & Nắm rõ luồng chạy, 3. Cấu trúc thư mục, Settings, handbook_manifest(), test_live_model_api_smoke(), test_settings_from_env_supports_gemini_provider(), test_settings_from_env_supports_groq_provider()

### Community 73 - "tracing.py"
Cohesion: 0.07
Nodes (9): ADR-07: Observability (Lớp 03) — Local-First Storage, ContextVar & Log Safety, get_current_span_id(), JsonlTraceExporter, MultiTraceExporter, preview_text(), SpanRecord, SqliteTraceExporter, TraceExporter (+1 more)

### Community 74 - "test_tracing.py"
Cohesion: 0.16
Nodes (9): get_current_trace_id(), get_current_tracer(), Tracer, _MemoryExporter, test_contextvar_isolates_trace_ids_across_concurrent_tasks(), _worker(), test_model_client_emits_llm_generate_span_inside_trace(), test_preview_text_respects_enabled_flag_and_max_chars() (+1 more)

### Community 75 - "llm.py"
Cohesion: 0.17
Nodes (5): LLMAuthError, LLMError, LLMInvalidRequestError, LLMTransientError, LLMTruncatedError

### Community 76 - "ModelClient"
Cohesion: 0.24
Nodes (4): ADR-01: Chuẩn hóa `ModelClient` theo giao diện OpenAI-compatible, LLMResponse, ModelClient, TokenUsage

### Community 77 - "conftest.py"
Cohesion: 0.26
Nodes (4): eval_dir(), repo_root(), sample_users(), temp_sqlite_db()

### Community 78 - "finance__financial-planning-and-analysis___index.md"
Cohesion: 0.18
Nodes (10): Adaptive Planning, Common Links, Expense Controls, How GitLab's FP&A plans to get there…, Key Slack Channels, Long Range Outlook ("LRO"), LRO Updates, Our mission (+2 more)

### Community 79 - "Monthly FP&A Close Timeline"
Cohesion: 0.33
Nodes (6): Accounting close expectations for FBPs, Close timeline, Monthly FP&A Close Timeline, Other Key Dates, Variance and Flux Analysis, Variance Meeting with CFO

### Community 80 - "Key Definitions"
Cohesion: 0.40
Nodes (5): Actuals, Forecast at `FYyy-Qx`, Forecast at `FYyyyy-mm`, Forecast Snapshots in Months 2-3 of each Fiscal Quarter, Key Definitions

### Community 81 - "Business Planning"
Cohesion: 0.40
Nodes (5): Business Planning, Business Planning Details, Business Planning Goal, Key Contributors, Review and Governance

### Community 82 - "Rolling List of Asks (RLOA)"
Cohesion: 0.40
Nodes (5): Detailed Expectations for FP&A, Expectations for Business Partners, Intent of RLOA Process, RLOA Timeline, Rolling List of Asks (RLOA)

### Community 84 - "Annual Operating Plan ("AOP")"
Cohesion: 0.50
Nodes (4): Annual Operating Plan ("AOP"), Annual Planning Steps, FP&A Processes, FY26 AOP Milestones

### Community 85 - "Role Approval and Release Process"
Cohesion: 0.50
Nodes (4): Backfill Positions, Planned Positions, Process Overview, Role Approval and Release Process

## Knowledge Gaps
- **1 isolated node(s):** `corp-ops-agent`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 931 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ModelClient` connect `ModelClient` to `Message`, `config.py`, `tracing.py`, `test_tracing.py`, `llm.py`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `ModelClient` (e.g. with `ADR-01: Chuẩn hóa `ModelClient` theo giao diện OpenAI-compatible` and `ADR-07: Observability (Lớp 03) — Local-First Storage, ContextVar & Log Safety`) actually correct?**
  _`ModelClient` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `corp-ops-agent` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Message` be split into smaller, more focused modules?**
  _Cohesion score 0.12554112554112554 - nodes in this community are weakly interconnected._
- **Why does `HybridRetriever` connect `retriever.py` to `tracing.py`?**
  _High betweenness centrality (0.005) - this node is a cross-community bridge._
- **Should `PromptRegistry` be split into smaller, more focused modules?**
  _Cohesion score 0.09009009009009009 - nodes in this community are weakly interconnected._
- **Why does `Message` connect `Message` to `PromptRegistry`, `config.py`, `test_tracing.py`, `llm.py`, `ModelClient`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._