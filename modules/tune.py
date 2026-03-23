from pathlib import Path
from dataclasses import dataclass
from modules.llm import LLM
from modules.resource_base import ResourceBase
from utils.config import TUNE_DIR_PATH, MODEL_DIR_PATH, TUNE_DATASET_PREPARED_DIR_NAME
from utils.helpers import create_dir, delete_dir
from datetime import datetime
import uuid
from utils.logger import get_logger

tune_logger = get_logger("Tune")

from fastapi import UploadFile
from typing import Any

async def handle_tune(name: str, action: str, dataset: str = None, options: str = None, file_content: Any = None):
    """Handle tune actions"""
    data = None
    if action == "download":
        model = Tune(name)
        success, message, config_path  = await model.download()
        data = {"config_path": config_path}
    elif action == "upload":
        tune = Tune(name)
        success, message = await tune.upload(file_content, False)
    elif action == "delete":
        tune = Tune(name)
        success, message = await tune.remove()
    elif action == "list":
        success, message, configs = get_tune_files(None)
        data = {"configs": configs}
    elif action == "start":
        tune = Tune(name)
        success, message = await tune.start(dataset, options)
    elif action == "resume":
        tune = Tune(name)
        success, message = await tune.resume(options)
    elif action == "stop":
        tune = Tune(name)
        success, message = await tune.stop()
    elif action == "status":
        tune = Tune(name)
        success, message, config_name = await tune.status()
        data = {"config_name": config_name}
    else:
        success = False
        message = f"Invalid action: {action}"

    if data is not None:
        return {"success": success, "message": message, "data": data}
    else:
        return {"success": success, "message": message}

def get_tune_files(search_item: str) -> tuple[bool, str, list]:
    """Get all tunes, optionally stopping search if search_item is found"""
    files = []
    tune_state_extensions = [".json"]
    for path in Path(TUNE_DIR_PATH).iterdir():
        if path.is_file() and path.suffix not in tune_state_extensions:
            filename = str(path.relative_to(Path(TUNE_DIR_PATH)))
            files.append(filename)
            if search_item is not None and filename == search_item:
                return True, "Found search item", [filename]
    if search_item is not None:
        return False, "Item not found", []
    return True, "Listed successfully", files

class Tune(ResourceBase):
    def __init__(self, tune_name: str):
        super().__init__(tune_name, TUNE_DIR_PATH)
        self.config = self.initialize_config()

    async def download(self) -> tuple[bool, str, str]:
        """Prepare tune config for download"""
        try:
            exists, message, files = get_tune_files(self.resource_name)
            if not exists:
                return False, message, None
            config_path = f"{TUNE_DIR_PATH}/{self.resource_name}"
            if not Path(config_path).exists():
                tune_logger.error(f"Tune config not found: {self.resource_name}")
                return False, f"Tune config not found", None
            return True, "Tune config ready for download", config_path
        except Exception as e:
            tune_logger.error(f"Error downloading tune: {str(e)}")
            return False, "Error downloading tune", None

    async def upload(self, file_content: bytes | UploadFile, create_folder: bool) -> tuple[bool, str]:
        """Upload a tune config file"""
        try:
            success = await super().upload(file_content, create_folder)
            if not success:
                tune_logger.error(f"Failed to upload tune: {self.resource_name}")
                return False, f"Failed to upload tune"
            tune_logger.info(f"Tune uploaded successfully: {self.resource_name}")
            return True, f"Tune uploaded successfully"
        except Exception as e:
            tune_logger.error(f"Error uploading tune: {str(e)}")
            return False, f"Error uploading tune"

    async def start(self, dataset: str, options: str) -> tuple[bool, str]:
        """Start a new training"""
        try:
            exists, message, files = get_tune_files(self.resource_name)
            start_success = False
            if not exists:
                tune_logger.error(f"Tune config not found: {self.resource_name}")
                return False, message
            config_path = f"{TUNE_DIR_PATH}/{self.resource_name}"
            output_folder = f"{MODEL_DIR_PATH}/{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}"
            preprocess_folder = f"{output_folder}/{TUNE_DATASET_PREPARED_DIR_NAME}"
            llm = LLM(self.config.get("framework"), mode="tune", hf_api_key=self.config.get("hf_api_key"), wandb_entity=self.config.get("wandb_entity"), wandb_api_key=self.config.get("wandb_api_key"), dataset_name=dataset, output_folder=output_folder, config_path=config_path, options=options)
            if llm.backend.status() == "running":
                return False, "Tune is already running"
            if not create_dir(str(output_folder)) or not create_dir(str(preprocess_folder)):
                tune_logger.error(f"Failed to start tune: {self.resource_name}")
                return False, f"Failed to start new tune"
            start_success = llm.backend.start(load_state=False)
            if not start_success:
                tune_logger.error(f"Failed to start tune: {self.resource_name}")
                return False, f"Failed to start tune"
            tune_logger.info(f"Tune started successfully: {self.resource_name}")
            return True, f"Tune started successfully"
        except Exception as e:
            tune_logger.error(f"Error starting tune {self.resource_name}: {str(e)}")
            return False, f"Error starting tune: {self.resource_name}"
        finally:
            if not start_success:
                delete_dir(output_folder, True)

    async def resume(self, options: str) -> tuple[bool, str]:
        """Resume current training"""
        try:
            llm = LLM(self.config.get("framework"), mode="resume", hf_api_key=self.config.get("hf_api_key"), wandb_entity=self.config.get("wandb_entity"), wandb_api_key=self.config.get("wandb_api_key"), options=options)
            if llm.backend.status() == "running":
                return False, "Tune is already running"
            if not llm.backend.start(load_state=True):
                tune_logger.error(f"Failed to resume tune")
                return False, f"Failed to resume tune"
            tune_logger.info(f"Tune resumed successfully")
            return True, f"Tune resumed successfully"
        except Exception as e:
            tune_logger.error(f"Error resuming tune: {str(e)}")
            return False, f"Error resuming tune"

    async def stop(self) -> tuple[bool, str]:
        """Stop current training"""
        try:
            llm = LLM(self.config.get("framework"), mode="tune")
            if not llm.backend.stop():
                tune_logger.error(f"Failed to stop tune")
                return False, f"Failed to stop tune"
            tune_logger.info(f"Tune stopped successfully")
            return True, f"Tune stopped successfully"
        except Exception as e:
            tune_logger.error(f"Error stopping tune: {str(e)}")
            return False, f"Error stopping tune"
    
    async def status(self) -> tuple[bool, str, str]:
        """Get the status of the current training"""
        try:
            llm = LLM(self.config.get("framework"), mode="tune")
            status, config_filename = llm.backend.status()
            return True, status, config_filename
        except Exception as e:
            tune_logger.error(f"Error getting status of tune: {str(e)}")
            return False, f"Error getting status of tune", None

    async def remove(self) -> tuple[bool, str]:
        """Remove a tune config file"""
        try:
            success = super().remove()
            if not success:
                tune_logger.error(f"Failed to remove tune: {self.resource_name}")
                return False, f"Failed to remove tune"
            tune_logger.info(f"Tune removed successfully: {self.resource_name}")
            return True, f"Tune removed successfully"
        except Exception as e:
            tune_logger.error(f"Error removing tune: {str(e)}")

    