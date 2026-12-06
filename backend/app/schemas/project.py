from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProjectFileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    file_path: str
    content: str
    language: str
    is_entrypoint: bool
    created_at: datetime
    updated_at: datetime

class ProjectFileUpdate(BaseModel):
    content: str

class HardwareComponent(BaseModel):
    component: str
    quantity: int = 1
    role: str

class WiringConnection(BaseModel):
    from_pin: str
    to_pin: str
    connection_type: str

class ProjectGenerateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=10)
    category: str = "Backend"  # Web, Mobile, AI/ML, Embedded, IoT, Cloud, DevOps, Full Stack
    difficulty: str = "Intermediate"
    target_skills: List[str] = []
    is_iot: bool = False
    hardware_target: Optional[str] = None  # ESP32, Arduino, STM32, Raspberry Pi

class ProjectValidationReport(BaseModel):
    structure_valid: bool
    imports_valid: bool
    dependencies_valid: bool
    configuration_valid: bool
    secrets_detected: int
    status: str  # VALIDATED, WARNING, FAILED
    errors: List[str] = []
    warnings: List[str] = []

class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    slug: str
    tagline: Optional[str] = None
    description: str
    category: str
    difficulty: str
    estimated_hours: int
    tech_stack: List[str] = []
    architecture_overview: Optional[str] = None
    features: List[str] = []
    is_iot: bool = False
    hardware_components: Optional[List[Dict[str, Any]]] = []
    pin_configuration: Optional[List[Dict[str, Any]]] = []
    wiring_table: Optional[List[Dict[str, Any]]] = []
    circuit_diagram_ascii: Optional[str] = None
    simulation_notes: Optional[str] = None
    resume_bullets: List[str] = []
    interview_talking_points: List[str] = []
    interview_qa: List[Dict[str, Any]] = []
    validation_status: str
    validation_report: Optional[Dict[str, Any]] = {}
    created_at: datetime
    updated_at: datetime
    files: List[ProjectFileOut] = []

class ProjectLibraryItem(BaseModel):
    id: str
    title: str
    category: str
    difficulty: str
    estimated_hours: int
    tech_stack: List[str]
    description: str
    resume_value: str
    interview_value: str
    is_iot: bool = False
