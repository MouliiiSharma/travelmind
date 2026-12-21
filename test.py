from agents.recommendation_agent import get_groups, run_recommendation_agent
from agents.conflict_agent import get_top_conflict_dimensions
from agents.budget_agent import run_budget_agent
from agents.orchestrator import run_full_pipeline

# Get all groups from DB
groups = get_groups()
print(f"Groups in DB: {[g.group_name for g in groups]}")

if groups:
    g = groups[0]
    print(f"\nTesting pipeline on group: {g.group_name} (id={g.id})")
    
    # Test recommendation agent
    result = run_recommendation_agent(g.id)
    print(f"\n[RecommendationAgent] success: {result['success']}")
    if result["success"]:
        print(f"  Top destination: {result['best_result']['destination']}")
        print(f"  Hybrid score:    {result['best_result']['hybrid_score']}")
        print(f"  Avg prefs:       {result['avg_prefs']}")
        top = get_top_conflict_dimensions(result["conflict_scores"], top_n=3)
        print(f"  Top conflicts:   {top}")
    else:
        print(f"  Error: {result['error']}")

    # Test budget agent
    budget = run_budget_agent(g.id)
    print(f"\n[BudgetAgent] success: {budget['success']}")
    if budget["success"]:
        print(f"  Members:       {len(budget['members'])}")
        print(f"  Total spend:   {budget['current_spend']}")
        print(f"  Settlements:   {budget['settlements']}")

    # Test full pipeline
    print("\n[Orchestrator] Running full pipeline...")
    pipeline = run_full_pipeline(g.id)
    print(f"  success: {pipeline['success']}")
    print(f"  Agent trace:")
    for step in pipeline["agent_trace"]:
        print(f"    {step['agent']}: {step['status']}")
else:
    print("No groups in DB. Code is syntactically correct - add a group via the UI to test the pipeline.")