from langgraph.graph import StateGraph, START, END
from domain.ports import LLMProvider
from agents.state import SprintGraphState
from agents.nodes.decompose import make_decompose_node
from agents.nodes.reviewers import make_reviewer_node
from agents.nodes.poker import make_poker_debate_node
from agents.nodes.consensus import evaluate_consensus, route_after_consensus


def approval_gate_node(state: SprintGraphState) -> dict:
    """Placeholder node paused by interrupt_before for Human-in-the-Loop."""
    return {"status": "approved"}


def build_sprint_graph(llm: LLMProvider, checkpointer, max_debate_rounds: int = 2):
    builder = StateGraph(SprintGraphState)

    # Nodes
    builder.add_node("decompose_prd", make_decompose_node(llm))
    builder.add_node("qa_review", make_reviewer_node(llm, "QA"))
    builder.add_node("security_review", make_reviewer_node(llm, "Security"))
    builder.add_node("ux_review", make_reviewer_node(llm, "UX"))
    builder.add_node("poker_debate", make_poker_debate_node(llm))
    builder.add_node("check_consensus", evaluate_consensus)
    builder.add_node("approval_gate", approval_gate_node)

    # 1. Sequential start -> Parallel Fan-Out
    builder.add_edge(START, "decompose_prd")
    builder.add_edge("decompose_prd", "qa_review")
    builder.add_edge("decompose_prd", "security_review")
    builder.add_edge("decompose_prd", "ux_review")

    # 2. Parallel Fan-In -> Planning Poker Debate
    builder.add_edge("qa_review", "poker_debate")
    builder.add_edge("security_review", "poker_debate")
    builder.add_edge("ux_review", "poker_debate")

    # 3. Debate Loop with Consensus Router
    builder.add_edge("poker_debate", "check_consensus")
    builder.add_conditional_edges(
        "check_consensus",
        route_after_consensus,
        {
            "poker_debate": "poker_debate",
            "approval_gate": "approval_gate",
        },
    )

    # 4. Human Approval -> End
    builder.add_edge("approval_gate", END)

    return builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["approval_gate"],
    )