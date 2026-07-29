from pydantic import BaseModel, Field
from typing import Optional, Any
from bson import ObjectId


# ─── Fix for MongoDB ObjectId serialization ───────────────────────────────────
class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler: Any):
        from pydantic_core import core_schema
        return core_schema.no_info_plain_validator_function(
            cls.validate,
            serialization=core_schema.to_string_ser_schema(),
        )


# ─── User Model ───────────────────────────────────────────────────────────────
class User(BaseModel):
    name: str
    mobile: str
    age: int
    model_config = {"arbitrary_types_allowed": True}


class UserInDB(User):
    """User as stored in MongoDB (has _id field)"""
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    model_config = {
        "arbitrary_types_allowed": True,
        "populate_by_name": True,
        "json_encoders": {ObjectId: str},
    }

    def to_dict(self) -> dict:
        """Safe dict for API responses — converts ObjectId to str"""
        data = self.model_dump(by_alias=False)
        if data.get("id"):
            data["id"] = str(data["id"])
        return data


# ─── WhatsApp Message Model ───────────────────────────────────────────────────
class WhatsAppMessage(BaseModel):
    body: str = Field(..., alias="Body")
    from_number: str = Field(..., alias="From")
    media_url: Optional[str] = Field(default=None, alias="MediaUrl0")
    num_media: str = Field(default="0", alias="NumMedia")
    model_config = {"populate_by_name": True}


# ─── AI Response Model ────────────────────────────────────────────────────────
class FarmerQuery(BaseModel):
    message: str
    farmer_mobile: Optional[str] = None
    image_url: Optional[str] = None


class AIResponse(BaseModel):
    response: str
    query_type: str  # "disease", "market_price", "general", "greeting"
