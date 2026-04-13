"""
LogicArena 工具模块
"""
from typing import List, Dict, Any
from dataclasses import dataclass
import json
import os


@dataclass
class FallacyEntry:
    """逻辑谬误条目"""
    name: str
    pattern_hint: str
    explanation: str
    example: str


def load_fallacy_knowledge_base() -> List[FallacyEntry]:
    """
    加载逻辑谬误知识库
    返回常见逻辑谬误的结构化数据
    """
    fallacies = [
        FallacyEntry(
            name="错误类比 (False Analogy)",
            pattern_hint="将两个本质上不同的事物进行类比",
            explanation="错误类比是指将两个在关键方面不同的情况进行比较，并基于这种比较得出错误结论。",
            example="'禁止吸烟就像禁止呼吸一样荒谬' - 吸烟是可选行为，呼吸是生存必需，两者不可类比。"
        ),
        FallacyEntry(
            name="稻草人谬误 (Straw Man)",
            pattern_hint="歪曲对方观点，然后攻击被歪曲的观点",
            explanation="稻草人谬误是指故意曲解或夸大对方的论点，使其更容易被攻击，而不是直接回应对方的真实观点。",
            example="A: '我们应该提高最低工资。' B: '所以你想让所有企业破产？' - B 歪曲了 A 的观点。"
        ),
        FallacyEntry(
            name="诉诸情感 (Appeal to Emotion)",
            pattern_hint="用情感而非逻辑来支持论点",
            explanation="诉诸情感是指用强烈的情感（恐惧、同情、愤怒等）来替代逻辑论证，试图通过情感影响而非理性说服。",
            example="'如果你不支持这个政策，就是对孩子们的未来不负责任' - 使用情感压力而非逻辑论证。"
        ),
        FallacyEntry(
            name="非黑即白 (False Dilemma)",
            pattern_hint="将复杂问题简化为只有两个极端选项",
            explanation="非黑即白谬误是指错误地假设只有两种可能的选择，而实际上存在更多选项或中间立场。",
            example="'要么完全禁止AI，要么让AI毁灭人类' - 忽略了中间选项和渐进式监管。"
        ),
        FallacyEntry(
            name="诉诸权威 (Appeal to Authority)",
            pattern_hint="仅因为权威人士支持就认为观点正确",
            explanation="诉诸权威是指仅仅因为某个权威人士或机构支持某个观点，就认为该观点必然正确，而不考虑论证本身的质量。",
            example="'某位诺贝尔奖得主支持这个观点，所以它一定是正确的' - 忽略了论证本身。"
        ),
        FallacyEntry(
            name="因果混淆 (Post Hoc)",
            pattern_hint="将时间先后关系误认为因果关系",
            explanation="因果混淆是指错误地认为因为事件A发生在事件B之前，所以A导致了B，而没有考虑其他可能的解释。",
            example="'我昨天穿了红衣服，今天考试通过了，所以红衣服带来了好运' - 混淆了时间顺序和因果关系。"
        ),
        FallacyEntry(
            name="滑坡谬误 (Slippery Slope)",
            pattern_hint="假设一个小步骤会导致一系列极端后果",
            explanation="滑坡谬误是指假设采取某个行动会导致一系列不可避免的极端后果，而没有提供充分的证据证明这种连锁反应会发生。",
            example="'如果允许AI辅助医疗，下一步就是AI完全控制医疗，最终人类失去自主权' - 没有证据证明这种必然性。"
        ),
        FallacyEntry(
            name="人身攻击 (Ad Hominem)",
            pattern_hint="攻击提出论点的人而非论点本身",
            explanation="人身攻击是指通过攻击提出论点的人的性格、动机或其他个人特征来反驳其论点，而不是直接回应论点本身。",
            example="'你的观点不可信，因为你没有相关学历' - 攻击个人而非论证质量。"
        ),
        FallacyEntry(
            name="循环论证 (Circular Reasoning)",
            pattern_hint="用结论本身作为支持结论的前提",
            explanation="循环论证是指用需要证明的结论本身作为支持该结论的前提，实际上没有提供任何新的证据。",
            example="'AI是危险的，因为它可能造成伤害。为什么可能造成伤害？因为AI是危险的。' - 循环论证。"
        ),
        FallacyEntry(
            name="以偏概全 (Hasty Generalization)",
            pattern_hint="基于少量样本得出广泛结论",
            explanation="以偏概全是指基于不充分或有限的证据得出过于广泛的结论，忽略了可能存在的反例或更全面的数据。",
            example="'我认识的三个AI工程师都很聪明，所以所有AI工程师都很聪明' - 样本太小。"
        ),
    ]
    return fallacies


def detect_fallacies(text: str, speaker: str, kb: List[FallacyEntry], use_llm: bool = True) -> List[Dict[str, Any]]:
    """
    检测文本中的逻辑谬误
    
    Args:
        text: 待检测的文本
        speaker: 发言者 ("pro" 或 "con")
        kb: 逻辑谬误知识库
        use_llm: 是否使用 LLM 检测（False 时使用简单规则）
    
    Returns:
        检测到的谬误列表，每个元素包含：
        {speaker, quote, fallacy_type, explanation, better_version}
    """
    # 如果禁用 LLM，使用简单规则检测（提高性能）
    if not use_llm:
        # 简单规则：检查常见关键词
        detected = []
        text_lower = text.lower()
        
        # 检查错误类比
        if any(word in text_lower for word in ["就像", "如同", "相当于"]):
            if len(text) > 50:  # 避免误报
                detected.append({
                    "speaker": speaker,
                    "quote": text[:100] + "..." if len(text) > 100 else text,
                    "fallacy_type": "错误类比 (False Analogy)",
                    "explanation": "使用了类比，但可能忽略了关键差异",
                    "better_version": "应该明确指出相似点和不同点"
                })
        
        return detected
    
    from .llm_utils import ollama_generate
    
    # 构建检测提示
    kb_text = "\n".join([
        f"- {f.name}: {f.pattern_hint}\n  {f.explanation}\n  示例: {f.example}"
        for f in kb
    ])
    
    prompt = f"""你是一个严格的逻辑批判者。给定一段辩论发言文本，请从中找出所有可能的逻辑谬误。

逻辑谬误知识库：
{kb_text}

待分析文本（来自{speaker}方）：
{text}

要求：
1. 宁可多报也不要漏报。只要文本中存在稍微可疑的推理模式（如以偏概全、错误因果、稻草人、非黑即白、滑坡、诉诸情感、错误类比、人身攻击、诉诸权威、循环论证等），就将该片段标记为谬误。
2. 对每个检测到的谬误，给出：
   - quote: 原文中的具体句子或片段
   - fallacy_type: 谬误类型名称（使用知识库中的名称）
   - explanation: 为什么这是谬误（简短解释）
   - better_version: 如何改写更合理（提供改进版本）
3. 如果几乎没有问题，返回空的 fallacies 列表。

请以JSON格式输出，格式如下：
{{
  "fallacies": [
    {{
      "fallacy_type": "错误类比 (False Analogy)",
      "quote": "原文中的具体句子",
      "explanation": "为什么这是谬误",
      "better_version": "如何改写更好"
    }}
  ]
}}

如果没有发现谬误，返回 {{"fallacies": []}}。
只输出JSON，不要输出任何多余文字、解释或自然语言。"""

    try:
        # 尝试调用 LLM，如果超时则使用简单规则
        import requests
        try:
            response = ollama_generate(prompt)
        except (requests.exceptions.ReadTimeout, requests.exceptions.Timeout, TimeoutError) as e:
            print(f"[警告] LLM调用超时，使用简单规则检测")
            return detect_fallacies(text, speaker, kb, use_llm=False)
        except Exception as e:
            print(f"[警告] LLM调用出错: {e}，使用简单规则检测")
            return detect_fallacies(text, speaker, kb, use_llm=False)
        
        if not response:
            print(f"[警告] 无法获取LLM响应，使用简单规则检测")
            return detect_fallacies(text, speaker, kb, use_llm=False)
        
        # 尝试提取JSON
        import re
        # 尝试多种方式提取JSON
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            json_str = json_match.group(0)
            try:
                result = json.loads(json_str)
                fallacies = result.get("fallacies", [])
                # 验证每个谬误的结构
                valid_fallacies = []
                for f in fallacies:
                    if isinstance(f, dict) and all(key in f for key in ["quote", "fallacy_type", "explanation", "better_version"]):
                        f["speaker"] = speaker
                        valid_fallacies.append(f)
                return valid_fallacies
            except json.JSONDecodeError as e:
                print(f"检测谬误时JSON解析出错: {e}")
                print(f"原始响应片段: {response[:200]}...")
    except Exception as e:
        print(f"检测谬误时出错: {e}")
        import traceback
        traceback.print_exc()
    
    return []


def store_memory(state: Any, filepath: str = "logic_arena_memory.json") -> None:
    """
    存储对话与分析结果到本地文件
    
    Args:
        state: LogicArenaState 对象
        filepath: 存储路径
    """
    try:
        data = {
            "topic": state.topic,
            "debate_config": state.debate_config.dict(),
            "history": [h.dict() for h in state.history],
            "fallacy_report": {
                str(k): [f.__dict__ if hasattr(f, '__dict__') else f for f in v]
                for k, v in state.fallacy_report.items()
            },
            "scores": state.scores,
            "current_round": state.current_round,
            "phase": state.phase,
        }
        
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"存储记忆时出错: {e}")


def load_memory(filepath: str = "logic_arena_memory.json") -> Dict[str, Any]:
    """
    从本地文件加载对话与分析结果
    
    Args:
        filepath: 文件路径
    
    Returns:
        加载的数据字典
    """
    try:
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print(f"加载记忆时出错: {e}")
    return {}


def score_argument(text: str, criteria: Dict[str, float] = None, use_llm: bool = True) -> Dict[str, float]:
    """
    对论证质量进行评分
    
    Args:
        text: 待评分的论证文本
        criteria: 评分标准权重（可选）
        use_llm: 是否使用 LLM 评分（False 时使用简单规则）
    
    Returns:
        评分结果，包含：
        {"logic": x, "clarity": y, "evidence": z, "fallacy_penalty": k, "total": ...}
    """
    # 如果禁用 LLM，使用简单规则评分（提高性能）
    if not use_llm:
        # 简单规则：基于文本长度和关键词
        length_score = min(len(text) / 200, 1.0) * 10
        return {
            "logic": 6.0 + length_score * 0.2,
            "clarity": 6.0 + length_score * 0.2,
            "evidence": 5.0 + length_score * 0.3,
            "fallacy_penalty": 0.0,
            "total": 6.0 + length_score * 0.25
        }
    
    from .llm_utils import ollama_generate
    
    if criteria is None:
        criteria = {"logic": 0.4, "clarity": 0.3, "evidence": 0.3}
    
    prompt = f"""你是一位论证质量评估专家。请对以下论证进行评分（0-10分）。

论证文本：
{text}

请从以下维度评分：
1. 逻辑性 (logic): 论证的逻辑结构是否严密，推理是否合理
2. 清晰度 (clarity): 表达是否清晰，观点是否明确
3. 证据支持 (evidence): 是否有充分的证据或理由支持观点

请以JSON格式输出评分，格式如下：
{{
  "logic": 7.5,
  "clarity": 8.0,
  "evidence": 6.5,
  "fallacy_penalty": 1.0,
  "total": 7.0
}}

fallacy_penalty 表示因逻辑谬误而扣除的分数（0-2分）。
total 是综合得分（考虑权重和扣分）。
只输出JSON，不要其他文字。"""

    try:
        response = ollama_generate(prompt)
        import re
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            result = json.loads(json_match.group(0))
            # 确保所有字段都存在
            default_scores = {"logic": 5.0, "clarity": 5.0, "evidence": 5.0, "fallacy_penalty": 0.0, "total": 5.0}
            for key in default_scores:
                if key not in result:
                    result[key] = default_scores[key]
            return result
    except Exception as e:
        print(f"评分时出错: {e}")
    
    # 默认返回
    return {"logic": 5.0, "clarity": 5.0, "evidence": 5.0, "fallacy_penalty": 0.0, "total": 5.0}

