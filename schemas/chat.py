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


class ChatRequest(BaseModel):
    prompt: Optional[str] = Field(
        default=None,
        description="Single prompt message (convenience for simple one-off questions)."
    )
    messages: Optional[List[ChatMessage]] = Field(
        default=None,
        description="Multi-turn conversation history."
    )
    system_instruction: Optional[str] = Field(
        default=None,
        description="Custom system prompt to guide the AI's behavior and persona."
    )
    model: Optional[str] = Field(
        default=None,
        description="Optional Bedrock inference profile override (e.g. apac.amazon.nova-pro-v1:0 or global.anthropic.claude-sonnet-4-6)."
    )
    provider_mode: Optional[Literal["auto", "fast", "engineering", "bedrock"]] = Field(
        default=None,
        description="Optional routing tier: 'auto', 'fast', 'engineering', or 'bedrock'."
    )
    temperature: Optional[float] = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for creativity vs precision."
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


class StreamChunk(BaseModel):
    text: str = Field(..., description="Incremental word-by-word text chunk.")
    done: bool = Field(default=False, description="True when generation is complete.")
    error: Optional[str] = Field(default=None, description="Error message if generation failed.")
