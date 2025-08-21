from utils import generate_uuid
from exception import ContactNotFoundError
from ..models import Contact

class ContactService:
    """Orchestrates contact operations"""
    
    def __init__(self, contact_repository):
        self.contact_repo = contact_repository  # Depends on abstract port

    def get_contact_by_id(self, id: int) -> Contact:
        """Fetches a contact by its ID"""
        contact = self.contact_repo.get_by_id(id)
        if not contact:
            raise ContactNotFoundError(f"Contact with ID {id} not found")
        return contact