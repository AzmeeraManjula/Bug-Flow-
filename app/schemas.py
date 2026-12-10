from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

STATUSES = ["Open", "In Progress", "Testing", "Resolved", "Closed"]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
PRIORITIES = ["P1", "P2", "P3", "P4"]
TYPES = ["Bug", "Feature Request", "Enhancement", "Support Ticket", "Technical Debt"]
ROLES = ["ADMIN", "MANAGER", "DEVELOPER", "TESTER"]
RUN_STATUSES = ["success", "failure", "running", "queued", "cancelled"]

def _one_of(value, allowed, label):
    if value not in allowed:
        raise ValueError(f"{label} must be one of: {', '.join(allowed)}")
    return value

class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    email: str
    password: str = Field(min_length=8)
    role: str = "TESTER"

class LoginIn(BaseModel):
    username: str
    password: str

class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    description: str = ""

class IssueIn(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = ""
    issue_type: str = "Bug"
    severity: str = "Medium"
    priority: str = "P2"
    status: str = "Open"
    module: str = "Backend"
    project_id: Optional[int] = None
    sprint_id: Optional[int] = None
    story_points: int = Field(default=0, ge=0, le=100)
    assignee: str = ""

    @field_validator("issue_type")
    @classmethod
    def _t(cls, v): return _one_of(v, TYPES, "issue_type")
    @field_validator("severity")
    @classmethod
    def _s(cls, v): return _one_of(v, SEVERITIES, "severity")
    @field_validator("priority")
    @classmethod
    def _p(cls, v): return _one_of(v, PRIORITIES, "priority")
    @field_validator("status")
    @classmethod
    def _st(cls, v): return _one_of(v, STATUSES, "status")

class IssueOut(IssueIn):
    id: int
    reporter: str
    github_commit: str
    created_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

class CommitLinkIn(BaseModel):
    commit_sha: str = Field(min_length=7, max_length=40)

class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)

class SprintIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    goal: str = ""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    project_id: Optional[int] = None

class AssignIn(BaseModel):
    issue_ids: list[int] = Field(min_length=1)
    sprint_id: Optional[int] = None

class RoleIn(BaseModel):
    role: str

    @field_validator("role")
    @classmethod
    def _r(cls, v): return _one_of(v.upper(), ROLES, "role")

class RunIn(BaseModel):
    name: str = "BugFlow CI"
    branch: str = "main"
    commit_sha: str = ""
    status: str = "success"
    url: str = ""
    duration_seconds: Optional[int] = Field(default=None, ge=0)

    @field_validator("status")
    @classmethod
    def _rs(cls, v): return _one_of(v, RUN_STATUSES, "status")
