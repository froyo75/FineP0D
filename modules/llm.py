from modules.axolotl import Axolotl
from utils.logger import get_logger

llm_logger = get_logger("LLM")

SUPPORTED_FRAMEWORKS = {"axolotl": Axolotl}

class LLM:
    def __init__(self, framework: str, **kwargs):
        self.framework = (framework).lower().strip()
        self.backend = self._init_backend(**kwargs)

    def _init_backend(self, **kwargs):
        """Initialize backend"""
        backend_cls = SUPPORTED_FRAMEWORKS.get(self.framework)
        if backend_cls is None:
            llm_logger.error(f"Unsupported LLM framework: {self.framework}")
            raise ValueError(f"Unsupported LLM framework: {self.framework}")
        return backend_cls(**kwargs)