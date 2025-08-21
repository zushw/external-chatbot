def generate_uuid() -> str:
    """Generates a UUID for the message"""
    import uuid
    return str(uuid.uuid4())