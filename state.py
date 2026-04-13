"""
LogicArena 状态定义
"""
from typing import Annotated, List, Dict, Literal, Optional
from pydantic import BaseModel, Field
from operator import add


class DebateConfig(BaseModel):
    """辩论配置"""
    rounds: int = 2
    max_tokens: int = 500
    stance_pro: str = ""
    stance_con: str = ""
    level: Literal["初级", "进阶", "专家"] = "进阶"


class HistoryEntry(BaseModel):
    """历史记录条目"""
    round: int
    speaker: str  # "pro" | "con"
    content: str


class FallacyMatch(BaseModel):
    """逻辑谬误匹配"""
    speaker: str
    quote: str
    fallacy_type: str
    explanation: str
    better_version: str


class QuizQuestion(BaseModel):
    """练习题"""
    question: str
    options: List[str]
    correct_answer: int
    explanation: str


class ArgumentScore(BaseModel):
    """论证评分"""
    logic: float = 5.0
    clarity: float = 5.0
    evidence: float = 5.0
    fallacy_penalty: float = 0.0
    total: float = 5.0


class LogicArenaState(BaseModel):
    """LogicArena 主状态"""
    topic: str = ""
    debate_config: DebateConfig = Field(default_factory=DebateConfig)
    history: Annotated[List[HistoryEntry], add] = Field(default_factory=list)
    fallacy_report: Dict[int, List[FallacyMatch]] = Field(default_factory=dict)
    scores: Dict[int, Dict[str, ArgumentScore]] = Field(default_factory=dict)
    user_quizzes: Dict[int, List[QuizQuestion]] = Field(default_factory=dict)
    current_round: int = 0
    phase: Literal["init", "debate", "analysis", "quiz", "end"] = "init"
    
    class Config:
        arbitrary_types_allowed = True

