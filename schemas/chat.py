from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "model", "assistant", "system"] = Field(
        default="user",
        description="Role of the message author. Note: 'assistant' is mapped to 'model' for Gemini."
    )
    content: str = Field(..., description="Text content of the message.")
    files: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Optional list of attached files (drawings, PDFs, 3D STEP models, images)."
    )


class ChatResponse(BaseModel):
    text: str = Field(..., description="The complete generated text response.")
    model: str = Field(..., description="The model used for generation.")
    finish_reason: Optional[str] = Field(default=None, description="Reason the generation finished.")
    latency_ms: float = Field(..., description="Round-trip request latency in milliseconds.")
    instance: str = Field(..., description="Current running instance (PIPL or NDCS).")
    input_tokens: int = Field(default=0, description="Total input tokens consumed across tool rounds.")
    output_tokens: int = Field(default=0, description="Total output tokens generated across tool rounds.")
    total_tokens: int = Field(default=0, description="Total tokens consumed (input + output).")
    tool_calls_count: int = Field(default=0, description="Number of tool invocations executed in this turn.")
    tool_names: List[str] = Field(default_factory=list, description="Names of tools invoked during this turn.")

