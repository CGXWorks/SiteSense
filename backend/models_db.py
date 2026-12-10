"""SQLAlchemy ORM models for SiteSense."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from backend.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    location = Column(String, nullable=False)
    project_manager = Column(String, nullable=False)
    planned_start = Column(String, nullable=False)         # "YYYY-MM-DD"
    planned_completion = Column(String, nullable=False)    # "YYYY-MM-DD"
    actual_progress = Column(Float, nullable=False, default=0.0)
    planned_progress = Column(Float, nullable=False, default=0.0)
    total_workforce = Column(Integer, nullable=False, default=0)
    available_workforce = Column(Integer, nullable=False, default=0)
    equipment_availability = Column(Float, nullable=False, default=100.0)
    material_availability = Column(Float, nullable=False, default=100.0)
    weather_condition = Column(String, nullable=False, default="Good")
    budget = Column(Float, nullable=False, default=0.0)
    status = Column(String, nullable=False, default="Active")
    risk_level = Column(String, nullable=False, default="Medium")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    predictions = relationship("PredictionHistory", back_populates="project", cascade="all, delete-orphan")
    simulations = relationship("SimulationHistory", back_populates="project", cascade="all, delete-orphan")


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    predicted_delay_days = Column(Float, nullable=False)
    risk_category = Column(String, nullable=False)
    confidence = Column(String, nullable=False)
    shap_values_json = Column(Text, nullable=True)
    recommendations_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="predictions")


class SimulationHistory(Base):
    __tablename__ = "simulation_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    original_delay = Column(Float, nullable=False)
    simulated_delay = Column(Float, nullable=False)
    original_risk = Column(String, nullable=False)
    simulated_risk = Column(String, nullable=False)
    simulation_params_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="simulations")


class UploadedDataset(Base):
    __tablename__ = "uploaded_datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String, nullable=False)
    total_records = Column(Integer, nullable=False, default=0)
    imported_records = Column(Integer, nullable=False, default=0)
    rejected_records = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    records = relationship("ImportedRecord", back_populates="dataset", cascade="all, delete-orphan")


class ImportedRecord(Base):
    __tablename__ = "imported_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("uploaded_datasets.id"), nullable=False)
    project_name = Column(String, nullable=False)
    location = Column(String, nullable=True)
    planned_progress = Column(Float, nullable=True)
    actual_progress = Column(Float, nullable=True)
    workforce_total = Column(Integer, nullable=True)
    workforce_available = Column(Integer, nullable=True)
    equipment_availability = Column(Float, nullable=True)
    material_availability = Column(Float, nullable=True)
    weather_condition = Column(String, nullable=True)
    delay_days = Column(Float, nullable=True)
    imported_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("UploadedDataset", back_populates="records")
