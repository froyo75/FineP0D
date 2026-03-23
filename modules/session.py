import random
import string

class Session:
    def __init__(self):
        self.session_key = self.gen_session_key()

    def gen_session_key(self) -> str:
        """Generate a session key"""
        prefix = 'P0D'
        key_length = 25
        allowed_chars = string.ascii_uppercase + string.digits
        generated = ''.join(random.choices(allowed_chars, k=key_length - len(prefix)))
        return prefix + generated

    def authenticate(self, session_key: str) -> bool:
        return session_key == self.session_key