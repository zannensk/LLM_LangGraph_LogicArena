"""
LogicArena LangGraph 状态机定义
"""
from typing import Literal
from langgraph.graph import StateGraph, END
from .state import LogicArenaState
from .agents import (
    topic_orchestrator_agent,
    debater_pro_agent,
    debater_con_agent,
    logic_judge_agent,
    tutor_agent,
)

try:
    from langgraph.graph import CompiledGraph as CompiledStateGraph
except Exception:
    CompiledStateGraph = object


def should_continue_debate(state: LogicArenaState) -> Literal["continue_debate", "end"]:
    """
    判断是否继续辩论
    
    Returns:
        "continue_debate": 如果还有更多轮次
        "end": 如果辩论结束
    """
    current_round = state.current_round
    max_rounds = state.debate_config.rounds
    
    # current_round 表示已完成的轮数（从0开始）
    # 流程：初始 current_round=0
    # 第1轮完成后：increment -> current_round=1，判断 1 < 2，继续
    # 第2轮完成后：increment -> current_round=2，判断 2 < 2，结束
    # 所以判断应该是：current_round < max_rounds
    print(f"[调试] 判断是否继续：当前轮次={current_round}, 最大轮数={max_rounds}")
    if current_round < max_rounds:
        return "continue_debate"
    else:
        return "end"


def build_logic_arena_graph() -> CompiledStateGraph:
    """
    构建 LogicArena 状态图
    
    流程：
    Start → topic_orchestrator_node
    → pro_debater_node
    → con_debater_node
    → logic_judge_node
    → tutor_node
    → (如果还有轮次) → pro_debater_node
    → (否则) → end_node
    """
    workflow = StateGraph(LogicArenaState)
    
    # 添加节点
    workflow.add_node("topic_orchestrator", topic_orchestrator_agent)
    workflow.add_node("pro_debater", debater_pro_agent)
    workflow.add_node("con_debater", debater_con_agent)
    workflow.add_node("logic_judge", logic_judge_agent)
    workflow.add_node("tutor", tutor_agent)
    
    # 设置入口点
    workflow.set_entry_point("topic_orchestrator")
    
    # 添加边
    workflow.add_edge("topic_orchestrator", "pro_debater")
    workflow.add_edge("pro_debater", "con_debater")
    workflow.add_edge("con_debater", "logic_judge")
    workflow.add_edge("logic_judge", "tutor")
    
    # 条件边：判断是否继续辩论
    workflow.add_conditional_edges(
        "tutor",
        should_continue_debate,
        {
            "continue_debate": "pro_debater",
            "end": END,
        }
    )
    
    return workflow.compile()


def increment_round(state: LogicArenaState) -> dict:
    """
    增加当前轮次（在进入下一轮辩论前调用）
    """
    new_round = state.current_round + 1
    print(f"[调试] 轮次递增：{state.current_round} -> {new_round} (最大轮数: {state.debate_config.rounds})")
    return {"current_round": new_round}


# 为了支持轮次递增，我们需要修改图结构
# 在 tutor 和 pro_debater 之间添加一个递增轮次的节点
def build_logic_arena_graph_v2() -> CompiledStateGraph:
    """
    构建 LogicArena 状态图（支持轮次递增）
    """
    workflow = StateGraph(LogicArenaState)
    
    # 添加节点
    workflow.add_node("topic_orchestrator", topic_orchestrator_agent)
    workflow.add_node("pro_debater", debater_pro_agent)
    workflow.add_node("con_debater", debater_con_agent)
    workflow.add_node("logic_judge", logic_judge_agent)
    workflow.add_node("tutor", tutor_agent)
    workflow.add_node("increment_round", increment_round)
    
    # 设置入口点
    workflow.set_entry_point("topic_orchestrator")
    
    # 添加边
    workflow.add_edge("topic_orchestrator", "pro_debater")
    workflow.add_edge("pro_debater", "con_debater")
    workflow.add_edge("con_debater", "logic_judge")
    workflow.add_edge("logic_judge", "tutor")
    
    # 条件边：判断是否继续辩论（在 increment_round 之后判断）
    workflow.add_edge("tutor", "increment_round")
    
    # increment_round 后判断是否继续
    workflow.add_conditional_edges(
        "increment_round",
        should_continue_debate,
        {
            "continue_debate": "pro_debater",
            "end": END,
        }
    )
    
    return workflow.compile()

