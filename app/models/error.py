from sqlmodel import SQLModel


class ErrorMessage(SQLModel):
    detail: str
