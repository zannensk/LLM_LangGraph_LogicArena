# LogicArena: Multi-Agent Debate & Logical Fallacy Tutor

## 🎯 Overview

LogicArena is a LangGraph-based multi-agent system that simulates debates to teach users how to spot and correct logical fallacies. Multiple specialized agents debate user topics over several rounds, automatically detect issues, and provide teaching feedback.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        LogicArena                           │
└─────────────────────────────────────────────────────────────┘

User input (topic + level)
    │
    ▼
┌──────────────────┐
│ Topic Orchestrator│ ← standardize topic, set debate config
└────────┬─────────┘
         │
         ▼
    ┌─────────┐
    │ Debate Loop │
    └────┬────┘
         │
    ┌────┴────────────────────────────────────┐
    │                                          │
    ▼                                          ▼
┌─────────────┐                        ┌─────────────┐
│ Debater Pro │                        │ Debater Con │
│   (Pro)     │                        │   (Con)     │
└──────┬──────┘                        └──────┬──────┘
       │                                        │
       └────────────┬───────────────────────────┘
                    ▼
            ┌──────────────┐
            │ Logic Judge  │ ← detect fallacies, score
            └──────┬───────┘
                   │
                   ▼
            ┌──────────────┐
            │    Tutor     │ ← teach and quiz
            └──────┬───────┘
                   │
         ┌─────────┴─────────┐
         │                    │
    (continue)            (end)
         │                    │
         └────────┬───────────┘
                  │
                  ▼
           Output full report
```

## 🤖 Agents

### 1. Topic Orchestrator
- **Role:** Normalize the user topic into a clear motion.
- **Input:** User topic + difficulty.
- **Output:** Standardized motion, Pro/Con stances, round count.

### 2. Debater Pro
- **Role:** Argue for the Pro side.
- **Behavior:** Structured speech each round (opening + 2-3 points + summary), may include slight flaws for the judge to catch.

### 3. Debater Con
- **Role:** Argue for the Con side.
- **Behavior:** Structured speech each round, can respond to Pro arguments, may include slight flaws.

### 4. Logic Judge
- **Role:** Detect fallacies and score arguments.
- **Behavior:** Uses `fallacy_knowledge_base` and `detect_fallacies`; emits reports with speaker, quote, fallacy_type, explanation, better_version; scores logic, clarity, evidence, fallacy_penalty, total.

### 5. Tutor
- **Role:** Teach and quiz.
- **Behavior:** Reads fallacy reports and history, explains issues plainly, suggests rewrites, and generates 1–2 multiple-choice questions.

## 🛠️ Tools

### 1. fallacy_knowledge_base
- **Purpose:** Retrieve structured fallacy data (name, pattern_hint, explanation, example).
- **Coverage:** False Analogy, Straw Man, Appeal to Emotion, False Dilemma, Appeal to Authority, Post Hoc, Slippery Slope, Ad Hominem, Circular Reasoning, Hasty Generalization.

### 2. debate_memory_store
- **Purpose:** Persist / load conversation and analysis.
- **Methods:** `store_memory(state, filepath)`, `load_memory(filepath)`.

### 3. rubric_scorer
- **Purpose:** Score argument quality.
- **Returns:** `{"logic": x, "clarity": y, "evidence": z, "fallacy_penalty": k, "total": ...}` across logic, clarity, evidence, fallacy_penalty.

## 📁 Project Structure

```
logic_arena/
├── __init__.py          # package init
├── state.py             # state definitions (LogicArenaState)
├── tools.py             # knowledge base, detection, storage, scoring
├── agents.py            # 5 agents
├── graph.py             # LangGraph state machine
├── llm_utils.py         # Ollama wrapper
├── run_demo.py          # demo entrypoint
└── README.md            # this document
```

## 🚀 Quick Start

### Requirements

- Python 3.8+
- Dependencies:
  - `pydantic>=2.0.0`
  - `requests>=2.31.0`
  - `langgraph>=0.0.1`
- Ollama service (default `http://localhost:11434`)

### Install & Run

```bash
# Recommended virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install deps
pip install -r requirements.txt

# Optional: customize model or host
set OLLAMA_MODEL=qwen3:8b           # Windows PowerShell
set OLLAMA_HOST=http://localhost:11434

# Run demo
python LLM_LangGraph_LogicArena/run_demo.py
```

### Usage

1) Interactive: run `run_demo.py` and follow prompts for topic, level, and rounds.  
2) CLI parameters:
```bash
python LLM_LangGraph_LogicArena/run_demo.py "Should AI be allowed in high-risk medical decisions?" --level advanced --rounds 3

# More examples
python LLM_LangGraph_LogicArena/run_demo.py "Will AI destroy humanity?" --level expert --rounds 3
python LLM_LangGraph_LogicArena/run_demo.py "Is remote work better than office work?" --level beginner
```

### Error Handling & Resilience

- LLM timeout/error: `detect_fallacies` falls back to rule-based detection (`use_llm=False`) without stopping the run.  
- JSON parsing failures: `ollama_json` retries multiple extraction strategies; on failure returns `{}` and uses safe defaults.  
- Topic normalization failure: `topic_orchestrator_agent` falls back to the original topic, default stances, and rounds.  
- Round cap: `run_demo.py` caps rounds at 3 to avoid long-running sessions.  
- Logging: key nodes print readable warnings to aid quick diagnosis.

### Agent Responsibilities (at a glance)

- Topic Orchestrator: standardize motion, generate stances, set rounds.  
- Debater Pro / Debater Con: structured arguments using history for context.  
- Logic Judge: fallacy detection (LLM or rule fallback), scoring, `fallacy_report`.  
- Tutor: teaching narrative and quizzes stored in `user_quizzes`.  
- increment_round (helper): safely increments rounds and controls flow.

### Performance & Testing

- Suggested metrics: per-round latency, LLM call count, fallacy detection precision/recall, score variance.  
- Fast regression: run `detect_fallacies(..., use_llm=False)` in tests to validate state flow deterministically.  
- Load checks: keep ≤3 rounds; if needed reduce `max_tokens` or rounds.  
- Reproducibility: fix random seeds (if model supports) and persist `debate_memory_store` outputs for comparison.

### Sample Output

```
================================================================================
🎯 LogicArena: Multi-Agent Debate & Logical Fallacy Tutor
================================================================================
Topic: Should AI be allowed in high-risk medical decisions?
Level: Advanced
Rounds: 3

Initializing debate system...

🚀 Starting debate flow...

================================================================================
Round 1
--------------------------------------------------------------------------------

[Pro]
AI should be allowed in high-risk medical decisions because it can process vast data and decide quickly...

[Con]
AI should not be allowed because it lacks human empathy and moral judgment...

================================================================================
Round 1 - Fallacy Report
--------------------------------------------------------------------------------

1. [Pro]
   Quote: "AI is just like a doctor and can make the right diagnosis"
   Fallacy: False Analogy
   Explanation: Equates AI with doctors while ignoring key differences...
   Better version: "AI can assist doctors under specific conditions, but responsibility and judgment differ."

...

================================================================================
Round 1 - Teaching Summary
--------------------------------------------------------------------------------

📚 Explanation:
We found some fallacies this round. Details:

1. False Analogy (Pro)
   What went wrong: compares unlike cases...
   How to fix: spell out similarities and differences...

📝 Quiz:

1. Which sentence shows a false analogy?
   ✓ A. Option A
     B. Option B
     C. Option C
     D. Option D
   Answer: A
   Rationale: Because...
```

## 🔄 State Flow

```
Start
  │
  ▼
topic_orchestrator_node (init motion and config)
  │
  ▼
pro_debater_node (Pro speech)
  │
  ▼
con_debater_node (Con speech)
  │
  ▼
logic_judge_node (detect fallacies, score)
  │
  ▼
tutor_node (teach, quiz)
  │
  ├─→ (current_round < max_rounds) → increment_round → pro_debater_node
  │
  └─→ (current_round >= max_rounds) → END
```

## 📊 State Schema

```python
LogicArenaState:
  - topic: str                    # debate topic
  - debate_config: DebateConfig   # rounds, stances, difficulty, etc.
  - history: List[HistoryEntry]   # speech history
  - fallacy_report: Dict[int, List[FallacyMatch]]  # per-round fallacies
  - scores: Dict[int, Dict[str, float]]            # per-round scores
  - user_quizzes: Dict[int, List[QuizQuestion]]    # per-round quizzes
  - current_round: int            # current round
  - phase: str                    # init/debate/analysis/quiz/end
```

## 🎓 Learning Value

1. **Learning by practice:** Realistic debates reveal fallacies in context.  
2. **Instant feedback:** Each round produces analysis and rewrites.  
3. **Interactive drills:** Auto-generated quizzes reinforce lessons.  
4. **Multiple difficulty levels:** Beginner, advanced, expert.

## 🔧 Extension Ideas

- Add more fallacy types.  
- Add debate strategy analysis.  
- Support custom knowledge bases.  
- Add a simple UI.  
- Add multilingual debates.

## 📝 License

MIT License; see `LICENSE`.

