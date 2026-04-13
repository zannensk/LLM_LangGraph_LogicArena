"""
LogicArena Agents 定义
"""
from typing import Dict, Any
from .state import LogicArenaState, HistoryEntry, FallacyMatch, QuizQuestion, ArgumentScore
from .tools import load_fallacy_knowledge_base, detect_fallacies, score_argument
from .llm_utils import ollama_generate, ollama_json
import json
import re


def clean_llm_output(text: str) -> str:
    """
    清理 LLM 输出，移除思考过程、标签等
    
    Args:
        text: 原始 LLM 输出
    
    Returns:
        清理后的文本
    """
    if not text:
        return ""
    
    # 移除常见的思考过程标签（包括 redacted_reasoning）
    patterns_to_remove = [
        r'<think>.*?</think>',
        r'<think>.*?</think>',
        r'<thinking>.*?</thinking>',
        r'<reasoning>.*?</reasoning>',
        r'<thought>.*?</thought>',
        r'<internal>.*?</internal>',
        r'\[思考\].*?\[/思考\]',
        r'\[推理\].*?\[/推理\]',
    ]
    
    cleaned = text
    for pattern in patterns_to_remove:
        cleaned = re.sub(pattern, '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    
    # 移除多余的空行
    lines = cleaned.split('\n')
    cleaned_lines = []
    prev_empty = False
    for line in lines:
        stripped = line.strip()
        if stripped:
            cleaned_lines.append(line)
            prev_empty = False
        elif not prev_empty:
            cleaned_lines.append('')
            prev_empty = True
    
    result = '\n'.join(cleaned_lines).strip()
    return result


def topic_orchestrator_agent(state: LogicArenaState) -> Dict[str, Any]:
    """
    Topic Orchestrator Agent
    
    输入：用户 topic + level
    输出：标准化辩题和辩论配置
    """
    topic = state.topic
    level = state.debate_config.level
    
    prompt = f"""你是一位辩论赛组织者。用户提出了一个话题："{topic}"，难度级别：{level}。

请完成以下任务：
1. 将话题标准化为一个清晰的辩论命题（正方支持，反方反对）
2. 为正反双方各设置一个明确的立场描述
3. 根据难度级别确定合适的辩论轮数（初级2轮，进阶2-3轮，专家3轮）

请以JSON格式输出，格式如下：
{{
  "standardized_topic": "标准化的辩论命题",
  "stance_pro": "正方立场描述（1-2句话）",
  "stance_con": "反方立场描述（1-2句话）",
  "rounds": 2
}}

只输出JSON，不要其他文字。"""

    try:
        result = ollama_json(prompt)
        
        standardized_topic = result.get("standardized_topic", topic)
        stance_pro = result.get("stance_pro", f"支持：{topic}")
        stance_con = result.get("stance_con", f"反对：{topic}")
        rounds = result.get("rounds", 2 if level == "初级" else 3)
        
        # 更新状态
        from .state import DebateConfig
        
        return {
            "topic": standardized_topic,
            "debate_config": DebateConfig(
                rounds=rounds,
                stance_pro=stance_pro,
                stance_con=stance_con,
                level=level,
            ),
            "phase": "debate",
            "current_round": 0,
        }
    except Exception as e:
        print(f"Topic Orchestrator 出错: {e}")
        # 使用默认值
        from .state import DebateConfig
        
        return {
            "topic": topic,
            "debate_config": DebateConfig(
                rounds=2,
                stance_pro=f"支持：{topic}",
                stance_con=f"反对：{topic}",
                level=level,
            ),
            "phase": "debate",
            "current_round": 0,
        }


def debater_pro_agent(state: LogicArenaState) -> Dict[str, Any]:
    """
    Debater Pro Agent（正方）
    
    从 debate_config 读取立场，输出结构化论证
    """
    current_round = state.current_round
    round_num = current_round + 1  # 实际轮次（从1开始）
    topic = state.topic
    stance = state.debate_config.stance_pro
    max_tokens = state.debate_config.max_tokens
    
    print(f"[进度] 第 {round_num} 轮 - 正方发言中...")
    
    # 获取历史记录（前几轮的发言）
    history_text = ""
    for entry in state.history:
        if entry.round < round_num:
            history_text += f"\n第{entry.round}轮 {entry.speaker}方: {entry.content}\n"
    
    prompt = f"""你是一名专业的辩论选手，代表正方立场。请坚定维护自己的立场，使用各种修辞手法增强说服力。

辩题：{topic}
你的立场：{stance}

当前是第 {round_num} 轮辩论。

之前的辩论历史：
{history_text if history_text else "（这是第一轮）"}

请输出你的论证，要求：
1. 开场句（明确表达你的观点）
2. 2-3个核心论点（每个论点要有逻辑支撑）
3. 简短小结

重要要求：
- 论证要符合你的立场，坚定维护自己的观点
- 你可以使用各种修辞手法增强说服力，包括：
  * 夸大后果（强调如果不采取行动会有什么严重后果）
  * 只挑对自己有利的数据和例子（选择性取证）
  * 把复杂问题简化为二选一（非黑即白）
  * 把对方立场描述成极端版本（歪曲对方观点）
  * 利用恐惧、愤怒、同情等情绪（诉诸情感）
  * 将不同事物进行类比（可能形成错误类比）
- 但绝对禁止：
  * 不要使用"逻辑谬误"、"稻草人谬误"、"滑坡谬误"、"诉诸情感"、"错误类比"、"非黑即白"等术语
  * 不要解释自己的论证是否严谨
  * 不要扮演老师或裁判
  * 不要指出"对方的逻辑谬误"
  * 不要使用"谬误在于"、"这是xxx谬误"等表述
- 控制在 {max_tokens} 字以内
- 只输出论证内容，不要输出思考过程、标签或任何元信息
- 不要使用 <thinking>、<reasoning>、<think> 等标签
- 直接输出纯文本论证内容

论证内容："""

    try:
        argument = ollama_generate(prompt)
        argument = argument.strip()
        
        # 清理 LLM 输出：移除思考过程、标签等
        argument = clean_llm_output(argument)
        
        # 创建历史记录
        new_entry = HistoryEntry(
            round=round_num,
            speaker="pro",
            content=argument
        )
        
        return {
            "history": [new_entry],
        }
    except Exception as e:
        print(f"Debater Pro 出错: {e}")
        return {}


def debater_con_agent(state: LogicArenaState) -> Dict[str, Any]:
    """
    Debater Con Agent（反方）
    
    从 debate_config 读取立场，输出结构化论证
    """
    current_round = state.current_round
    round_num = current_round + 1  # 实际轮次（从1开始）
    topic = state.topic
    stance = state.debate_config.stance_con
    max_tokens = state.debate_config.max_tokens
    
    print(f"[进度] 第 {round_num} 轮 - 反方发言中...")
    
    # 获取历史记录（包括本轮正方的发言）
    history_text = ""
    for entry in state.history:
        if entry.round <= round_num:
            history_text += f"\n第{entry.round}轮 {entry.speaker}方: {entry.content}\n"
    
    prompt = f"""你是一名专业的辩论选手，代表反方立场。请坚定维护自己的立场，使用各种修辞手法增强说服力。

辩题：{topic}
你的立场：{stance}

当前是第 {round_num} 轮辩论。

之前的辩论历史：
{history_text}

请输出你的论证，要求：
1. 开场句（明确表达你的观点，可以回应正方的论点）
2. 2-3个核心论点（每个论点要有逻辑支撑）
3. 简短小结

重要要求：
- 论证要符合你的立场，坚定维护自己的观点
- 可以适当回应正方的观点
- 你可以使用各种修辞手法增强说服力，包括：
  * 夸大后果（强调如果采取对方行动会有什么严重后果）
  * 只挑对自己有利的数据和例子（选择性取证）
  * 把复杂问题简化为二选一（非黑即白）
  * 把对方立场描述成极端版本（歪曲对方观点）
  * 利用恐惧、愤怒、同情等情绪（诉诸情感）
  * 将不同事物进行类比（可能形成错误类比）
  * 攻击对方个人而非观点（人身攻击）
- 但绝对禁止：
  * 不要使用"逻辑谬误"、"稻草人谬误"、"滑坡谬误"、"诉诸情感"、"错误类比"、"非黑即白"等术语
  * 不要解释自己的论证是否严谨
  * 不要扮演老师或裁判
  * 不要指出"对方的逻辑谬误"
  * 不要使用"谬误在于"、"这是xxx谬误"等表述
- 控制在 {max_tokens} 字以内
- 只输出论证内容，不要输出思考过程、标签或任何元信息
- 不要使用 <thinking>、<reasoning>、<think> 等标签
- 直接输出纯文本论证内容

论证内容："""

    try:
        argument = ollama_generate(prompt)
        argument = argument.strip()
        
        # 清理 LLM 输出：移除思考过程、标签等
        argument = clean_llm_output(argument)
        
        # 创建历史记录
        new_entry = HistoryEntry(
            round=round_num,
            speaker="con",
            content=argument
        )
        
        return {
            "history": [new_entry],
        }
    except Exception as e:
        print(f"Debater Con 出错: {e}")
        return {}


def logic_judge_agent(state: LogicArenaState) -> Dict[str, Any]:
    """
    Logic Judge Agent（逻辑裁判）
    
    每轮读取 Pro + Con 文本，检测逻辑谬误
    """
    current_round = state.current_round + 1
    print(f"[进度] 第 {current_round} 轮 - 分析逻辑谬误中...")
    
    # 获取本轮的正反方发言
    pro_text = ""
    con_text = ""
    for entry in state.history:
        if entry.round == current_round:
            if entry.speaker == "pro":
                pro_text = entry.content
            elif entry.speaker == "con":
                con_text = entry.content
    
    if not pro_text and not con_text:
        return {}
    
    # 加载知识库
    kb = load_fallacy_knowledge_base()
    
    # 检测谬误（始终使用 LLM 以确保检测到谬误）
    all_fallacies = []
    
    if pro_text:
        pro_fallacies = detect_fallacies(pro_text, "pro", kb, use_llm=True)
        all_fallacies.extend(pro_fallacies)
    
    if con_text:
        con_fallacies = detect_fallacies(con_text, "con", kb, use_llm=True)
        all_fallacies.extend(con_fallacies)
    
    # 转换为 FallacyMatch 对象
    fallacy_matches = []
    for f in all_fallacies:
        fallacy_matches.append(FallacyMatch(
            speaker=f.get("speaker", "unknown"),
            quote=f.get("quote", ""),
            fallacy_type=f.get("fallacy_type", ""),
            explanation=f.get("explanation", ""),
            better_version=f.get("better_version", "")
        ))
    
    # 评分（使用简单规则以提高性能）
    pro_score_dict = score_argument(pro_text, use_llm=False) if pro_text else {}
    con_score_dict = score_argument(con_text, use_llm=False) if con_text else {}
    
    # 转换为 ArgumentScore 对象
    pro_score = ArgumentScore(**pro_score_dict) if pro_score_dict else ArgumentScore()
    con_score = ArgumentScore(**con_score_dict) if con_score_dict else ArgumentScore()
    
    return {
        "fallacy_report": {current_round: fallacy_matches},
        "scores": {
            current_round: {
                "pro": pro_score,
                "con": con_score,
            }
        },
        "phase": "analysis",
    }


def tutor_agent(state: LogicArenaState) -> Dict[str, Any]:
    """
    Tutor Agent（逻辑讲师）
    
    读取 fallacy_report + history，输出教学说明和练习题
    """
    current_round = state.current_round + 1
    print(f"[进度] 第 {current_round} 轮 - 生成教学总结中...")
    
    # 获取本轮的谬误报告
    fallacies = state.fallacy_report.get(current_round, [])
    
    # 获取本轮的发言
    pro_text = ""
    con_text = ""
    for entry in state.history:
        if entry.round == current_round:
            if entry.speaker == "pro":
                pro_text = entry.content
            elif entry.speaker == "con":
                con_text = entry.content
    
    # 构建教学提示（基于真实的 fallacy_report）
    if fallacies and len(fallacies) > 0:
        # 有谬误：基于真实谬误进行教学
        fallacy_summary = "\n".join([
            f"- {f.speaker}方: \"{f.quote}\"\n  谬误类型: {f.fallacy_type}\n  解释: {f.explanation}\n  改进建议: {f.better_version}\n"
            for f in fallacies
        ])
        
        # 收集谬误类型用于生成练习题
        fallacy_types = list(set([f.fallacy_type for f in fallacies]))
        primary_fallacy = fallacy_types[0] if fallacy_types else "逻辑谬误"
        
        prompt = f"""你是一位逻辑学讲师。请基于以下检测到的逻辑谬误，为学生提供友好的教学说明。

第 {current_round} 轮辩论中检测到的逻辑谬误：
{fallacy_summary}

请完成以下任务：
1. 用通俗易懂的语言逐条解释每个逻辑谬误（解释为什么错、如何识别）
2. 指出如何改写更好（基于 better_version）
3. 出1-2道相关的练习题（多选题形式），题目应该涉及检测到的谬误类型：{', '.join(fallacy_types[:3])}

请以JSON格式输出，格式如下：
{{
  "explanation": "通俗易懂的教学说明，逐条解释每个谬误（2-3段）",
  "improvement_tips": "如何改写更好的建议（基于检测到的谬误）",
  "quizzes": [
    {{
      "question": "以下哪一句存在{primary_fallacy}？",
      "options": ["选项A", "选项B", "选项C", "选项D"],
      "correct_answer": 0,
      "explanation": "为什么这个选项是正确的"
    }}
  ]
}}

只输出JSON，不要其他文字。"""
    else:
        # 无谬误：提醒用户严谨论证的特点
        prompt = f"""你是一位逻辑学讲师。本轮辩论中未检测到明显的逻辑谬误。

第 {current_round} 轮辩论内容：
正方：{pro_text[:300] if pro_text else '无'}
反方：{con_text[:300] if con_text else '无'}

请完成以下任务：
1. 简要说明本轮双方论证较为严谨，暂未检测到明显谬误
2. 提醒用户：严谨论证的特点是什么（如：有充分证据、逻辑清晰、避免极端表述等）
3. 出1道练习题，让用户识别哪种表述更严谨

请以JSON格式输出，格式如下：
{{
  "explanation": "说明本轮论证较为严谨，并解释严谨论证的特点",
  "improvement_tips": "如何保持论证严谨的建议",
  "quizzes": [
    {{
      "question": "以下哪种表述更严谨？",
      "options": ["选项A", "选项B", "选项C", "选项D"],
      "correct_answer": 0,
      "explanation": "为什么这个选项更严谨"
    }}
  ]
}}

只输出JSON，不要其他文字。"""

    try:
        result = ollama_json(prompt)
        
        # 创建练习题对象
        quizzes = []
        for q in result.get("quizzes", []):
            quizzes.append(QuizQuestion(
                question=q.get("question", ""),
                options=q.get("options", []),
                correct_answer=q.get("correct_answer", 0),
                explanation=q.get("explanation", "")
            ))
        
        # 如果没有生成练习题，创建一个默认的
        if not quizzes:
            quizzes.append(QuizQuestion(
                question="以下哪种情况最可能属于逻辑谬误？",
                options=["基于充分证据的论证", "用情感替代逻辑的论证", "有明确因果关系的论证", "基于统计数据的论证"],
                correct_answer=1,
                explanation="用情感替代逻辑的论证属于诉诸情感谬误。"
            ))
        
        return {
            "user_quizzes": {current_round: quizzes},
            "phase": "quiz",
        }
    except Exception as e:
        print(f"Tutor Agent 出错: {e}")
        # 返回默认练习题
        return {
            "user_quizzes": {
                current_round: [
                    QuizQuestion(
                        question="以下哪种情况最可能属于逻辑谬误？",
                        options=["基于充分证据的论证", "用情感替代逻辑的论证", "有明确因果关系的论证", "基于统计数据的论证"],
                        correct_answer=1,
                        explanation="用情感替代逻辑的论证属于诉诸情感谬误。"
                    )
                ]
            },
            "phase": "quiz",
        }

