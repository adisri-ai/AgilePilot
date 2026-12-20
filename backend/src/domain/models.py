from typing import Literal
from pydantic import BaseModel, Field


class UserStory(BaseModel):
    id: str = Field(description="Short ID like US-1")
    title: str
    description: str = Field(description="As a <role>, I want <goal>, so that <benefit>.")
    acceptance_criteria: list[str] = Field(default_factory=list)


class DraftStoriesOutput(BaseModel):
    stories: list[UserStory]


class ReviewFinding(BaseModel):
    story_id: str
    role: Literal["QA", "Security", "UX"]
    severity: Literal["low", "medium", "high"]
    comment: str
    suggested_criterion: str


class ReviewOutput(BaseModel):
    findings: list[ReviewFinding]


class PokerVote(BaseModel):
    story_id: str
    role: Literal["Backend", "Frontend", "DevOps"]
    points: Literal[1, 2, 3, 5, 8, 13]
    reasoning: str


class PokerVotesOutput(BaseModel):
    votes: list[PokerVote]


class RefinedStorySummary(BaseModel):
    story: UserStory
    findings: list[ReviewFinding]
    votes: list[PokerVote]
    final_points: int
    needs_spike: bool