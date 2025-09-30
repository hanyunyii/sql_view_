"""分析记录数据模型"""
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from backend.core.database import Base
import enum


class AnalysisStatus(str, enum.Enum):
    """分析状态枚举"""
    pending = "pending"
    analyzing = "analyzing"
    completed = "completed"
    failed = "failed"


class Analysis(Base):
    """分析记录表模型"""
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    original_sql_filename = Column(String(255), nullable=False)
    original_sql_path = Column(String(500), nullable=False)
    parsed_json_path = Column(String(500), nullable=False)
    generated_html_path = Column(String(500), nullable=False)
    table_count = Column(Integer, default=0, nullable=True)
    field_count = Column(Integer, default=0, nullable=True)
    relationship_count = Column(Integer, default=0, nullable=True)
    status = Column(
        Enum(AnalysisStatus),
        default=AnalysisStatus.pending,
        nullable=False,
        index=True
    )
    error_message = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False, index=True)
    completed_at = Column(TIMESTAMP, nullable=True)

    # 关系
    project = relationship("Project", back_populates="analyses")