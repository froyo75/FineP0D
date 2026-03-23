from utils.config import MODEL_DIR_PATH
from modules.resource_base import ResourceBase
from utils.logger import get_logger
from modules.llm import LLM
from pathlib import Path
from utils.helpers import unarchive_file, delete_dir, delete_file, get_dir_size
from datetime import datetime
from fastapi import UploadFile
from typing import Any

model_logger = get_logger("Model")
valid_modes = ["inference", "evaluate"]

async def handle_model(name: str, action: str, mode: str, lora: bool = False, options: str = None, file_content: Any = None):
    """Handle model actions"""
    data = None
    if action == "download":
        model = Model(name)
        success, message, archive_path  = await model.download()
        data = {"archive_path": archive_path}
    elif action == "upload":
        model = Model(name)
        success, message = await model.upload(file_content, False)
    elif action == "delete":
        model = Model(name)
        success, message = await model.remove()
    elif action == "start":
        model = Model(name)
        success, message = await model.start(mode, lora, options)
    elif action == "stop":
        model = Model(name)
        success, message = await model.stop(mode)
    elif action == "status":
        model = Model(name)
        success, message, config_name = await model.status()
        data = {"config_name": config_name}
    elif action == "list":
        success, message, models = get_model_folders(None)
        data = {"models": models}
    
    if data is not None:
        return {"success": success, "message": message, "data": data}
    else:
        return {"success": success, "message": message}

def get_model_folders(search_item: str) -> tuple[bool, str, list]:
    """Get all model folders, optionally stopping search if search_item is found"""
    folders = []
    for path in Path(MODEL_DIR_PATH).iterdir():
        if path.is_dir():
            folder_name = str(path.name)
            folder_size = get_dir_size(path)
            folders.append({"name": folder_name, "size": folder_size})
            if search_item is not None and folder_name == search_item:
                return True, "Found search item", [folder_name]
    if search_item is not None:
        return False, "Item not found", []
    return True, "Listed successfully", folders

class Model(ResourceBase):
    def __init__(self, model_name: str):
        super().__init__(model_name, MODEL_DIR_PATH)
        self.config = self.initialize_config()

    def _init_llm(self, mode: str, lora: bool, options: str) -> tuple[bool, str, LLM]:
        """Initialize LLM for the model"""
        exists, message, files = get_model_folders(self.resource_name)
        if not exists:
            return False, message, None
        if mode not in valid_modes:
            return False, f"Invalid mode: {mode}", None
        output_folder = f"{MODEL_DIR_PATH}/{self.resource_name}"
        llm = LLM(self.config.get("framework"), mode=mode, hf_api_key=self.config.get("hf_api_key"), lora=lora, output_folder=output_folder, options=options)
        return True, message, llm
            
    async def download(self) -> tuple[bool, str]:
        """Prepare model for download"""
        try:
            exists, message, files = get_model_folders(self.resource_name)
            if not exists:
                return False, message, None
            archive_path = f"{MODEL_DIR_PATH}/{self.resource_name}/{self.resource_name}.tar.gz"
            if not Path(archive_path).exists():
                model_logger.error(f"Model not ready for download: {self.resource_name}")
                return False, "Model not ready for download", None
            model_logger.info(f"Model ready for download: {self.resource_name}")
            return True, f"Model ready for download", archive_path
        except Exception as e:
            model_logger.error(f"Error preparing download for model: {str(e)}")
            return False, "Error preparing download for model", None
        
    async def upload(self, file_content: bytes | UploadFile, create_folder: bool) -> tuple[bool, str]:
        """Upload the model"""
        upload_success = False
        unarchive_success = False
        archive_path = f"{MODEL_DIR_PATH}/{self.resource_name}"
        output_folder = f"{MODEL_DIR_PATH}/{Path(self.resource_name).name.removesuffix(".tar.gz")}"
        try:
            upload_success = await super().upload(file_content, create_folder)
            if not upload_success:
                model_logger.error(f"Failed to upload model: {self.resource_name}")
                return False, f"Failed to upload model"
            model_logger.info(f"Model uploaded successfully: {self.resource_name}")
            unarchive_success = unarchive_file(archive_path, output_folder)
            if not unarchive_success:
                model_logger.error(f"Failed to unarchive model: {self.resource_name}")
                return False, f"Failed to upload model"
            return True, f"Model uploaded successfully"
        except Exception as e:
            model_logger.error(f"Error uploading model: {str(e)}")
            return False, f"Error uploading model"
        finally:
            delete_file(archive_path)
            if not unarchive_success:
                delete_dir(output_folder, True)

    async def start(self, mode: str, lora: bool, options: str) -> tuple[bool, str]:
        """Start the model"""
        try:
            success, message, llm = self._init_llm(mode, lora, options)
            if not success:
                return False, message
            if llm.backend.status() == "running":
                return False, f"Model is already running in {mode} mode"
            if not llm.backend.start(load_state=True):
                model_logger.error(f"Failed to start model in {mode} mode: {self.resource_name}")
                return False, f"Failed to start model in {mode} mode"
            model_logger.info(f"Model started successfully in {mode} mode: {self.resource_name}")
            return True, f"Model started successfully in {mode} mode"
        except Exception as e:
            model_logger.error(f"Error starting model in {mode} mode: {str(e)}")
            return False, f"Error starting model"

    async def stop(self, mode: str) -> tuple[bool, str]:
        """Stop the model"""
        try:
            success, message, llm = self._init_llm(mode, False, None)
            if not success:
                return False, message
            if not llm.backend.stop():
                model_logger.error(f"Failed to stop model: {self.resource_name}")
                return False, f"Failed to stop model"
            model_logger.info(f"Model stopped successfully: {self.resource_name}")
            return True, f"Model stopped successfully"
        except Exception as e:
            model_logger.error(f"Error stopping model: {str(e)}")

    async def status(self) -> tuple[bool, str, str]:
        """Get the status of the model"""
        try:
            success, message, llm = self._init_llm("evaluate", False, None)
            if not success:
                return False, message, None
            status, config_filename = llm.backend.status()
            return True, status, config_filename
        except Exception as e:
            model_logger.error(f"Error getting status of model: {str(e)}")
            return False, f"Error getting status of model", None

    async def remove(self) -> tuple[bool, str]:
        """Remove the model"""
        try:
            success = super().remove()
            if not success:
                model_logger.error(f"Failed to remove model: {self.resource_name}")
                return False, f"Failed to remove model"
            model_logger.info(f"Model removed successfully: {self.resource_name}")
            return True, f"Model removed successfully"
        except Exception as e:
            model_logger.error(f"Error removing model: {str(e)}")
            return False, f"Error removing model"