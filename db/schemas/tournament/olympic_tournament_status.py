from pydantic import BaseModel

class OlympicTournamentStatus(BaseModel):
    group_stage_finished: bool
    play_off_stage_finished: bool

    class Config:
        from_attributes = True