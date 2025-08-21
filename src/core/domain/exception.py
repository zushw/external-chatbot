class DomainException(Exception):
    """Base exception for domain errors"""
    pass

class ContactNotFoundError(DomainException):
    """Raised when referenced contact doesn't exist"""
    pass