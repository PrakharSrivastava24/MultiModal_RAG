from database import engine
from databasemodels import Base
Base.metadata.create_all(bind=engine)