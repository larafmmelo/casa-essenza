from pydantic import BaseModel, ConfigDict


class BrewStepPublic(BaseModel):
    name: str
    seconds: int
    water_ml: int


class BrewRecipePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    method: str
    coffee_grams: int
    water_ml: int
    steps: list[BrewStepPublic]


class PlaylistTrackPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    artist: str
    occasion: str | None
    product_id: int | None
    external_url: str | None
    is_demonstration: bool
