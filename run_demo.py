"""
LogicArena 演示程序
"""
import argparse
import sys
import os

# 添加项目根目录到路径
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from LLM_LangGraph_LogicArena.state import LogicArenaState, DebateConfig
from LLM_LangGraph_LogicArena.graph import build_logic_arena_graph_v2


def print_separator(char="=", length=80):
    """打印分隔线"""
    print(char * length)


def print_round_header(round_num: int):
    """打印轮次标题"""
    print_separator()
    print(f"第 {round_num} 轮辩论")
    print_separator("-")


def print_debater_speech(speaker: str, content: str):
    """打印辩手发言"""
    speaker_name = "正方" if speaker == "pro" else "反方"
    print(f"\n【{speaker_name}】")
    print(content)
    print()


def print_fallacy_report(fallacies, round_num: int):
    """打印谬误报告"""
    print_separator()
    print(f"第 {round_num} 轮 - 逻辑谬误分析报告")
    print_separator("-")
    
    # 基于真实的 fallacy_report 动态判断，不要写死默认文案
    if not fallacies or len(fallacies) == 0:
        print("✅ 本轮未检测到明显的逻辑谬误。")
        return
    
    # 有谬误时，逐条列出
    for i, fallacy in enumerate(fallacies, 1):
        speaker_name = "正方" if fallacy.speaker == "pro" else "反方"
        print(f"\n{i}. 【{speaker_name}】")
        print(f"   原文: \"{fallacy.quote}\"")
        print(f"   谬误类型: {fallacy.fallacy_type}")
        print(f"   解释: {fallacy.explanation}")
        print(f"   改进建议: {fallacy.better_version}")
    print()


def print_scores(scores: dict, round_num: int):
    """打印评分"""
    if round_num not in scores:
        return
    
    round_scores = scores[round_num]
    print_separator("-")
    print(f"第 {round_num} 轮 - 论证质量评分")
    print_separator("-")
    
    for side in ["pro", "con"]:
        if side in round_scores:
            score = round_scores[side]
            side_name = "正方" if side == "pro" else "反方"
            print(f"\n【{side_name}】")
            # score 可能是 ArgumentScore 对象或字典
            if hasattr(score, 'logic'):
                # ArgumentScore 对象
                print(f"  逻辑性: {score.logic:.1f}/10")
                print(f"  清晰度: {score.clarity:.1f}/10")
                print(f"  证据支持: {score.evidence:.1f}/10")
                print(f"  谬误扣分: {score.fallacy_penalty:.1f}")
                print(f"  总分: {score.total:.1f}/10")
            else:
                # 字典格式（兼容旧代码）
                print(f"  逻辑性: {score.get('logic', 0):.1f}/10")
                print(f"  清晰度: {score.get('clarity', 0):.1f}/10")
                print(f"  证据支持: {score.get('evidence', 0):.1f}/10")
                print(f"  谬误扣分: {score.get('fallacy_penalty', 0):.1f}")
                print(f"  总分: {score.get('total', 0):.1f}/10")
    print()


def print_tutor_explanation(state: LogicArenaState, round_num: int):
    """打印教学说明和练习题"""
    print_separator()
    print(f"第 {round_num} 轮 - 逻辑教学总结")
    print_separator("-")
    
    # 获取本轮的谬误报告
    fallacies = state.fallacy_report.get(round_num, [])
    
    # 基于真实的 fallacy_report 进行教学
    if fallacies and len(fallacies) > 0:
        print("\n📚 教学说明：")
        print("在本轮辩论中，我们检测到了一些逻辑谬误。以下是详细解释：\n")
        
        # 按发言者分组
        pro_fallacies = [f for f in fallacies if f.speaker == "pro"]
        con_fallacies = [f for f in fallacies if f.speaker == "con"]
        
        if pro_fallacies:
            print("【正方】")
            for i, fallacy in enumerate(pro_fallacies, 1):
                print(f"\n{i}. 出错句子：\"{fallacy.quote}\"")
                print(f"   谬误类型：{fallacy.fallacy_type}")
                print(f"   为什么错：{fallacy.explanation}")
                print(f"   如何改写更严谨：{fallacy.better_version}")
        
        if con_fallacies:
            print("\n【反方】")
            for i, fallacy in enumerate(con_fallacies, 1):
                print(f"\n{i}. 出错句子：\"{fallacy.quote}\"")
                print(f"   谬误类型：{fallacy.fallacy_type}")
                print(f"   为什么错：{fallacy.explanation}")
                print(f"   如何改写更严谨：{fallacy.better_version}")
    else:
        print("\n✅ 本轮辩论逻辑较为严谨，暂未检测到明显谬误。")
        print("\n💡 提示：严谨论证的特点包括：")
        print("   - 有充分的证据支持")
        print("   - 逻辑清晰，推理严密")
        print("   - 避免极端表述和非黑即白的思维")
        print("   - 承认问题的复杂性")
        print("   - 基于事实而非情绪")
    
    # 打印练习题
    quizzes = state.user_quizzes.get(round_num, [])
    if quizzes:
        print("\n📝 练习题：")
        for i, quiz in enumerate(quizzes, 1):
            print(f"\n{i}. {quiz.question}")
            for j, option in enumerate(quiz.options):
                marker = "✓" if j == quiz.correct_answer else " "
                print(f"   {marker} {chr(65+j)}. {option}")
            print(f"   正确答案: {chr(65+quiz.correct_answer)}")
            print(f"   解释: {quiz.explanation}")
    print()


def interactive_mode():
    """交互式模式"""
    print("=" * 80)
    print("LogicArena: 多 Agent 逻辑辩论 & 逻辑谬误教学系统")
    print("=" * 80)
    print("\n欢迎使用交互式模式！")
    print("=" * 80)
    
    # 获取辩论主题
    while True:
        topic = input("\n请输入辩论主题（或输入 'q' 退出）: ").strip()
        if topic.lower() == 'q':
            print("已退出。")
            return 0
        if topic:
            break
        print("[提示] 请输入有效的辩论主题")
    
    # 选择难度级别
    print("\n请选择难度级别：")
    print("  1. 初级 (2轮辩论)")
    print("  2. 进阶 (3轮辩论)")
    print("  3. 专家 (3轮辩论)")
    
    while True:
        level_choice = input("请输入选项 (1-3，默认: 2): ").strip()
        if not level_choice:
            level_choice = "2"
        if level_choice in ["1", "2", "3"]:
            level_map = {"1": "初级", "2": "进阶", "3": "专家"}
            level = level_map[level_choice]
            break
        print("[提示] 请输入 1、2 或 3")
    
    # 选择轮数（可选）
    default_rounds = 2 if level == "初级" else 3
    max_rounds = 3  # 限制最大轮数以提高性能
    print(f"\n默认轮数: {default_rounds} 轮（建议不超过 {max_rounds} 轮，每轮需要多次 LLM 调用）")
    rounds_input = input("请输入自定义轮数（直接回车使用默认值）: ").strip()
    
    if rounds_input:
        try:
            rounds = int(rounds_input)
            if rounds < 1:
                print(f"[提示] 轮数应大于 0，使用默认值 {default_rounds}")
                rounds = default_rounds
            elif rounds > max_rounds:
                print(f"[提示] 轮数过多会影响性能，已限制为 {max_rounds} 轮")
                rounds = max_rounds
        except ValueError:
            print(f"[提示] 无效输入，使用默认值 {default_rounds}")
            rounds = default_rounds
    else:
        rounds = default_rounds
    
    # 确认信息
    print("\n" + "=" * 80)
    print("辩论配置确认：")
    print(f"  主题: {topic}")
    print(f"  难度: {level}")
    print(f"  轮数: {rounds}")
    print("=" * 80)
    
    confirm = input("\n确认开始辩论？(y/n，默认: y): ").strip().lower()
    if confirm and confirm != 'y':
        print("已取消。")
        return 0
    
    # 执行辩论
    return run_debate(topic, level, rounds)


def run_debate(topic: str, level: str, rounds: int):
    """执行辩论流程"""
    # 初始化状态
    initial_state = LogicArenaState(
        topic=topic,
        debate_config=DebateConfig(
            level=level,
            rounds=rounds,
        )
    )
    
    print_separator()
    print("LogicArena: 多 Agent 逻辑辩论 & 逻辑谬误教学系统")
    print_separator()
    print(f"辩题: {topic}")
    print(f"难度: {level}")
    print(f"轮数: {rounds}")
    print_separator()
    print("\n正在初始化辩论系统...\n")
    
    # 构建图
    try:
        graph = build_logic_arena_graph_v2()
    except Exception as e:
        print(f"[错误] 构建状态图失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # 执行图
    try:
        print("开始执行辩论流程...\n")
        result = graph.invoke(
            initial_state,
            config={"recursion_limit": 100}
        )
        
        # LangGraph 可能返回字典，需要转换为 LogicArenaState
        if isinstance(result, dict):
            final_state = LogicArenaState(**result)
        else:
            final_state = result
            
    except Exception as e:
        print(f"[错误] 执行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # 打印结果
    print("\n" + "=" * 80)
    print("完整辩论报告")
    print("=" * 80)
    
    # 确定实际完成的轮数
    actual_rounds = final_state.current_round if hasattr(final_state, 'current_round') else len(set(entry.round for entry in final_state.history))
    
    # 按轮次打印
    for round_num in range(1, actual_rounds + 1):
        print_round_header(round_num)
        
        # 打印发言
        for entry in final_state.history:
            if entry.round == round_num:
                print_debater_speech(entry.speaker, entry.content)
        
        # 打印谬误报告
        fallacies = final_state.fallacy_report.get(round_num, [])
        print_fallacy_report(fallacies, round_num)
        
        # 打印评分
        print_scores(final_state.scores, round_num)
        
        # 打印教学说明
        print_tutor_explanation(final_state, round_num)
        
        # 如果不是最后一轮，询问是否继续查看
        if round_num < actual_rounds:
            input("\n按回车键继续查看下一轮...")
    
    # 最终总结
    print_separator()
    print("辩论结束")
    print_separator()
    print(f"总轮数: {actual_rounds}")
    print(f"总发言数: {len(final_state.history)}")
    total_fallacies = sum(len(v) for v in final_state.fallacy_report.values())
    print(f"检测到的谬误总数: {total_fallacies}")
    print_separator()
    
    return 0


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="LogicArena: 多 Agent 逻辑辩论 & 逻辑谬误教学系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python run_demo.py "是否应该允许 AI 参与高风险医疗决策" --level 进阶
  python run_demo.py "AI 会毁灭人类吗？" --level 专家 --rounds 3
  python run_demo.py "远程工作是否比办公室工作更好？" --level 初级
        """
    )
    parser.add_argument(
        "topic",
        type=str,
        nargs="?",
        default=None,
        help="辩论主题（例如：'是否应该允许 AI 参与高风险医疗决策'）"
    )
    parser.add_argument(
        "--level",
        type=str,
        choices=["初级", "进阶", "专家"],
        default="进阶",
        help="难度级别（默认：进阶）"
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=None,
        help="辩论轮数（可选，默认根据难度级别自动设置）"
    )
    
    args = parser.parse_args()
    
    # 如果没有提供 topic，进入交互式模式
    if args.topic is None:
        return interactive_mode()
    
    # 使用命令行参数执行辩论
    rounds = args.rounds or (2 if args.level == "初级" else 3)
    return run_debate(args.topic, args.level, rounds)


if __name__ == "__main__":
    sys.exit(main())

