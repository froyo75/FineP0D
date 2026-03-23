import subprocess
import os
import signal
from utils.logger import get_logger
from utils.config import LOG_DIR_PATH

process_logger = get_logger("Process")

class ManageProcess:
    def __init__(self, env: dict, cmd: list, log_filename: str):
        self.env = env
        self.cmd = cmd
        self.proc = None
        self.log_filename = log_filename

    def start(self) -> bool:
        try:
            log_file = open(f"{LOG_DIR_PATH}/{self.log_filename}", "a", buffering=1)
            self.proc = subprocess.Popen(
                self.cmd,
                env=self.env,
                start_new_session=True,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                encoding='utf-8',
            )
            process_logger.info(f"Process started with PID {self.proc.pid}")
            return True
        except Exception as e:
            process_logger.error(f"Error starting or finishing process: {e}")
            return False

    def stop(self, pid: int) -> bool:
        try:
            os.killpg(pid, signal.SIGINT)
            process_logger.info(f"Process stopped with PID {pid}")
            return True
        except Exception as e:
            process_logger.error(f"Error stopping process: {e}")
            return False