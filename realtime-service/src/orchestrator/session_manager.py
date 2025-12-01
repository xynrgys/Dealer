"""
Updated Session Manager with Call Orchestrator Integration
"""

from typing import Dict, Optional
import logging
from datetime import datetime
from src.orchestrator.call_orchestrator import CallOrchestrator

logger = logging.getLogger(__name__)


class CallSession:
    """Represents a single call session with orchestrator"""
    
    def __init__(self, call_id: str, config: dict):
        self.call_id = call_id
        self.config = config
        self.created_at = datetime.now()
        self.state = "initializing"
        
        # Create orchestrator
        self.orchestrator = CallOrchestrator(call_id, config)
        
        logger.info(f"Call session created: {call_id}")
    
    def get_duration(self) -> float:
        """Get call duration in seconds"""
        return (datetime.now() - self.created_at).total_seconds()
    
    def get_metrics(self) -> dict:
        """Get call metrics from orchestrator"""
        return self.orchestrator.get_metrics()
    
    async def cleanup(self):
        """Cleanup session resources"""
        await self.orchestrator.cleanup()


class SessionManager:
    """Manages all active call sessions"""
    
    def __init__(self):
        self.sessions: Dict[str, CallSession] = {}
        logger.info("SessionManager initialized")
    
    async def create_session(self, call_id: str, config: dict) -> CallSession:
        """Create a new call session"""
        if call_id in self.sessions:
            logger.warning(f"Session {call_id} already exists, replacing")
            await self.remove_session(call_id)
        
        session = CallSession(call_id, config)
        self.sessions[call_id] = session
        
        logger.info(f"Created session: {call_id}")
        return session
    
    def get_session(self, call_id: str) -> Optional[CallSession]:
        """Get an existing session"""
        return self.sessions.get(call_id)
    
    async def remove_session(self, call_id: str):
        """Remove a session"""
        if call_id in self.sessions:
            session = self.sessions.pop(call_id)
            await session.cleanup()
            logger.info(f"Removed session: {call_id} (duration: {session.get_duration():.2f}s)")
        else:
            logger.warning(f"Attempted to remove non-existent session: {call_id}")
    
    def get_active_call_count(self) -> int:
        """Get number of active calls"""
        return len(self.sessions)
    
    def get_all_sessions(self) -> Dict[str, CallSession]:
        """Get all active sessions"""
        return self.sessions
