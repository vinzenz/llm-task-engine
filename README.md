# LLM Task Execution Engine

A generic, reusable engine for transforming non-deterministic LLM outputs into reliable, specification-compliant code implementations.

## Overview

This engine accepts structured inputs (PRD, architecture, tasks) and produces deterministic, spec-compliant implementations using a tiered model architecture:

| Role | Model | Purpose |
|------|-------|---------|
| **Orchestrator** | Claude Sonnet | Task planning, decomposition, retry decisions |
| **Executor** | GLM 4.7 | Cost-effective code generation |
| **Validator** | Claude Haiku | Output verification, spec compliance |

## Quick Start

### Prerequisites

- Python 3.11+
- Claude Code CLI (`npm install -g @anthropic-ai/claude-cli`)
- Anthropic API key
- Zhipu API key (optional, for GLM executor)

### Installation

```bash
# Clone and enter directory
cd llm-task-engine

# Install dependencies
pip install -e .

# Set API keys
export ANTHROPIC_API_KEY="your-key"
export ZHIPU_API_KEY="your-key"  # Optional
```

### Basic Usage

```bash
# Run all tasks
llm-engine run --tasks-dir ./tasks/

# Run single task
llm-engine run --task tasks/001-project-structure.yaml

# Dry run (no file writes)
llm-engine run --dry-run

# Use different model profile
llm-engine run --profile all_claude

# List tasks
llm-engine list-tasks
```

---

## Bootstrapping (Building the Engine with Itself)

This project is designed to be built using AI assistance. The `scripts/bootstrap.py` script provides a minimal orchestrator for Phase 1 development.

### Phase 1: Manual Orchestration

In this phase:
- **You** are the orchestrator (decide task order, review outputs)
- **Claude Code CLI** is the executor (generates code)
- **You** are the validator (check acceptance criteria)

```bash
# List all bootstrap tasks
python scripts/bootstrap.py --list

# Run tasks one by one
python scripts/bootstrap.py tasks/001-project-structure.yaml
python scripts/bootstrap.py tasks/002-schemas.yaml
python scripts/bootstrap.py tasks/003-base-model.yaml
# ... continue through all tasks

# Or run all tasks in sequence
python scripts/bootstrap.py --all
```

### Bootstrap Task Order

| Order | Task ID | Description | Dependencies |
|-------|---------|-------------|--------------|
| 1 | BOOT-001 | Project structure | - |
| 2 | BOOT-002 | Core schemas | BOOT-001 |
| 3 | BOOT-003 | Base model interface | BOOT-002 |
| 4 | BOOT-004 | Anthropic provider | BOOT-003 |
| 5 | BOOT-005 | Zhipu provider | BOOT-003 |
| 6 | BOOT-006 | Configuration loader | BOOT-004, BOOT-005 |
| 7 | BOOT-007 | Context assembler | BOOT-006 |
| 8 | BOOT-008 | Prompt builder | BOOT-002 |
| 9 | BOOT-009 | Executor | BOOT-007, BOOT-008 |
| 10 | BOOT-010 | Validation pipeline | BOOT-008, BOOT-009 |
| 11 | BOOT-011 | Orchestrator | BOOT-009, BOOT-010 |
| 12 | BOOT-012 | CLI entry point | BOOT-011 |

### Phase 2: Semi-Automated

Once the basic engine is working:

```bash
# Use the engine to improve itself
llm-engine run --task tasks/013-add-hallucination-detector.yaml

# The engine validates its own output
```

### Phase 3: Self-Hosting

Switch to GLM 4.7 for cost savings:

```bash
# Use budget profile
llm-engine run --profile budget --task tasks/014-optimize-prompts.yaml
```

---

## Task Schema

Tasks are defined in YAML format:

```yaml
task:
  id: "TASK-001"
  title: "Implement user authentication"
  specification: |
    Create POST /api/auth/login endpoint
    - Accept: { email: string, password: string }
    - Return: { token: string, expiresAt: timestamp }
  acceptance_criteria:
    - "Endpoint responds to POST requests"
    - "Returns JWT token on valid credentials"
    - "Returns 401 on invalid credentials"
  constraints:
    - "Do NOT implement password hashing"
    - "Do NOT modify existing routes"
  context_refs:
    prd:
      - "docs/prd.md#Authentication"
    architecture:
      - "docs/api-design.md"
    code:
      - "src/routes/index.ts"
      - "src/utils/auth.ts"
  dependencies:
    - "TASK-000"
```

---

## Configuration

Configuration is managed via YAML files. See `config/default.yaml` for all options.

### Model Profiles

```yaml
model_profiles:
  # Maximum quality
  all_claude:
    executor:
      provider: anthropic
      model: claude-sonnet-4-20250514

  # Minimum cost
  budget:
    executor:
      provider: zhipu
      model: glm-4.7
    validator:
      provider: zhipu
      model: glm-4.7

  # Local deployment
  local:
    executor:
      provider: local
      endpoint: http://localhost:8001/v1
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude models |
| `ZHIPU_API_KEY` | Zhipu API key for GLM models |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                       CLI (engine.py)                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Orchestrator                               │
│  - Load tasks from YAML                                      │
│  - Resolve dependencies                                      │
│  - Execute with retries                                      │
│  - Write files on success                                    │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│    Executor     │ │    Validator    │ │ Context Builder │
│                 │ │                 │ │                 │
│ - Build prompt  │ │ - Syntax check  │ │ - Load files    │
│ - Call LLM      │ │ - Schema check  │ │ - Extract sections│
│ - Parse output  │ │ - Scope check   │ │ - Truncate      │
└─────────────────┘ │ - Hallucination │ └─────────────────┘
                    │ - Spec compliance│
                    └─────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│    Anthropic    │ │     Zhipu       │ │     Local       │
│    Provider     │ │    Provider     │ │    Provider     │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

---

## Cost Comparison

| Configuration | Cost per Task | Monthly (1000 tasks) |
|---------------|---------------|----------------------|
| Hybrid (default) | ~$0.036 | $36 |
| All Claude | ~$0.060 | $60 |
| Budget | ~$0.015 | $15 |

---

## Development

### Running Tests

```bash
pytest tests/
```

### Adding New Validators

1. Create class extending `BaseValidator`
2. Implement `validate()` method
3. Add to `validation.enabled_validators` in config

### Adding New Model Providers

1. Create class extending `BaseModel` in `src/models/`
2. Implement `complete()` and `count_tokens()` methods
3. Register in `config.py:get_model_instance()`

---

## License

MIT License - See LICENSE file for details.
