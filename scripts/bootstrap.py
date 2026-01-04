#!/usr/bin/env python3
"""
bootstrap.py - Bootstrap the LLM Task Execution Engine using Claude Code CLI

This script acts as a minimal orchestrator during Phase 1 of development.
You (the human) act as the validator.

Usage:
    python scripts/bootstrap.py tasks/001-project-structure.yaml
    python scripts/bootstrap.py --all
    python scripts/bootstrap.py --list
"""

import subprocess
import json
import yaml
import sys
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class ContextRefs:
    prd: list[str] = field(default_factory=list)
    architecture: list[str] = field(default_factory=list)
    code: list[str] = field(default_factory=list)

@dataclass
class Task:
    id: str
    title: str
    specification: str
    acceptance_criteria: list[str]
    constraints: list[str] = field(default_factory=list)
    context_refs: ContextRefs = field(default_factory=ContextRefs)
    dependencies: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

@dataclass
class Result:
    task_id: str
    success: bool
    output: str
    error: Optional[str] = None
    duration_seconds: float = 0.0

# =============================================================================
# Task Loading
# =============================================================================

def load_task(task_file: Path) -> Task:
    """Load task from YAML file."""
    with open(task_file) as f:
        data = yaml.safe_load(f)['task']
    
    context_refs = ContextRefs(**data.get('context_refs', {}))
    
    return Task(
        id=data['id'],
        title=data['title'],
        specification=data['specification'],
        acceptance_criteria=data['acceptance_criteria'],
        constraints=data.get('constraints', []),
        context_refs=context_refs,
        dependencies=data.get('dependencies', []),
        metadata=data.get('metadata', {})
    )

def load_all_tasks(tasks_dir: Path) -> list[Task]:
    """Load all tasks from directory and sort by dependencies."""
    tasks = []
    for task_file in sorted(tasks_dir.glob("*.yaml")):
        tasks.append(load_task(task_file))
    
    # Simple topological sort
    return topological_sort(tasks)

def topological_sort(tasks: list[Task]) -> list[Task]:
    """Sort tasks by dependencies."""
    task_map = {t.id: t for t in tasks}
    visited = set()
    result = []
    
    def visit(task_id: str):
        if task_id in visited:
            return
        visited.add(task_id)
        task = task_map.get(task_id)
        if task:
            for dep in task.dependencies:
                visit(dep)
            result.append(task)
    
    for task in tasks:
        visit(task.id)
    
    return result

# =============================================================================
# Context Assembly
# =============================================================================

def assemble_context(task: Task, base_dir: Path) -> str:
    """Assemble context from referenced files."""
    context_parts = []
    
    # Read code files
    for code_file in task.context_refs.code:
        file_path = base_dir / code_file
        if file_path.exists():
            content = file_path.read_text()
            context_parts.append(f"--- {code_file} ---\n{content}")
        else:
            context_parts.append(f"--- {code_file} --- [FILE NOT FOUND]")
    
    # Read architecture files
    for arch_file in task.context_refs.architecture:
        file_path = base_dir / arch_file
        if file_path.exists():
            content = file_path.read_text()
            context_parts.append(f"--- Architecture: {arch_file} ---\n{content}")
    
    # Read PRD files
    for prd_file in task.context_refs.prd:
        file_path = base_dir / prd_file
        if file_path.exists():
            content = file_path.read_text()
            context_parts.append(f"--- PRD: {prd_file} ---\n{content}")
    
    if not context_parts:
        return "No existing context files referenced."
    
    return "\n\n".join(context_parts)

# =============================================================================
# Prompt Building
# =============================================================================

def build_prompt(task: Task, context: str) -> str:
    """Build the execution prompt."""
    constraints_text = "\n".join(f"- {c}" for c in task.constraints)
    criteria_text = "\n".join(f"- [ ] {c}" for c in task.acceptance_criteria)
    
    return f"""You are a code implementation engine. Execute specifications exactly.

TASK ID: {task.id}
TASK: {task.title}

SPECIFICATION:
{task.specification}

ACCEPTANCE CRITERIA:
{criteria_text}

CONSTRAINTS (MUST FOLLOW):
{constraints_text}
- Create all files in the appropriate locations
- Do NOT add features beyond specification
- Do NOT explain your work, just implement

EXISTING CONTEXT (reference these files):
{context}

Implement the task now. Create all necessary files."""

# =============================================================================
# Execution
# =============================================================================

def execute_with_claude_code(prompt: str, task_id: str, working_dir: Path) -> Result:
    """Execute prompt using Claude Code CLI."""
    start_time = datetime.now()
    
    try:
        # Change to working directory
        original_dir = os.getcwd()
        os.chdir(working_dir)
        
        # Call Claude Code CLI
        result = subprocess.run(
            [
                "claude",
                "--print",
                "--dangerously-skip-permissions",
            ],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        os.chdir(original_dir)
        duration = (datetime.now() - start_time).total_seconds()
        
        if result.returncode == 0:
            return Result(
                task_id=task_id,
                success=True,
                output=result.stdout,
                duration_seconds=duration
            )
        else:
            return Result(
                task_id=task_id,
                success=False,
                output=result.stdout,
                error=result.stderr,
                duration_seconds=duration
            )
            
    except subprocess.TimeoutExpired:
        os.chdir(original_dir)
        return Result(
            task_id=task_id,
            success=False,
            output="",
            error="Timeout exceeded (10 minutes)"
        )
    except FileNotFoundError:
        return Result(
            task_id=task_id,
            success=False,
            output="",
            error="Claude CLI not found. Install with: npm install -g @anthropic-ai/claude-cli"
        )
    except Exception as e:
        return Result(
            task_id=task_id,
            success=False,
            output="",
            error=str(e)
        )

# =============================================================================
# Validation (Human in the loop)
# =============================================================================

def human_validate(task: Task, result: Result) -> tuple[bool, str]:
    """Human validation - you are the validator in Phase 1."""
    print(f"\n{'='*70}")
    print(f"  TASK: {task.id} - {task.title}")
    print(f"{'='*70}")
    
    print(f"\n📋 ACCEPTANCE CRITERIA:")
    for i, criterion in enumerate(task.acceptance_criteria, 1):
        print(f"   {i}. [ ] {criterion}")
    
    print(f"\n⏱️  Duration: {result.duration_seconds:.1f}s")
    
    if result.error:
        print(f"\n❌ ERROR:\n{result.error}")
    
    print(f"\n📝 OUTPUT PREVIEW (first 3000 chars):")
    print("-" * 50)
    preview = result.output[:3000] if len(result.output) > 3000 else result.output
    print(preview)
    if len(result.output) > 3000:
        print(f"\n... [{len(result.output) - 3000} more characters]")
    print("-" * 50)
    
    print(f"\n🔍 VALIDATION:")
    while True:
        response = input("   Does this pass? (y)es / (n)o / (r)etry / (s)kip / (q)uit: ").lower().strip()
        if response in ['y', 'yes']:
            return True, "passed"
        elif response in ['n', 'no']:
            reason = input("   Reason for failure: ")
            return False, reason
        elif response in ['r', 'retry']:
            return False, "RETRY"
        elif response in ['s', 'skip']:
            return False, "SKIPPED"
        elif response in ['q', 'quit']:
            print("\n👋 Exiting...")
            sys.exit(0)
        else:
            print("   Invalid input. Please enter y/n/r/s/q")

# =============================================================================
# Main Execution
# =============================================================================

def run_task(task: Task, base_dir: Path, results_dir: Path) -> bool:
    """Run a single task with retries."""
    max_retries = 3
    
    for attempt in range(1, max_retries + 1):
        print(f"\n🚀 Executing {task.id} (attempt {attempt}/{max_retries})...")
        
        # Assemble context
        context = assemble_context(task, base_dir)
        
        # Build prompt
        prompt = build_prompt(task, context)
        
        # Save prompt for debugging
        prompt_file = results_dir / f"{task.id}_prompt.txt"
        prompt_file.write_text(prompt)
        
        # Execute
        result = execute_with_claude_code(prompt, task.id, base_dir)
        
        # Save result
        result_file = results_dir / f"{task.id}_result.json"
        result_file.write_text(json.dumps({
            "task_id": task.id,
            "attempt": attempt,
            "success": result.success,
            "duration_seconds": result.duration_seconds,
            "error": result.error,
            "output_length": len(result.output)
        }, indent=2))
        
        # Human validation
        passed, feedback = human_validate(task, result)
        
        if passed:
            print(f"\n✅ Task {task.id} PASSED!")
            return True
        elif feedback == "RETRY":
            print(f"\n🔄 Retrying {task.id}...")
            continue
        elif feedback == "SKIPPED":
            print(f"\n⏭️  Task {task.id} skipped")
            return False
        else:
            print(f"\n❌ Task {task.id} failed: {feedback}")
            if attempt < max_retries:
                retry = input("   Retry? (y/n): ").lower().strip()
                if retry != 'y':
                    return False
    
    print(f"\n💥 Task {task.id} FAILED after {max_retries} attempts")
    return False

def list_tasks(tasks_dir: Path):
    """List all tasks in dependency order."""
    tasks = load_all_tasks(tasks_dir)
    
    print(f"\n📋 TASKS ({len(tasks)} total):\n")
    for i, task in enumerate(tasks, 1):
        deps = f" (depends on: {', '.join(task.dependencies)})" if task.dependencies else ""
        priority = task.metadata.get('priority', 'normal')
        print(f"   {i:2}. [{task.id}] {task.title}")
        print(f"       Priority: {priority}{deps}")
        print()

def main():
    # Determine paths
    script_dir = Path(__file__).parent
    project_dir = script_dir.parent
    tasks_dir = project_dir / "tasks"
    results_dir = project_dir / "results"
    
    # Create results directory
    results_dir.mkdir(exist_ok=True)
    
    # Parse arguments
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python scripts/bootstrap.py <task_file.yaml>  - Run single task")
        print("  python scripts/bootstrap.py --all             - Run all tasks")
        print("  python scripts/bootstrap.py --list            - List all tasks")
        sys.exit(1)
    
    arg = sys.argv[1]
    
    if arg == "--list":
        list_tasks(tasks_dir)
        return
    
    if arg == "--all":
        tasks = load_all_tasks(tasks_dir)
        print(f"\n🎯 Running {len(tasks)} tasks in dependency order...\n")
        
        completed = []
        failed = []
        
        for task in tasks:
            # Check dependencies
            unmet_deps = [d for d in task.dependencies if d not in completed]
            if unmet_deps:
                print(f"\n⚠️  Skipping {task.id} - unmet dependencies: {unmet_deps}")
                failed.append(task.id)
                continue
            
            if run_task(task, project_dir, results_dir):
                completed.append(task.id)
            else:
                failed.append(task.id)
        
        # Summary
        print(f"\n{'='*70}")
        print(f"  SUMMARY")
        print(f"{'='*70}")
        print(f"  ✅ Completed: {len(completed)}")
        print(f"  ❌ Failed:    {len(failed)}")
        if failed:
            print(f"\n  Failed tasks: {', '.join(failed)}")
        return
    
    # Single task
    task_file = Path(arg)
    if not task_file.exists():
        # Try relative to tasks_dir
        task_file = tasks_dir / arg
    
    if not task_file.exists():
        print(f"❌ Task file not found: {arg}")
        sys.exit(1)
    
    task = load_task(task_file)
    success = run_task(task, project_dir, results_dir)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
