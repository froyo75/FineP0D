from utils.logger import get_logger
from utils.config import LOG_DIR_PATH, CONFIG_FILE_PATH
from utils.helpers import load_json_config
from pathlib import Path
from modules.llm import SUPPORTED_FRAMEWORKS

logs_logger = get_logger("Logs")

async def handle_log(action: str):
    """Handle log actions"""
    data = None
    if action == "download":
        log = Log()
        success, message, log_filepath  = await log.download()
        data = {"log_filepath": log_filepath}
    elif action == "reset":
        log = Log()
        success, message = await log.reset()
            
    if data is not None:
        return {"success": success, "message": message, "data": data}
    else:
        return {"success": success, "message": message}

class Log:
    def __init__(self):
        self.config = load_json_config(CONFIG_FILE_PATH)
        self.framework = self.config.get("framework")
    
    def _check_framework_log(self) -> tuple[bool, str, str]:
        """Check framework log"""
        if self.framework not in SUPPORTED_FRAMEWORKS.keys():
            logs_logger.error(f"Unsupported framework: {self.framework}")
            return False, "Unsupported framework"
        log_filename = f"{self.framework}.log"
        log_filepath = f"{LOG_DIR_PATH}/{log_filename}"
        if not Path(log_filepath).exists():
            logs_logger.error(f"Logs not found: {log_filename}")
            return False, None, None
        logs_logger.info(f"Logs found: {log_filename}")
        return True, log_filename, log_filepath

    async def download(self) -> tuple[bool, str, str]:
        """Prepare log for download"""
        try:    
            success, log_filename, log_filepath = self._check_framework_log()
            if not success:
                return False, "Logs not ready for download", None
            logs_logger.info(f"Logs ready for download: {log_filename}")
            return True, "Logs ready for download", log_filepath
        except Exception as e:
            logs_logger.error(f"Error preparing download for logs: {str(e)}")
            return False, "Error preparing download for logs", None
    
    async def reset(self) -> tuple[bool, str]:
        """Reset log"""
        try:
            success, log_filename, log_filepath = self._check_framework_log()
            if not success:
                return False, "Logs not ready for reset"
            Path(log_filepath).write_text("")
            logs_logger.info(f"Logs reset successfully: {log_filename}")
            return True, "Logs reset successfully"
        except Exception as e:
            logs_logger.error(f"Error resetting logs: {str(e)}")
            return False, "Error resetting logs"