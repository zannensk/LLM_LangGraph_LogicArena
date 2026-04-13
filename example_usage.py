"""
LogicArena 使用示例
这是一个简化的示例，展示如何直接使用系统
"""
import os
import sys

# 添加项目根目录到路径
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from LLM_LangGraph_LogicArena.state import LogicArenaState, DebateConfig
from LLM_LangGraph_LogicArena.graph import build_logic_arena_graph_v2


def simple_example():
    """简单示例"""
    # 初始化状态
    initial_state = LogicArenaState(
        topic="是否应该允许 AI 参与高风险医疗决策",
        debate_config=DebateConfig(
            level="进阶",
            rounds=2,
        )
    )
    
    # 构建图
    graph = build_logic_arena_graph_v2()
    
    # 执行
    print("开始执行辩论...")
    final_state = graph.invoke(
        initial_state,
        config={"recursion_limit": 100}
    )
    
    # 打印结果
    print(f"\n辩论完成！")
    print(f"总轮数: {final_state.current_round}")
    print(f"总发言数: {len(final_state.history)}")
    
    # 打印每轮发言
    for entry in final_state.history:
        print(f"\n第{entry.round}轮 - {entry.speaker}方:")
        print(entry.content[:100] + "...")


if __name__ == "__main__":
    simple_example()

