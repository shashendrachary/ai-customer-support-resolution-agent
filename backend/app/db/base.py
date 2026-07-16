from sqlmodel import SQLModel


class BaseSQLModel(SQLModel):
    """Base class for future SQLModel models.

    Domain models should inherit from this class when they are introduced.
    This foundation intentionally defines no business tables.
    """


metadata = SQLModel.metadata
