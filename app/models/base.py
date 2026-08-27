from datetime import datetime
from app import db
from sqlalchemy.exc import SQLAlchemyError
import logging

logger = logging.getLogger(__name__)

class BaseModel(db.Model):
    """Abstract Base Model for all CareFlow entities."""
    __abstract__ = True
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def save(self, commit=True):
        """Saves the model instance to the database."""
        try:
            db.session.add(self)
            if commit:
                db.session.commit()
            return self
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"Error saving {self.__class__.__name__}: {str(e)}")
            raise e
            
    def delete(self, commit=True):
        """Deletes the model instance from the database."""
        try:
            db.session.delete(self)
            if commit:
                db.session.commit()
            return True
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"Error deleting {self.__class__.__name__}: {str(e)}")
            raise e

    def to_dict(self, exclude=None):
        """Converts model fields to a serializable dictionary."""
        if exclude is None:
            exclude = []
            
        data = {}
        for col in self.__table__.columns:
            if col.name in exclude:
                continue
            val = getattr(self, col.name)
            if isinstance(val, datetime):
                data[col.name] = val.isoformat()
            else:
                data[col.name] = val
        return data

    @classmethod
    def get_by_id(cls, entity_id):
        """Fetches an entity by its primary key ID."""
        return db.session.get(cls, entity_id)

    @classmethod
    def get_all(cls):
        """Fetches all records of the entity."""
        return db.session.query(cls).all()

    @classmethod
    def get_paginated(cls, page=1, per_page=20, query_filter=None, order_by=None):
        """Retrieves a paginated list of records with optional filtering and ordering."""
        query = db.session.query(cls)
        
        # Apply filters
        if query_filter is not None:
            query = query.filter(query_filter)
            
        # Apply ordering
        if order_by is not None:
            query = query.order_by(order_by)
        else:
            query = query.order_by(cls.id.desc())
            
        return query.paginate(page=page, per_page=per_page, error_out=False)
