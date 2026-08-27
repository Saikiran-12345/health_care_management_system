import logging
from app import db
from sqlalchemy.exc import SQLAlchemyError

class BaseService:
    """Base Service containing common database utilities and logging configurations."""
    
    def __init__(self, logger_name=None):
        self.db = db
        self.session = db.session
        self.logger = logging.getLogger(logger_name or self.__class__.__name__)

    def commit(self):
        """Attempts to commit the current transaction, rolling back on failure."""
        try:
            self.session.commit()
            return True
        except SQLAlchemyError as e:
            self.session.rollback()
            self.logger.error(f"Database commit error: {str(e)}")
            raise e

    def rollback(self):
        """Rolls back the current database session transaction."""
        self.session.rollback()

    def add(self, entity):
        """Adds a database model instance to the session."""
        self.session.add(entity)
        return entity

    def delete(self, entity):
        """Removes a model instance from the database."""
        try:
            self.session.delete(entity)
            self.session.commit()
            return True
        except SQLAlchemyError as e:
            self.session.rollback()
            self.logger.error(f"Database delete error: {str(e)}")
            raise e

    def refresh(self, entity):
        """Refreshes the attributes of a model instance from the database."""
        self.session.refresh(entity)
        return entity
