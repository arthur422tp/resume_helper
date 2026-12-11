# Expected decision — NEEDS_CANDIDATE_INPUT

Against `../candidate-resume-excerpt.md`, the available evidence is insufficient
to decide whether the candidate meets the GPU inference requirement.

| Requirement | Evidence status | Notes |
| --- | --- | --- |
| Python production services | SUPPORTED | FastAPI service ownership |
| Model-serving runtime | UNVERIFIED | The excerpt does not identify a specific inference runtime |
| GPU deployment or optimization | UNVERIFIED | No evidence of CUDA/ROCm deployment, profiling, or optimization |
| Latency and reliability | PARTIAL | Latency budgets and regression checks do not prove GPU optimization |

**resume_action:** NEEDS_CANDIDATE_INPUT

**Questions to ask:**
- Have you deployed or operated vLLM or another LLM inference runtime on GPU hardware?
- Did you configure CUDA/ROCm, tune batching or memory settings, or profile inference performance?
- Which parts did you personally implement, and what can be verified?

**Rationale:** Do not add CUDA, ROCm, vLLM, or GPU optimization claims based
only on the job description. Ask for candidate evidence first. If the candidate
confirms relevant experience, reassess whether tailoring is beneficial.

**Approval:** required before any application submission.
