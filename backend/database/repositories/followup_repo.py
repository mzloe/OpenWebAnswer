"""
Followup Questions Repository
==============================
CRUD operations for FollowupQuestion model.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import logging

from backend.database.models import FollowupQuestion, Query

logger = logging.getLogger(__name__)


class FollowupRepository:
    """Repository for followup question management."""
    
    def __init__(self, session: Session):
        """Initialize with SQLAlchemy session."""
        self.session = session
    
    def create_followup(
        self,
        query_id: int,
        followup_text: str,
        relevance_score: float = 0.5
    ) -> FollowupQuestion:
        """
        Create a followup question for a query.
        
        Args:
            query_id: ID of parent query
            followup_text: Text of followup question
            relevance_score: Relevance score 0.0-1.0
        
        Returns:
            FollowupQuestion: Created followup
        
        Raises:
            ValueError: If query not found or text empty
        """
        if not followup_text or len(followup_text.strip()) == 0:
            raise ValueError("Followup text cannot be empty")
        
        # Verify query exists
        query = self.session.query(Query).filter(
            Query.id == query_id
        ).first()
        
        if not query:
            raise ValueError(f"Query {query_id} not found")
        
        followup = FollowupQuestion(
            query_id=query_id,
            followup_text=followup_text,
            relevance_score=max(0.0, min(1.0, relevance_score)),
        )
        
        try:
            self.session.add(followup)
            self.session.commit()
            logger.info(f"Followup created: {followup.id} (query={query_id})")
            return followup
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error creating followup: {e}")
            raise
    
    def get_followups_by_query(self, query_id: int) -> List[FollowupQuestion]:
        """
        Get all followup questions for a query.
        
        Args:
            query_id: Query ID
        
        Returns:
            List of followup questions
        """
        try:
            followups = self.session.query(FollowupQuestion).filter(
                FollowupQuestion.query_id == query_id
            ).order_by(
                desc(FollowupQuestion.relevance_score)
            ).all()
            
            return followups
        except Exception as e:
            logger.error(f"Error getting followups for query {query_id}: {e}")
            return []
    
    def get_followup_by_id(self, followup_id: int) -> Optional[FollowupQuestion]:
        """
        Get followup by ID.
        
        Args:
            followup_id: Followup ID
        
        Returns:
            FollowupQuestion or None if not found
        """
        try:
            followup = self.session.query(FollowupQuestion).filter(
                FollowupQuestion.id == followup_id
            ).first()
            
            return followup
        except Exception as e:
            logger.error(f"Error getting followup {followup_id}: {e}")
            return None
    
    def update_user_clicked(self, followup_id: int, clicked: bool) -> bool:
        """
        Update whether user clicked on a followup question.
        
        Args:
            followup_id: Followup ID
            clicked: Whether user clicked
        
        Returns:
            True if successful, False otherwise
        """
        try:
            followup = self.session.query(FollowupQuestion).filter(
                FollowupQuestion.id == followup_id
            ).first()
            
            if not followup:
                logger.warning(f"Followup not found: {followup_id}")
                return False
            
            followup.user_clicked = clicked
            self.session.commit()
            
            logger.info(f"Updated followup {followup_id} user_clicked to {clicked}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating user_clicked: {e}")
            return False
    
    def get_clicked_followups(self, limit: int = 100) -> List[FollowupQuestion]:
        """
        Get followup questions that users clicked on.
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of clicked followups
        """
        try:
            followups = self.session.query(FollowupQuestion).filter(
                FollowupQuestion.user_clicked == True
            ).order_by(
                desc(FollowupQuestion.id)
            ).limit(limit).all()
            
            return followups
        except Exception as e:
            logger.error(f"Error getting clicked followups: {e}")
            return []
    
    def delete_followups_by_query(self, query_id: int) -> int:
        """
        Delete all followup questions for a query.
        
        Args:
            query_id: Query ID
        
        Returns:
            Number of followups deleted
        """
        try:
            followups = self.session.query(FollowupQuestion).filter(
                FollowupQuestion.query_id == query_id
            ).all()
            
            count = len(followups)
            for followup in followups:
                self.session.delete(followup)
            
            self.session.commit()
            logger.info(f"Deleted {count} followups for query {query_id}")
            return count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting followups: {e}")
            return 0
    
    def delete_followup(self, followup_id: int) -> bool:
        """
        Delete a single followup question.
        
        Args:
            followup_id: Followup ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            followup = self.session.query(FollowupQuestion).filter(
                FollowupQuestion.id == followup_id
            ).first()
            
            if not followup:
                logger.warning(f"Followup not found: {followup_id}")
                return False
            
            self.session.delete(followup)
            self.session.commit()
            
            logger.info(f"Deleted followup: {followup_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting followup {followup_id}: {e}")
            return False
    
    def count_followups(self) -> int:
        """Count total followup questions."""
        try:
            return self.session.query(FollowupQuestion).count()
        except Exception as e:
            logger.error(f"Error counting followups: {e}")
            return 0
    
    def get_popular_followups(self, limit: int = 10) -> List[FollowupQuestion]:
        """
        Get most popular followup questions (most clicked).
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of popular followups
        """
        try:
            # For now, just return highest relevance score
            # In future, could weight by click count
            followups = self.session.query(FollowupQuestion).order_by(
                desc(FollowupQuestion.relevance_score)
            ).limit(limit).all()
            
            return followups
        except Exception as e:
            logger.error(f"Error getting popular followups: {e}")
            return []
